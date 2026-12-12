"""
Realistic stress test for 100% Offline VisualFigureMatcher:
Crops 5 real diagrams from Data-AI4I-Hackathon.pdf at a DIFFERENT resolution (110 DPI vs 150 DPI),
removes page numbers/headers/footers, compresses to lossy JPEG (Q=75),
and verifies 5/5 exact textbook page + figure identification.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pymupdf

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.retrieval.visual_matcher import VisualFigureMatcher


def main():
    pdf_path = PROJECT_ROOT / "Data-AI4I-Hackathon.pdf"
    manifest_path = PROJECT_ROOT / "data" / "figures" / "figure_manifest.json"

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    # Pick 5 diverse technical figures across chapters
    target_figs = ["1.2", "2.35", "2.36", "2.45", "4.29"]
    test_cases = []
    for fid in target_figs:
        for item in manifest:
            if any(fg["fig_id"] == fid for fg in item["figures"]):
                test_cases.append((fid, item["pdf_page"], item["book_page"]))
                break

    matcher = VisualFigureMatcher()
    assert matcher.loaded, "Visual index visual_figures.pkl not loaded!"

    doc = pymupdf.open(str(pdf_path))
    # Simulate realistic screenshot: different DPI (110 vs 150) + central crop + JPEG Q=75
    mat = pymupdf.Matrix(110 / 72.0, 110 / 72.0)

    passed = 0
    latencies = []
    for fid, pdf_page, gold_book_page in test_cases:
        page = doc[pdf_page - 1]
        pix = page.get_pixmap(matrix=mat, colorspace=pymupdf.csRGB)
        img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3)

        # Crop central 55% height x 75% width (strips page numbers, headers, margins)
        h, w = img.shape[:2]
        crop = img[int(h * 0.20):int(h * 0.75), int(w * 0.12):int(w * 0.88)]
        ok_enc, buf = cv2.imencode(".jpg", crop, [int(cv2.IMWRITE_JPEG_QUALITY), 75])
        assert ok_enc
        jpg_bytes = buf.tobytes()

        res = matcher.match_bytes(jpg_bytes, top_k=2)
        latencies.append(res["latency_ms"])
        top1 = res["matches"][0] if res["matches"] else None
        hit = top1 is not None and top1["book_page"] == gold_book_page and res["ok"]
        if hit:
            passed += 1

        status = "PASS" if hit else "FAIL"
        pred_p = top1["book_page"] if top1 else None
        inliers = top1["inliers"] if top1 else 0
        good = top1["good_matches"] if top1 else 0
        conf = top1["confidence"] if top1 else "none"
        figs = top1["figures"] if top1 else []
        print(
            f"[{status}] Hinh {fid:4s} | gold_p={gold_book_page:3d} pred_p={str(pred_p):>3s} "
            f"| inliers={inliers:3d} good={good:3d} ({conf}) | {res['latency_ms']:6.1f}ms | {figs[:1]}"
        )

    doc.close()
    avg_ms = sum(latencies) / max(1, len(latencies))
    print(f"\nVisual Figure Matcher Test: {passed}/{len(test_cases)} PASS | Avg latency: {avg_ms:.1f}ms (CPU, 0 VRAM)")
    assert passed == len(test_cases), f"Expected {len(test_cases)}/{len(test_cases)}, got {passed}"


if __name__ == "__main__":
    main()
