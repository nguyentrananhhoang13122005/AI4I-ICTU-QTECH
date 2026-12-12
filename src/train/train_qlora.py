"""
RAFT QLoRA Fine-Tuning Script for Qwen2.5-7B-Instruct (AI4Industry Challenge 2026).
- 4-bit NF4 QLoRA (fits cleanly in 1x Tesla T4 15GB VRAM with gradient checkpointing)
- Exact Assistant-Only Loss Masking (labels = -100 on system/user prompt & <context>)
- Saves lightweight LoRA adapter (~160 MB) compatible with PEFT & vLLM (--enable-lora)
"""

import argparse
import json
import os
from pathlib import Path

import torch
from torch.utils.data import Dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    Trainer,
    TrainingArguments,
)
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training


class RAFTDataset(Dataset):
    def __init__(self, jsonl_path: str, tokenizer, max_length: int = 2304):
        self.samples = []
        with open(jsonl_path, encoding="utf-8") as f:
            rows = [json.loads(line) for line in f if line.strip()]

        for row in rows:
            msgs = row["messages"]
            prompt_msgs = msgs[:-1]
            full_text = tokenizer.apply_chat_template(
                msgs, tokenize=False, add_generation_prompt=False
            )
            prompt_text = tokenizer.apply_chat_template(
                prompt_msgs, tokenize=False, add_generation_prompt=True
            )

            full_ids = tokenizer(full_text, add_special_tokens=False)["input_ids"]
            prompt_ids = tokenizer(prompt_text, add_special_tokens=False)["input_ids"]
            asst_ids = full_ids[len(prompt_ids):]

            if len(asst_ids) < 4:
                continue

            # Preserve 100% of assistant tokens + question tail; trim middle of <context> if prompt is long
            max_prompt = max_length - len(asst_ids)
            if len(prompt_ids) > max_prompt:
                # Keep first 65% (system + top docs) and last 35% (question + options + tail rule)
                head_n = int(max_prompt * 0.65)
                tail_n = max_prompt - head_n
                prompt_ids = prompt_ids[:head_n] + prompt_ids[-tail_n:]

            input_ids = prompt_ids + asst_ids
            labels = [-100] * len(prompt_ids) + asst_ids
            self.samples.append({
                "input_ids": input_ids,
                "attention_mask": [1] * len(input_ids),
                "labels": labels,
            })
        print(f"[RAFTDataset] Loaded {len(self.samples)}/{len(rows)} valid samples (max_length={max_length})")

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        return self.samples[idx]


class SimplePadCollator:
    def __init__(self, pad_token_id: int):
        self.pad_token_id = pad_token_id

    def __call__(self, features):
        max_len = max(len(f["input_ids"]) for f in features)
        batch_ids, batch_mask, batch_labels = [], [], []
        for f in features:
            pad_n = max_len - len(f["input_ids"])
            batch_ids.append(f["input_ids"] + [self.pad_token_id] * pad_n)
            batch_mask.append(f["attention_mask"] + [0] * pad_n)
            batch_labels.append(f["labels"] + [-100] * pad_n)
        return {
            "input_ids": torch.tensor(batch_ids, dtype=torch.long),
            "attention_mask": torch.tensor(batch_mask, dtype=torch.long),
            "labels": torch.tensor(batch_labels, dtype=torch.long),
        }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, help="Local path or HF id of Qwen2.5-7B-Instruct")
    parser.add_argument("--data", default="data/train/raft_train.jsonl")
    parser.add_argument("--output_dir", default="models_cache/qwen25_7b_raft_lora")
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--lr", type=float, default=1.5e-4)
    parser.add_argument("--max_length", type=int, default=2304)
    parser.add_argument("--grad_accum", type=int, default=8)
    args = parser.parse_args()

    tokenizer = AutoTokenizer.from_pretrained(args.model)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    dataset = RAFTDataset(args.data, tokenizer, max_length=args.max_length)

    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float16,
        bnb_4bit_use_double_quant=True,
    )
    model = AutoModelForCausalLM.from_pretrained(
        args.model,
        quantization_config=bnb_config,
        device_map={"": 0},
    )
    model.config.use_cache = False
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)

    lora_cfg = LoraConfig(
        r=16,
        lora_alpha=32,
        lora_dropout=0.1,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    )
    model = get_peft_model(model, lora_cfg)
    model.print_trainable_parameters()

    os.makedirs(args.output_dir, exist_ok=True)
    train_args = TrainingArguments(
        output_dir=args.output_dir,
        num_train_epochs=args.epochs,
        per_device_train_batch_size=1,
        gradient_accumulation_steps=args.grad_accum,
        learning_rate=args.lr,
        lr_scheduler_type="cosine",
        warmup_steps=3,
        weight_decay=0.01,
        fp16=True,
        bf16=False,
        logging_steps=5,
        save_strategy="no",
        optim="paged_adamw_8bit",
        gradient_checkpointing=True,
        report_to="none",
        seed=2026,
    )

    trainer = Trainer(
        model=model,
        args=train_args,
        train_dataset=dataset,
        data_collator=SimplePadCollator(tokenizer.pad_token_id),
    )

    trainer.train()
    model.save_pretrained(args.output_dir)
    tokenizer.save_pretrained(args.output_dir)
    print(f"\n[DONE] Saved RAFT QLoRA adapter to {args.output_dir}")


if __name__ == "__main__":
    main()
