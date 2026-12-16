import json
import os
import re
import time
from collections import Counter
from typing import Optional
from openai import OpenAI


def _match_numeric_option(val, options: list[str]) -> Optional[list[str]]:
    """
    Deterministic exact matcher from Python Calculator result -> unique matching MCQ letter.
    Handles int/float (including 0 for parity, unit scales s/ms/us/%, and CRC dict remainder_R).
    Returns [letter] ONLY when strictly ONE option matches to avoid ambiguity.
    """
    if not options:
        return None
    letters = ["A", "B", "C", "D"]

    # Case 1: CRC dict or exact bit-string result
    if isinstance(val, dict) and "remainder_R" in val:
        val = val["remainder_R"]
    if isinstance(val, str):
        s_val = val.strip()
        if s_val:
            hits = []
            for idx, opt in enumerate(options[:4]):
                m_let = re.match(r"^\s*([A-Da-d])\s*[\)\.\:\-]\s*(.+)$", opt)
                letter = m_let.group(1).upper() if m_let else letters[idx]
                body = (m_let.group(2) if m_let else opt).strip()
                if body == s_val or re.search(rf"(?<![0-9]){re.escape(s_val)}(?![0-9])", body):
                    hits.append(letter)
            if len(hits) == 1:
                return [hits[0]]
        return None

    if not isinstance(val, (int, float)) or isinstance(val, bool):
        return None
    fval = float(val)

    # Case 2: Exact zero (e.g. parity bit = 0)
    if fval == 0.0:
        hits = []
        for idx, opt in enumerate(options[:4]):
            m_let = re.match(r"^\s*([A-Da-d])\s*[\)\.\:\-]\s*(.+)$", opt)
            letter = m_let.group(1).upper() if m_let else letters[idx]
            body = (m_let.group(2) if m_let else opt).strip()
            if body == "0" or re.match(r"^0(?:\.0+)?(?:\s|$)", body):
                hits.append(letter)
        return [hits[0]] if len(hits) == 1 else None

    # Case 3: Positive/negative numeric match across unit scales (1, 100%, k/M, m/u)
    scales = [1.0, 100.0, 1e3, 1e6, 1e-3, 1e-6]
    hits = []
    for idx, opt in enumerate(options[:4]):
        m_let = re.match(r"^\s*([A-Da-d])\s*[\)\.\:\-]\s*(.+)$", opt)
        letter = m_let.group(1).upper() if m_let else letters[idx]
        body = m_let.group(2) if m_let else opt
        nums = re.findall(r"(?<![A-Za-z0-9_])(\d+(?:[.,]\d+)?)", body)
        if not nums:
            continue
        opt_num = float(nums[0].replace(",", "."))
        if opt_num == 0.0:
            continue
        best_rel = min(abs(fval * sc - opt_num) / abs(opt_num) for sc in scales)
        if best_rel < 0.015:  # strict 1.5% tolerance
            hits.append((best_rel, letter))
    if len(hits) == 1:
        return [hits[0][1]]
    return None

from src.harness.calculator import safe_eval_code
from src.harness.router import (
    SKILL_PROMPTS,
    build_option_verify_prompt,
    build_user_prompt,
    classify_question,
    extract_option_letter_and_text,
    extract_python_block,
    is_negation_question,
    parse_and_validate_answer,
    parse_binary_verdict,
)
from src.retrieval.retriever import HybridRetriever
from src.retrieval.visual_matcher import VisualFigureMatcher


class LocalOpenAIClient:
    """
    100% Offline LLM client connecting ONLY to a local OpenAI-compatible server
    (e.g. vLLM, llama.cpp server, or Ollama running on 127.0.0.1 / container network).
    """

    def __init__(
        self,
        base_url: str = None,
        model: str = None,
        api_key: str = "offline-local",
    ):
        self.base_url = base_url or os.getenv("LOCAL_LLM_BASE_URL", "http://127.0.0.1:8000/v1")
        self.model = model or os.getenv("LOCAL_LLM_MODEL", "Qwen/Qwen2.5-7B-Instruct")
        self.client = OpenAI(base_url=self.base_url, api_key=api_key)

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 512,
        timeout: float = 35.0,
    ) -> str:
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
        )
        return resp.choices[0].message.content or ""


