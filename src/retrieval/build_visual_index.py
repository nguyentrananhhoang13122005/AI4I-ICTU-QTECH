"""
Build 100% Offline Visual Figure Index (OpenCV SIFT keypoints + uint8 descriptors)
for all 115 textbook pages containing figures (Hinh 1.1 -> Hinh 5.3).

Zero neural parameters, zero GPU VRAM, ~15-20 MB compact index.
Enables instant (~0.4s CPU) scale/crop-invariant visual matching when a user
pastes (Ctrl+V) a cropped screenshot of any diagram/circuit/frame from the textbook.
"""
import json
import os
import pickle
import time
from pathlib import Path

import cv2
import numpy as np
import pymupdf

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PDF_PATH = PROJECT_ROOT / "Data-AI4I-Hackathon.pdf"
MANIFEST_PATH = PROJECT_ROOT / "data" / "figures" / "figure_manifest.json"
OUT_INDEX_PATH = PROJECT_ROOT / "data" / "index" / "visual_figures.pkl"

RENDER_DPI = 150
MAX_KEYPOINTS_PER_PAGE = 1400


def extract_sift_features(gray: np.ndarray, max_kp: int = MAX_KEYPOINTS_PER_PAGE):
    sift = cv2.SIFT_create(nfeatures=max_kp)
    kps, des = sift.detectAndCompute(gray, None)
    if des is None or len(kps) == 0:
        return np.empty((0, 2), dtype=np.float32), np.empty((0, 128), dtype=np.uint8)
    pts = np.array([kp.pt for kp in kps], dtype=np.float32)
    des_u8 = np.clip(np.rint(des), 0, 255).astype(np.uint8)
    return pts, np.ascontiguousarray(des_u8)


def main():
    t0 = time.time()
    assert PDF_PATH.is_file(), f"Missing PDF: {PDF_PATH}"
    assert MANIFEST_PATH.is_file(), f"Missing manifest: {MANIFEST_PATH}"

    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    doc = pymupdf.open(str(PDF_PATH))
    scale = RENDER_DPI / 72.0
    mat = pymupdf.Matrix(scale, scale)

    entries = []
    total_kp = 0
    for i, item in enumerate(manifest, start=1):
        pdf_page = int(item["pdf_page"])
        book_page = int(item["book_page"])
        page = doc[pdf_page - 1]
        pix = page.get_pixmap(matrix=mat, colorspace=pymupdf.csGRAY)
        gray = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width)

        pts, des = extract_sift_features(gray, max_kp=MAX_KEYPOINTS_PER_PAGE)
        total_kp += len(pts)
        entries.append(
            {
                "pdf_page": pdf_page,
                "book_page": book_page,
                "figures": item["figures"],
                "pts": pts,
                "des": des,
                "shape": (pix.height, pix.width),
            }
        )
        if i % 25 == 0 or i == len(manifest):
            print(f"[{i}/{len(manifest)}] pdf_p={pdf_page} book_p={book_page} | kp={len(pts)}")

    doc.close()

    OUT_INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "detector": "SIFT",
        "dpi": RENDER_DPI,
        "num_pages": len(entries),
        "entries": entries,
    }
    with open(OUT_INDEX_PATH, "wb") as f:
        pickle.dump(payload, f, protocol=pickle.HIGHEST_PROTOCOL)

    size_mb = os.path.getsize(OUT_INDEX_PATH) / (1024 * 1024)
    print(
        f"\nDONE! Built {OUT_INDEX_PATH.name} ({len(entries)} figure pages, "
        f"{total_kp} keypoints, {size_mb:.2f} MB) in {time.time() - t0:.2f}s"
    )


if __name__ == "__main__":
    main()
