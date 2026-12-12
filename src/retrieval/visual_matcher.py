"""
100% Offline Visual Figure Matcher (OpenCV SIFT + Lowe's Ratio Test + RANSAC Homography).
Matches a cropped screenshot (Ctrl+V in Web UI) against all 115 figure pages
of the textbook in ~0.3s on CPU with 0 neural parameters and 0 GPU VRAM.
"""
import base64
import os
import pickle
import time
from pathlib import Path
from typing import Optional

import cv2
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.getenv("DATA_DIR", str(PROJECT_ROOT / "data")))
DEFAULT_VISUAL_INDEX = str(DATA_DIR / "index" / "visual_figures.pkl")


def decode_image_to_gray(image_bytes: bytes) -> Optional[np.ndarray]:
    if not image_bytes:
        return None
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    gray = cv2.imdecode(arr, cv2.IMREAD_GRAYSCALE)
    if gray is not None:
        return gray
    # Fallback via Pillow for uncommon clipboard encodings
    try:
        import io
        from PIL import Image

        im = Image.open(io.BytesIO(image_bytes)).convert("L")
        return np.array(im, dtype=np.uint8)
    except Exception:
        return None


def decode_base64_image(data_url_or_b64: str) -> bytes:
    s = data_url_or_b64.strip()
    if "," in s and s.lower().startswith("data:"):
        s = s.split(",", 1)[1]
    return base64.b64decode(s)


class VisualFigureMatcher:
    def __init__(self, index_path: str = DEFAULT_VISUAL_INDEX):
        self.index_path = index_path
        self.entries: list[dict] = []
        self.loaded = False
        if os.path.isfile(index_path):
            with open(index_path, "rb") as f:
                payload = pickle.load(f)
            self.entries = payload.get("entries", [])
            self.loaded = len(self.entries) > 0

    def _prepare_query(self, gray: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        h, w = gray.shape[:2]
        max_dim = max(h, w)
        min_dim = min(h, w)
        if max_dim > 1200:
            scale = 1200.0 / max_dim
            gray = cv2.resize(gray, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
        elif max_dim < 720:
            scale = min(2.0, 820.0 / max(1, max_dim))
            gray = cv2.resize(gray, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_CUBIC)

        sift = cv2.SIFT_create(nfeatures=900)
        kps, des = sift.detectAndCompute(gray, None)
        if des is None or len(kps) == 0:
            return np.empty((0, 2), dtype=np.float32), np.empty((0, 128), dtype=np.float32)
        pts = np.array([kp.pt for kp in kps], dtype=np.float32)
        return pts, np.ascontiguousarray(des, dtype=np.float32)

    def match_bytes(self, image_bytes: bytes, top_k: int = 2) -> dict:
        t0 = time.time()
        if not self.loaded:
            return {"ok": False, "error": "Visual index not loaded", "matches": [], "latency_ms": 0.0}

        gray = decode_image_to_gray(image_bytes)
        if gray is None:
            return {"ok": False, "error": "Cannot decode image", "matches": [], "latency_ms": 0.0}

        q_pts, q_des = self._prepare_query(gray)
        if len(q_des) < 6:
            return {
                "ok": False,
                "error": f"Too few keypoints ({len(q_des)}) in pasted image",
                "matches": [],
                "latency_ms": round((time.time() - t0) * 1000, 1),
            }

        bf = cv2.BFMatcher(cv2.NORM_L2, crossCheck=False)
        coarse = []
        for idx, ent in enumerate(self.entries):
            p_des = ent["des"]
            if len(p_des) < 6:
                continue
            p_des_f32 = p_des.astype(np.float32, copy=False)
            knn = bf.knnMatch(q_des, p_des_f32, k=2)
            good = []
            for pair in knn:
                if len(pair) == 2 and pair[0].distance < 0.72 * pair[1].distance:
                    good.append(pair[0])
            if good:
                coarse.append((len(good), idx, good))

        coarse.sort(key=lambda x: x[0], reverse=True)
        top_candidates = coarse[:18]

        verified = []
        for good_cnt, idx, good in top_candidates:
            ent = self.entries[idx]
            inliers = 0
            if good_cnt >= 6:
                src_pts = np.float32([q_pts[m.queryIdx] for m in good]).reshape(-1, 1, 2)
                dst_pts = np.float32([ent["pts"][m.trainIdx] for m in good]).reshape(-1, 1, 2)
                # Textbook screenshots are 2D similarity transforms (uniform scale + translation, ~0 deg rotation)
                M, mask = cv2.estimateAffinePartial2D(
                    src_pts, dst_pts, method=cv2.RANSAC, ransacReprojThreshold=8.0
                )
                if M is not None and mask is not None:
                    a, b = float(M[0, 0]), float(M[0, 1])
                    scale = float(np.hypot(a, b))
                    angle_deg = abs(float(np.degrees(np.arctan2(b, a))))
                    if 0.25 <= scale <= 4.5 and angle_deg <= 15.0:
                        inliers = int(mask.sum())

            if inliers >= 12:
                conf = "high"
            elif inliers >= 6:
                conf = "medium"
            else:
                conf = "low"

            fig_labels = [f"Hình {fg['fig_id']}: {fg['title']}" for fg in ent["figures"]]
            verified.append(
                {
                    "book_page": ent["book_page"],
                    "pdf_page": ent["pdf_page"],
                    "figures": fig_labels,
                    "inliers": inliers,
                    "good_matches": good_cnt,
                    "confidence": conf,
                }
            )

        verified.sort(key=lambda x: (x["inliers"], x["good_matches"]), reverse=True)
        best = verified[:top_k]
        return {
            "ok": len(best) > 0 and best[0]["confidence"] in ("high", "medium"),
            "query_keypoints": int(len(q_des)),
            "matches": best,
            "latency_ms": round((time.time() - t0) * 1000, 1),
        }

    def match_base64(self, image_base64: str, top_k: int = 2) -> dict:
        try:
            raw = decode_base64_image(image_base64)
        except Exception as e:
            return {"ok": False, "error": f"Invalid base64 image: {e}", "matches": [], "latency_ms": 0.0}
        return self.match_bytes(raw, top_k=top_k)
