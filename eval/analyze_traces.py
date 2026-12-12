import json
import sys
from collections import defaultdict


def analyze(gold_path: str, trace_paths: list[tuple[str, str]]):
    with open(gold_path, encoding="utf-8") as f:
        gold_list = json.load(f)

    for label, path in trace_paths:
        with open(path, encoding="utf-8") as f:
            preds = [json.loads(line) for line in f if line.strip()]

        print("=" * 72)
        print(f"RUN: {label} | N={len(preds)}")
        correct = 0
        by_type = defaultdict(lambda: [0, 0])
        lats = []
        fails = []

        for g, p in zip(gold_list, preds):
            ok = sorted(p["answer"]) == sorted(g["answer"])
            correct += int(ok)
            by_type[g["type"]][0] += int(ok)
            by_type[g["type"]][1] += 1
            lats.append(p["latency_ms"])
            if not ok:
                fails.append((g, p))

        n = len(preds)
        print(f"Overall Accuracy : {correct}/{n} ({correct / n * 100:.1f}%)")
        for t, (c, tot) in sorted(by_type.items()):
            print(f"  - {t:12s}: {c}/{tot} ({c / tot * 100:.1f}%)")
        print(
            f"Latency          : avg={sum(lats)/n/1000:.2f}s | max={max(lats)/1000:.2f}s | min={min(lats)/1000:.2f}s"
        )
        print(f"Failed ({len(fails)}):")
        for g, p in fails:
            print(
                f"  - {g['id']} (gold_type={g['type']}, det={p['q_type']}, hard={p['is_hard']}): "
                f"pred={p['answer']} vs gold={g['answer']} | votes={p['votes']}"
            )
            print(
                f"    pages={p['retrieved_pages']} (expected={g['expected_book_pages']}) | calc={p['calc_infos']}"
            )
            raw_preview = (p.get("raw_output_sample") or "").replace("\n", " ")[:240]
            print(f"    raw: {raw_preview}")


if __name__ == "__main__":
    analyze(
        "eval/golden_set.json",
        [
            ("v1 (votes=1)", "logs/eval_trace_v1.jsonl"),
            ("v3 (votes=3)", "logs/eval_trace_v3.jsonl"),
        ],
    )