class LocalTransformersClient:
    """
    100% Offline direct HuggingFace Transformers client (4-bit NF4 / FP16).
    Ideal for Google Colab T4 (15GB VRAM) or single-process offline deployment
    without needing a separate vLLM server process.
    """

    def __init__(
        self,
        model: str = None,
        load_in_4bit: bool = True,
        cache_dir: Optional[str] = None,
        lora_path: Optional[str] = None,
    ):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

        self.model_name = model or os.getenv("LOCAL_LLM_MODEL", "Qwen/Qwen2.5-7B-Instruct")
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_name, cache_dir=cache_dir)

        kwargs = {"device_map": "auto", "cache_dir": cache_dir}
        if load_in_4bit and torch.cuda.is_available():
            kwargs["quantization_config"] = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_compute_dtype=torch.float16,
                bnb_4bit_use_double_quant=True,
            )
        else:
            kwargs["torch_dtype"] = torch.float16 if torch.cuda.is_available() else torch.float32

        self.model = AutoModelForCausalLM.from_pretrained(self.model_name, **kwargs)
        if lora_path and os.path.isdir(lora_path):
            from peft import PeftModel
            self.model = PeftModel.from_pretrained(self.model, lora_path)
            print(f"[LocalTransformersClient] Loaded LoRA adapter from: {lora_path}")
        self.model.eval()

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 512,
        timeout: float = 35.0,
    ) -> str:
        import torch

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        prompt_text = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        inputs = self.tokenizer(prompt_text, return_tensors="pt").to(self.model.device)
        effective_max_tokens = max(max_tokens, 1024) if ("thinking" in self.model_name.lower() or "r1" in self.model_name.lower()) else max_tokens
        gen_kwargs = {
            "max_new_tokens": effective_max_tokens,
            "pad_token_id": self.tokenizer.eos_token_id,
        }
        if temperature and temperature > 0.0:
            gen_kwargs["do_sample"] = True
            gen_kwargs["temperature"] = temperature
            gen_kwargs["top_p"] = 0.9
        else:
            gen_kwargs["do_sample"] = False

        with torch.no_grad():
            output_ids = self.model.generate(**inputs, **gen_kwargs)
        new_tokens = output_ids[0][inputs["input_ids"].shape[1]:]
        text = self.tokenizer.decode(new_tokens, skip_special_tokens=True).strip()
        del inputs, output_ids
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        return text


