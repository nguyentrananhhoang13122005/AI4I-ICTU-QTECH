"""
100% Offline Screen-Capture OCR for Google Meet / Slide Question Screenshots.
Uses Tesseract LSTM (vie+eng, ~2M params = 0.002B, 0 GPU VRAM, ~0.4s CPU).
Total pipeline remains 5.16B <= 7.0B (strictly compliant with BTC rules).
"""
import base64
import re
import time
from typing import Optional

import cv2
import numpy as np


def _decode_bytes(image_bytes: bytes) -> Optional[np.ndarray]:
    if not image_bytes:
        return None
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is not None:
        return img
    try:
        import io
        from PIL import Image

        im = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        return cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)
    except Exception:
        return None


def _preprocess_screen_image(bgr: np.ndarray) -> np.ndarray:
    """Optimize digital screenshot (Google Meet / Slide / PDF) for Vietnamese OCR."""
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)

    # Auto-invert dark-mode slides/screens so text is always dark on light background
    if float(np.mean(gray)) < 115.0:
        gray = 255 - gray

    # Upscale small/medium screen crops so Vietnamese diacritics are crisp
    h, w = gray.shape[:2]
    if w < 1400:
        scale = min(2.5, 1600.0 / max(1, w))
        gray = cv2.resize(gray, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_CUBIC)

    # Subtle contrast stretch + border padding (Tesseract performs better with white margin)
    gray = cv2.normalize(gray, None, 0, 255, cv2.NORM_MINMAX)
    gray = cv2.copyMakeBorder(gray, 16, 16, 16, 16, cv2.BORDER_CONSTANT, value=255)
    return gray


def _clean_ocr_text(raw: str) -> str:
    """Lightly normalize common OCR whitespace/symbol artifacts without altering meaning."""
    lines = [ln.strip() for ln in raw.splitlines()]
    lines = [ln for ln in lines if ln]
    text = "\n".join(lines)
    # Fix common OCR confusions on option bullets (C -> ©/¢/€/Œ€/Cc) & industrial math symbols
    c_bullet = r"(?:©|¢|€|Œ€?|Cc)"
    text = re.sub(rf"(?m)^[|\[\(\s]*{c_bullet}\s*([\)\.\:])\s*", r"C\1 ", text)
    text = re.sub(rf"(\s+){c_bullet}\s*([\)\.\:])\s*", r"\nC\2 ", text)
    text = re.sub(r"(?m)^[|\[\(\s]*([A-Da-d])\s*([\)\.\:])\s*", r"\1\2 ", text)

    # Split 2-column / horizontal options onto separate lines (e.g. "A. 100 m B. 200 m", "C. 500 m D. 800 m")
    out_lines = []
    for ln in text.splitlines():
        if re.match(r"^[Aa]\s*[\)\.\:]\s+", ln):
            ln = re.sub(r"\s+(?=[BbCcDd]\s*[\)\.\:]\s+)", "\n", ln)
        elif re.match(r"^[Cc]\s*[\)\.\:]\s+", ln):
            ln = re.sub(r"\s+(?=[Dd]\s*[\)\.\:]\s+)", "\n", ln)
        out_lines.append(ln)
    text = "\n".join(out_lines)

    text = re.sub(r"\(\s*[©¢c]\s*=", "(ε =", text)
    text = re.sub(r"\|\s*=\s*(\d)", r"l = \1", text)
    text = re.sub(r"(\d)\s*Hs\b", r"\1 µs", text)
    text = re.sub(r"\bx4p\s*xỉ\b", "xấp xỉ", text, flags=re.I)
    return text.strip()


class ScreenQuestionOCR:
    def __init__(self, lang: str = "vie+eng"):
        self.lang = lang
        self.available = False
        try:
            import pytesseract

            self._pytesseract = pytesseract
            _ = pytesseract.get_tesseract_version()
            self.available = True
        except Exception:
            self._pytesseract = None
            self.available = False

    def ocr_bytes(self, image_bytes: bytes) -> dict:
        t0 = time.time()
        if not self.available:
            return {
                "ok": False,
                "error": "Tesseract OCR chưa được cài trên máy này (có sẵn trong Docker image).",
                "text": "",
                "latency_ms": 0.0,
            }
        bgr = _decode_bytes(image_bytes)
        if bgr is None:
            return {"ok": False, "error": "Không giải mã được ảnh dán vào.", "text": "", "latency_ms": 0.0}

        proc = _preprocess_screen_image(bgr)
        try:
            raw = self._pytesseract.image_to_string(
                proc,
                lang=self.lang,
                config="--oem 1 --psm 6",
            )
            cleaned = _clean_ocr_text(raw)
            return {
                "ok": bool(cleaned),
                "text": cleaned,
                "latency_ms": round((time.time() - t0) * 1000, 1),
            }
        except Exception as e:
            return {
                "ok": False,
                "error": f"Lỗi OCR: {e}",
                "text": "",
                "latency_ms": round((time.time() - t0) * 1000, 1),
            }

    def ocr_base64(self, image_base64: str) -> dict:
        try:
            s = image_base64.strip()
            if "," in s and s.lower().startswith("data:"):
                s = s.split(",", 1)[1]
            raw = base64.b64decode(s)
        except Exception as e:
            return {"ok": False, "error": f"Base64 ảnh không hợp lệ: {e}", "text": "", "latency_ms": 0.0}
        return self.ocr_bytes(raw)
