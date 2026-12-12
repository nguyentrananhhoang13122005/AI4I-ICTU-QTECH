import argparse
import json
import os
from collections import defaultdict
from pathlib import Path

from src.harness.solver import LocalOpenAIClient, LocalTransformersClient, RAGHarnessSolver
from src.retrieval.retriever import HybridRetriever

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--golden", default=str(PROJECT_ROOT / "eval" / "golden_set.json"))
    parser.add_argument("--votes", type=int, default=3)
    parser.add_argument("--no_reranker", action="store_true")
    parser.add_argument("--device", default=None, help="Retriever device: cpu or cuda (auto if omitted)")
    parser.add_argument("--backend", choices=["openai", "transformers"], default="openai")
    parser.add_argument("--fp16", action="store_true", help="Load HF model in FP16 instead of 4-bit NF4 (great for <=4B models on T4)")
    parser.add_argument("--lora_path", default=None, help="Optional LoRA adapter directory to load on top of base model")
    parser.add_argument("--base_url", default=None, help="Override LOCAL_LLM_BASE_URL (for openai backend)")
    parser.add_argument("--model", default=None, help="Override LOCAL_LLM_MODEL")
    parser.add_argument("--trace", default=str(PROJECT_ROOT / "logs" / "eval_trace.jsonl"))
    args = parser.parse_args()

    # Clear previous trace file so each eval run has a clean log
    if args.trace and os.path.exists(args.trace):
        os.remove(args.trace)

    with open(args.golden, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    retriever = HybridRetriever(use_reranker=not args.no_reranker, device=args.device)
    if args.backend == "transformers":
        llm = LocalTransformersClient(model=args.model, load_in_4bit=not args.fp16, lora_path=args.lora_path)
    else:
        llm = LocalOpenAIClient(base_url=args.base_url, model=args.model)
    solver = RAGHarnessSolver(
        retriever=retriever,
        llm_client=llm,
        trace_log_path=args.trace,
        self_consistency_votes=args.votes,
    )

    correct = 0
    by_type = defaultdict(lambda: [0, 0])
    latencies = []
    errors = []

    for item in dataset:
        res = solver.solve(question=item["question"], options=item["options"])
        pred = sorted(res["answer"])
        gold = sorted(item["answer"])
        ok = pred == gold
        correct += int(ok)
        by_type[item["type"]][0] += int(ok)
        by_type[item["type"]][1] += 1
        latencies.append(res["latency_ms"])

        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {item['id']} ({item['type']:10s}) pred={pred} gold={gold} | {res['latency_ms']:.0f}ms")
        if not ok:
            errors.append({"id": item["id"], "type": item["type"], "pred": pred, "gold": gold, "pages": res["retrieved_pages"]})

    n = len(dataset)
    print("\n================ END-TO-END MCQ EVAL REPORT ================")
    print(f"Overall Accuracy : {correct}/{n} ({correct/n*100:.1f}%)")
    for t, (c, tot) in sorted(by_type.items()):
        print(f"  - {t:12s}: {c}/{tot} ({c/tot*100:.1f}%)")
    print(f"Avg latency      : {sum(latencies)/n/1000:.2f}s | Max: {max(latencies)/1000:.2f}s (Cap: 90s)")
    if errors:
        print(f"\nFailed cases ({len(errors)}):")
        for e in errors:
            print(" ", e)


if __name__ == "__main__":
    main()
