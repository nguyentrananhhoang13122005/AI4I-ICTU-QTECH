import json
import re


def norm_words(s: str) -> set[str]:
    return set(re.findall(r"[a-z0-9à-ỹ]+", s.lower()))


train_rows = [json.loads(l) for l in open("data/train/raft_train_balanced.jsonl", encoding="utf-8") if l.strip()]
train_qs = []
for r in train_rows:
    u = r["messages"][1]["content"]
    m = re.search(r"Câu hỏi:\s*(.+?)(?:\nCác phương án:|\n|$)", u, re.S)
    q = m.group(1).strip() if m else u[-300:]
    train_qs.append((r["id"], q, norm_words(q)))

print(f"=== 1. LEAKAGE / OVERFIT AUDIT ({len(train_qs)} train samples) ===")
for name, path in [
    ("BTC_SAMPLE_10", "eval/btc_sample_10_shuffled.json"),
    ("GOLDEN_SET_30", "eval/golden_set.json"),
    ("BLIND_SET_120", "eval/blind_set_120.json"),
]:
    ds = json.load(open(path, encoding="utf-8"))
    exact = 0
    high_sim = []
    max_sims = []
    for it in ds:
        qw = norm_words(it["question"])
        best_sim, best_id = 0.0, ""
        for tid, tq, tw in train_qs:
            if it["question"].strip().lower() == tq.strip().lower():
                exact += 1
            sim = len(qw & tw) / max(1, len(qw | tw))
            if sim > best_sim:
                best_sim, best_id = sim, tid
        max_sims.append(best_sim)
        if best_sim >= 0.65:
            high_sim.append((it["id"], best_id, round(best_sim, 2)))
    avg_max = sum(max_sims) / len(max_sims)
    print(f"  {name:14s}: exact={exact}/{len(ds)} | high_sim(>=0.65)={len(high_sim)} {high_sim[:6]} | avg_max_jaccard={avg_max:.2f}")

print("\n=== 2. ROOT-CAUSE OF ALL 8 FAILURES IN BLIND_120 ===")
ds120 = json.load(open("eval/blind_set_120.json", encoding="utf-8"))
traces = [json.loads(l) for l in open("logs/eval_trace_qwen3_4b_blind120.jsonl", encoding="utf-8") if l.strip()][-120:]
fail_ids = {"M08", "M09", "M20", "M28", "U04", "U06", "U11", "U15"}
for it, tr in zip(ds120, traces):
    if it["id"] in fail_ids:
        print(f"\n--- {it['id']} ({it['type']}) | pred={tr['answer']} vs gold={it['answer']} | pages={tr['retrieved_pages'][:5]} ---")
        print("Q:", it["question"])
        print("Opts:", it["options"])
        print("Calc:", tr.get("calc_infos"))
        print("Reason:", tr.get("reasoning", "")[:420].replace("\n", " "))
