"""
Parse the textbook's 'Danh mục hình vẽ' (PDF pages 12-15) + body cross-check
to produce data/figures/figure_manifest.json listing every PDF page containing figures.
"""

import json
import re
from collections import defaultdict
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PAGES_CLEAN = PROJECT_ROOT / "data" / "cleaned" / "pages_clean.json"
OUT_MANIFEST = PROJECT_ROOT / "data" / "figures" / "figure_manifest.json"


def main():
    pages = json.load(open(PAGES_CLEAN, encoding="utf-8"))

    # 1. Extract all (fig_id, title, book_page) from Danh mục hình vẽ (PDF pages 12-15)
    toc_figs: dict[str, tuple[str, int]] = {}
    toc_text = "\n".join(p["text"] for p in pages if 12 <= p["pdf_page"] <= 15)
    # Normalize pipe-separated table rows into plain lines
    clean_lines = []
    for line in toc_text.splitlines():
        if re.match(r"^\s*\|[\s\-:|]+\|\s*$", line):
            continue
        cleaned = re.sub(r"\s*\|\s*", " ", line).strip()
        if cleaned:
            clean_lines.append(cleaned)
    joined = "\n".join(clean_lines)

    for m in re.finditer(r"Hình\s+(\d+\.\d+)\s*[:\.\-]?\s*(.*?)(?=\s*Hình\s+\d+\.\d+|\n|$)", joined):
        fid = m.group(1)
        rest = m.group(2).strip()
        pm = re.search(r"(\d{1,3})\s*$", rest)
        if pm:
            bp = int(pm.group(1))
            title = re.sub(r"[\.\s]+$", "", rest[:pm.start()]).strip()
            if 1 <= bp <= 260 and (fid not in toc_figs or len(title) > len(toc_figs[fid][0])):
                toc_figs[fid] = (title, bp)

    # 2. Cross-check with body pages to find exact PDF page where each figure appears
    body_fig_page: dict[str, tuple[int, int]] = {}
    for p in pages:
        bp = p["book_page"]
        pp = p["pdf_page"]
        if bp <= 0:
            continue
        for m in re.finditer(r"Hình\s+(\d+\.\d+)\s*:", p["text"]):
            fid = m.group(1)
            if fid not in body_fig_page:
                body_fig_page[fid] = (bp, pp)

    # Merge TOC + body (book_page -> pdf_page = book_page + 15)
    all_fids = sorted(
        set(toc_figs.keys()) | set(body_fig_page.keys()),
        key=lambda x: tuple(int(k) for k in x.split(".")),
    )

    by_pdf_page: dict[int, list[dict]] = defaultdict(list)
    for fid in all_fids:
        if fid in body_fig_page:
            bp, pp = body_fig_page[fid]
            title = toc_figs[fid][0] if fid in toc_figs else f"Hình {fid}"
        else:
            title, bp = toc_figs[fid]
            pp = bp + 15
        if 16 <= pp <= 271:
            by_pdf_page[pp].append({
                "fig_id": fid,
                "book_page": bp,
                "pdf_page": pp,
                "title": title,
            })

    manifest = []
    for pp in sorted(by_pdf_page.keys()):
        flist = by_pdf_page[pp]
        manifest.append({
            "pdf_page": pp,
            "book_page": pp - 15,
            "figures": flist,
        })

    OUT_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    total_figs = sum(len(x["figures"]) for x in manifest)
    print(f"Built figure manifest: {total_figs} figures across {len(manifest)} unique PDF pages -> {OUT_MANIFEST}")
    print("Sample entries:")
    for item in manifest[:5]:
        print(" ", item["pdf_page"], "-> book p.", item["book_page"], [f"Hình {x['fig_id']}: {x['title'][:45]}" for x in item["figures"]])
    print("  ...")
    for item in manifest[-3:]:
        print(" ", item["pdf_page"], "-> book p.", item["book_page"], [f"Hình {x['fig_id']}: {x['title'][:45]}" for x in item["figures"]])


if __name__ == "__main__":
    main()
