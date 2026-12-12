import json
from src.harness.router import (
    extract_option_letter_and_text,
    is_negation_question,
    parse_binary_verdict,
)
from src.retrieval.retriever import HybridRetriever


def main():
    assert is_negation_question("Phát biểu nào sau đây KHÔNG ĐÚNG về chuẩn RS-232?") is True
    assert is_negation_question("Chuẩn RS-485 hỗ trợ tối đa bao nhiêu trạm?") is False
    assert extract_option_letter_and_text("C) FSK", 2) == ("C", "FSK")
    assert parse_binary_verdict('<quote>abc</quote> {"verdict": "Đúng"}') is True
    assert parse_binary_verdict('<quote>xyz</quote> {"verdict": "Sai"}') is False
    print("[PASS] Router & Binary Verdict unit assertions passed!")

    with open("eval/golden_set.json", encoding="utf-8") as f:
        gs = {x["id"]: x for x in json.load(f)}

    r = HybridRetriever(use_reranker=False)
    for qid in ["Q20", "Q24", "Q28"]:
        q = gs[qid]
        print(f"\n=== {qid} Focused Option-Wise Retrieval ===")
        for i, opt in enumerate(q["options"]):
            letter, txt = extract_option_letter_and_text(opt, i)
            res = r.retrieve(
                f"{q['question']} — {txt}",
                options=None,
                top_k=3,
                option_aware=False,
                reorder_lost_in_middle=False,
            )
            print(f"  {letter}) {txt[:42]:42s} -> pages={[c['book_page'] for c in res]}")


if __name__ == "__main__":
    main()