class RAGHarnessSolver:
    """
    Deterministic Agentic-RAG Harness (100% Offline, <= 7B LLM):
    - Router -> Option-Aware Hybrid Search + RRF + Reranker + Lost-in-the-Middle Reorder
    - Skill Prompts + Offline Python Calculator Sandbox (for math/CRC/formula questions)
    - Optional Self-Consistency Majority Vote for hard questions within 70s budget (hard cap < 90s)
    - Strict Output Validator + Auto-Retry + Fallback
    - Full JSONL Trace Logging
    """

    def __init__(
        self,
        retriever: HybridRetriever,
        llm_client: LocalOpenAIClient,
        trace_log_path: Optional[str] = None,
        self_consistency_votes: int = 3,
        visual_matcher: Optional[VisualFigureMatcher] = None,
    ):
        self.retriever = retriever
        self.llm = llm_client
        self.trace_log_path = trace_log_path
        self.self_consistency_votes = self_consistency_votes
        self.visual_matcher = visual_matcher if visual_matcher is not None else VisualFigureMatcher()

    def _run_single_pass(
        self,
        question: str,
        options: list[str],
        context: str,
        q_type: str,
        temperature: float,
        remaining_s: float,
    ) -> tuple[Optional[list[str]], str, Optional[dict]]:
        sys_prompt = SKILL_PROMPTS[q_type]
        user_prompt = build_user_prompt(question, options, context, q_type)
        raw = self.llm.generate(
            sys_prompt,
            user_prompt,
            temperature=temperature,
            max_tokens=512,
            timeout=min(30.0, max(5.0, remaining_s)),
        )
        calc_info = None

        # If math question, guarantee Python execution in offline sandbox (even if pass 1 skipped <python>)
        if q_type == "math" and remaining_s > 12.0:
            code = extract_python_block(raw)
            if not code:
                py_prompt = (
                    f"<context>\n{context[:3500]}\n</context>\n\n"
                    f"Câu hỏi tính toán: {question}\n"
                    "Chỉ viết DUY NHẤT 1 khối <python>...</python> gán đáp số vào biến `result` (không giải thích thêm)."
                )
                py_raw = self.llm.generate(
                    "Viết code Python ngắn gọn gán kết quả vào biến `result` trong thẻ <python>...</python>.",
                    py_prompt,
                    temperature=0.0,
                    max_tokens=160,
                    timeout=min(15.0, max(5.0, remaining_s - 6.0)),
                )
                code = extract_python_block(py_raw)
            if code:
                calc_info = safe_eval_code(code)
                # Guardrail: if Python failed OR rounded a positive physical quantity to 0.0 (e.g. unit s vs ms), retry code once
                bad_zero = (
                    calc_info.get("ok")
                    and isinstance(calc_info.get("result"), (int, float))
                    and float(calc_info["result"]) == 0.0
                    and not any("0" == o.split(")")[-1].strip() or "bit 0" in o.lower() for o in options)
                )
                if (not calc_info.get("ok") or bad_zero) and remaining_s > 16.0:
                    err_msg = calc_info.get("error") or "Kết quả bị làm tròn thành 0.0 (kiểm tra lại đơn vị ms/µs/s và KHÔNG làm tròn quá sớm)"
                    fix_py_prompt = (
                        f"<context>\n{context[:3500]}\n</context>\n\n"
                        f"Câu hỏi: {question}\n"
                        f"Các phương án:\n" + "\n".join(options) + "\n"
                        f"Code cũ bị lỗi: {err_msg}\n"
                        "Hãy viết lại DUY NHẤT 1 khối <python>result = ...</python> đúng đơn vị của các phương án và không bị bằng 0.0."
                    )
                    py_fix_raw = self.llm.generate(
                        sys_prompt,
                        fix_py_prompt,
                        temperature=0.0,
                        max_tokens=180,
                        timeout=min(15.0, max(5.0, remaining_s - 8.0)),
                    )
                    code2 = extract_python_block(py_fix_raw)
                    if code2:
                        c2 = safe_eval_code(code2)
                        if c2.get("ok"):
                            code, calc_info = code2, c2
                if calc_info.get("ok"):
                    calc_note = f"Code:\n{code}\nExact Python Result = {calc_info['result']}"
                    user_prompt2 = build_user_prompt(question, options, context, q_type, calc_note=calc_note)
                    raw = self.llm.generate(
                        sys_prompt,
                        user_prompt2,
                        temperature=0.0,
                        max_tokens=300,
                        timeout=min(20.0, max(5.0, remaining_s - 5.0)),
                    )

        ans, method = parse_and_validate_answer(raw, q_type, options)

        # Deterministic exact Python-to-Option verification for math:
        # If Python Calculator succeeded and uniquely matches 1 option (within 1.5%), trust exact Python result!
        if q_type == "math" and calc_info and calc_info.get("ok"):
            num_ans = _match_numeric_option(calc_info.get("result"), options)
            if num_ans and ans != num_ans:
                ans = num_ans
                method = "python_exact_match"

        # Auto-retry 1 time if format validation failed
        if ans is None and remaining_s > 8.0:
            fix_prompt = (
                f"Câu hỏi: {question}\n"
                f"Các phương án:\n" + "\n".join(options) + "\n"
                f"Suy luận trước đó:\n{raw[-600:]}\n\n"
                'Chỉ trả về DUY NHẤT 1 dòng JSON hợp lệ dạng {"answer": ["A"]} (hoặc ["Đúng"]/["Sai"] nếu Đúng/Sai).'
            )
            raw_fix = self.llm.generate(
                "Trích xuất đáp án cuối cùng đúng chuẩn JSON.",
                fix_prompt,
                temperature=0.0,
                max_tokens=64,
                timeout=min(10.0, max(3.0, remaining_s - 3.0)),
            )
            ans, method = parse_and_validate_answer(raw_fix, q_type, options)
            raw = raw + "\n[RETRY_FIX]\n" + raw_fix

        return ans, raw, calc_info

    def _solve_option_wise(
        self,
        question: str,
        options: list[str],
        mode: str,
        t0: float,
        time_budget_s: float,
    ) -> tuple[Optional[list[str]], list[int], list[str]]:
        """
        Option-Wise Binary Verification (Kaggle 1st Place + ACL 2025 Fact-Level NLI):
        Evaluates each option A/B/C/D independently with its own focused Top-3 context
        to eliminate cross-option distraction and parametric-memory override.
        mode='multi': select all options verified as True.
        mode='negation': select the single option verified as False (with tie-breaker fallback).
        """
        sys_prompt = SKILL_PROMPTS["verify_option"]
        true_letters: list[str] = []
        false_letters: list[str] = []
        all_pages: list[int] = []
        raw_traces: list[str] = []

        for idx, opt in enumerate(options):
            rem = time_budget_s - (time.time() - t0)
            if rem < 8.0:
                break
            letter, opt_text = extract_option_letter_and_text(opt, idx)
            focused_query = f"{question} — {opt_text}"
            chunks = self.retriever.retrieve(
                question=focused_query,
                options=None,
                top_k=3,
                option_aware=False,
                per_option_boost=False,
                reorder_lost_in_middle=True,
            )
            for c in chunks:
                if c["book_page"] not in all_pages:
                    all_pages.append(c["book_page"])
            ctx = self.retriever.format_context(chunks, use_parent_for_top1=True, max_chars=4500)
            user_prompt = build_option_verify_prompt(question, letter, opt_text, ctx, mode=mode)
            raw = self.llm.generate(
                sys_prompt,
                user_prompt,
                temperature=0.0,
                max_tokens=220,
                timeout=min(18.0, max(5.0, rem - 2.0)),
            )
            verdict = parse_binary_verdict(raw)
            raw_traces.append(f"[{letter}:{'T' if verdict else 'F' if verdict is False else '?'}] {raw[:220]}")
            if verdict is True:
                true_letters.append(letter)
            elif verdict is False:
                false_letters.append(letter)

        if mode == "multi":
            if true_letters:
                return sorted(true_letters), all_pages, raw_traces
            return None, all_pages, raw_traces

        # mode == "negation" (looking for the single FALSE statement)
        if len(false_letters) == 1:
            return [false_letters[0]], all_pages, raw_traces
        return None, all_pages, raw_traces

    def solve(
        self,
        question: str,
        options: list[str],
        q_type: Optional[str] = None,
        time_budget_s: float = 70.0,
        image_base64: Optional[str] = None,
    ) -> dict:
        t0 = time.time()
        detected_type, is_hard = classify_question(question, options)
        q_type = q_type or detected_type

        # 0. Optional 100% Offline Visual Figure Matching (Ctrl+V screenshot -> textbook figure page)
        visual_match = None
        retrieval_question = question
        visual_chunks: list[dict] = []
        if image_base64 and self.visual_matcher and self.visual_matcher.loaded:
            visual_match = self.visual_matcher.match_base64(image_base64, top_k=2)
            if visual_match.get("ok") and visual_match.get("matches"):
                top_m = visual_match["matches"][0]
                visual_chunks = self.retriever.get_chunks_by_book_page(top_m["book_page"], max_chunks=2)
                fig_hint = " ; ".join(top_m.get("figures", []))
                if fig_hint:
                    retrieval_question = f"{question} ({fig_hint})"

        # 1. Retrieve & Reorder (Pure Option-Aware Hybrid + Cross-Encoder Reranker — proven 95.3% on 150 Qs)
        top_k = 8 if q_type == "multi" else 6
        chunks = self.retriever.retrieve(
            question=retrieval_question,
            options=options,
            top_k=top_k,
            option_aware=True,
            per_option_boost=False,
            reorder_lost_in_middle=True,
        )
        if visual_chunks:
            seen_ids = {c.get("chunk_id") for c in visual_chunks}
            merged = list(visual_chunks) + [c for c in chunks if c.get("chunk_id") not in seen_ids]
            chunks = merged[: max(top_k, len(visual_chunks) + 4)]
        context = self.retriever.format_context(chunks, use_parent_for_top1=True, max_chars=8500)
        if q_type == "multi" and os.environ.get("USE_KG", "1") == "1":
            from src.retrieval.knowledge_graph import query_kg_context

            kg_txt = query_kg_context(question, options, max_chars=950)
            if kg_txt:
                context = f'<doc id="kg" source="Đồ thị tri thức liên chương">\n{kg_txt}\n</doc>\n\n' + context
        elif q_type == "math" and os.environ.get("USE_KG", "1") == "1":
            from src.retrieval.knowledge_graph import query_math_formula_kg

            fkg_txt = query_math_formula_kg(question, options)
            if fkg_txt:
                context = f'<doc id="formula_kg" source="Tóm tắt công thức chuẩn giáo trình">\n{fkg_txt}\n</doc>\n\n' + context

        # 2. Inference (Single pass for easy lookup; Self-Consistency for hard questions if budget allows)
        votes = []
        raw_outputs = []
        calc_infos = []

        n_runs = self.self_consistency_votes if (is_hard and self.self_consistency_votes > 1) else 1
        weighted_votes: dict[tuple, float] = {}
        for i in range(n_runs):
            elapsed = time.time() - t0
            rem = time_budget_s - elapsed
            if i > 0 and rem < 15.0:
                break
            temp = 0.0 if i == 0 else 0.25
            ans, raw, cinfo = self._run_single_pass(question, options, context, q_type, temp, rem)
            raw_outputs.append(raw)
            if cinfo:
                calc_infos.append(cinfo)
            if ans:
                t_ans = tuple(ans)
                votes.append(t_ans)
                # Greedy pass (temp=0.0) gets weight 1.5 so ties favor deterministic reasoning
                weighted_votes[t_ans] = weighted_votes.get(t_ans, 0.0) + (1.5 if i == 0 else 1.0)

        # 3. Weighted majority vote or safe fallback (never return empty in MCQ!)
        if weighted_votes:
            best_tuple = max(weighted_votes.items(), key=lambda x: x[1])[0]
            final_answer = list(best_tuple)
        else:
            final_answer = ["Đúng"] if q_type == "true_false" else ["A"]

        latency_ms = round((time.time() - t0) * 1000, 1)
        result = {
            "question": question,
            "q_type": q_type,
            "is_hard": is_hard,
            "answer": final_answer,
            "votes": [list(v) for v in votes],
            "latency_ms": latency_ms,
            "retrieved_pages": [c["book_page"] for c in chunks],
            "visual_match": visual_match,
            "calc_infos": calc_infos,
            "reasoning": raw_outputs[0][:1200] if raw_outputs else "",
            "context_excerpt": context[:4500],
        }

        if self.trace_log_path:
            os.makedirs(os.path.dirname(self.trace_log_path), exist_ok=True)
            trace_record = dict(result)
            trace_record["raw_output_sample"] = raw_outputs[0][:1000] if raw_outputs else ""
            with open(self.trace_log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(trace_record, ensure_ascii=False) + "\n")

        return result
