import argparse
import json
import time
from pathlib import Path
from src.retrieval.retriever import HybridRetriever

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def is_hit(chunk: dict, expected_pages: list[int], expected_keywords: list[str]) -> bool:
    if chunk.get("book_page") in expected_pages:
        return True
    # Compiled summary chunks (book_page == 0) count as hit if they contain all/most expected keywords
    if chunk.get("chunk_type") == "compiled":
        txt_l = chunk["text"].lower()
        matched = sum(1 for kw in expected_keywords if kw.lower() in txt_l)
        if matched >= max(1, len(expected_keywords) - 1):
            return True
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--golden", default=str(PROJECT_ROOT / "eval" / "golden_set.json"))
    parser.add_argument("--no_reranker", action="store_true")
    parser.add_argument("--no_option_aware", action="store_true")
    parser.add_argument("--device", default=None, help="cpu or cuda")
    parser.add_argument("--top_k", type=int, default=10)
    args = parser.parse_args()

    with open(args.golden, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    retriever = HybridRetriever(use_reranker=not args.no_reranker, device=args.device)

    hits = {1: 0, 3: 0, 5: 0, 10: 0}
    mrr_sum = 0.0
    latencies = []
    misses = []

    for item in dataset:
        t0 = time.time()
        res = retriever.retrieve(
            question=item["question"],
            options=item.get("options"),
            top_k=args.top_k,
            option_aware=not args.no_option_aware,
            reorder_lost_in_middle=False,  # Keep pure rank order for Recall/MRR metrics
        )
        latencies.append((time.time() - t0) * 1000)

        first_hit_rank = None
        for rank, ch in enumerate(res, start=1):
            if is_hit(ch, item["expected_book_pages"], item["expected_keywords"]):
                first_hit_rank = rank
                break

        if first_hit_rank is not None:
            mrr_sum += 1.0 / first_hit_rank
            for k in hits:
                if first_hit_rank <= k:
                    hits[k] += 1
        else:
            misses.append({
                "id": item["id"],
                "category": item["category"],
                "question": item["question"],
                "expected_pages": item["expected_book_pages"],
                "got_pages": [(c["book_page"], c["chunk_type"], round(c["score"], 3)) for c in res[:5]],
            })

    n = len(dataset)
    print("\n================ RETRIEVAL EVALUATION REPORT ================")
    print(f"Dataset size : {n} questions | Reranker: {not args.no_reranker} | Option-aware: {not args.no_option_aware}")
    print(f"Hit@1        : {hits[1]}/{n} ({hits[1]/n*100:.1f}%)")
    print(f"Hit@3        : {hits[3]}/{n} ({hits[3]/n*100:.1f}%)")
    print(f"Hit@5        : {hits[5]}/{n} ({hits[5]/n*100:.1f}%)")
    print(f"Hit@10       : {hits[10]}/{n} ({hits[10]/n*100:.1f}%)")
    print(f"MRR@10       : {mrr_sum/n:.4f}")
    print(f"Avg latency  : {sum(latencies)/n:.1f} ms/question")
    if misses:
        print(f"\nMissed queries ({len(misses)}):")
        for m in misses:
            print(f"  - [{m['id']}|{m['category']}] expected={m['expected_pages']} | got={m['got_pages']} | {m['question'][:75]}")
    else:
        print("\n0 MISSED QUERIES — 100% RECALL@10!")


if __name__ == "__main__":
    main()
