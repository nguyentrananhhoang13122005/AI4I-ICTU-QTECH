"""
Universal Offline CLI Inference Script for AI4Industry Challenge 2026.
Reads a JSON/JSONL file of MCQ questions and writes predictions to JSON/JSONL.
Works 100% offline against either:
  - Local vLLM server (--backend openai, default http://127.0.0.1:8000/v1)
  - Direct local Transformers + LoRA (--backend transformers)
  - Running RAG Harness FastAPI service (--api_url http://127.0.0.1:8080/solve)
"""

import argparse
import json
import os
import time
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"


def load_questions(path: str) -> list[dict]:
    p = Path(path)
    text = p.read_text(encoding="utf-8").strip()
    if text.startswith("["):
        return json.loads(text)
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def main():
    parser = argparse.ArgumentParser(description="AI4Industry 2026 — Offline MCQ Inference CLI")
    parser.add_argument("--input", required=True, help="Path to input questions (.json or .jsonl)")
    parser.add_argument("--output", required=True, help="Path to output predictions (.json or .jsonl)")
    parser.add_argument("--api_url", default=None, help="Call running FastAPI server (e.g. http://127.0.0.1:8080/solve)")
    parser.add_argument("--backend", choices=["openai", "transformers"], default="openai")
    parser.add_argument("--base_url", default=os.getenv("LOCAL_LLM_BASE_URL", "http://127.0.0.1:8000/v1"))
    parser.add_argument("--model", default=os.getenv("LOCAL_LLM_MODEL", "qwen25-7b-raft"))
    parser.add_argument("--lora_path", default=os.getenv("LOCAL_LORA_PATH", None))
    parser.add_argument("--device", default=os.getenv("RETRIEVER_DEVICE", None))
    parser.add_argument("--votes", type=int, default=int(os.getenv("SELF_CONSISTENCY_VOTES", "1")))
    parser.add_argument("--no_reranker", action="store_true")
    args = parser.parse_args()

    items = load_questions(args.input)
    results = []

    if args.api_url:
        import httpx
        for idx, it in enumerate(items, start=1):
            t0 = time.time()
            payload = {"question": it["question"], "options": it.get("options", [])}
            resp = httpx.post(args.api_url, json=payload, timeout=85.0)
            resp.raise_for_status()
            res = resp.json()
            out_row = {
                "id": it.get("id", f"Q{idx:02d}"),
                "answer": res["answer"],
                "q_type": res.get("q_type"),
                "latency_ms": res.get("latency_ms", round((time.time() - t0) * 1000, 1)),
            }
            results.append(out_row)
            print(f"[{idx}/{len(items)}] {out_row['id']} -> {out_row['answer']} ({out_row['latency_ms']}ms)")
    else:
        from src.harness.solver import LocalOpenAIClient, LocalTransformersClient, RAGHarnessSolver
        from src.retrieval.retriever import HybridRetriever

        retriever = HybridRetriever(use_reranker=not args.no_reranker, device=args.device)
        if args.backend == "transformers":
            llm = LocalTransformersClient(model=args.model, load_in_4bit=True, lora_path=args.lora_path)
        else:
            llm = LocalOpenAIClient(base_url=args.base_url, model=args.model)

        solver = RAGHarnessSolver(
            retriever=retriever,
            llm_client=llm,
            self_consistency_votes=args.votes,
        )
        for idx, it in enumerate(items, start=1):
            res = solver.solve(question=it["question"], options=it.get("options", []))
            out_row = {
                "id": it.get("id", f"Q{idx:02d}"),
                "answer": res["answer"],
                "q_type": res["q_type"],
                "latency_ms": res["latency_ms"],
                "retrieved_pages": res["retrieved_pages"],
            }
            results.append(out_row)
            print(f"[{idx}/{len(items)}] {out_row['id']} -> {out_row['answer']} ({out_row['latency_ms']}ms)")

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.suffix.lower() == ".jsonl":
        with open(out_path, "w", encoding="utf-8") as f:
            for r in results:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    else:
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\n[DONE] Wrote {len(results)} predictions -> {out_path}")


if __name__ == "__main__":
    main()
