"""
Quality Audit & Post-Processing for VLM-digitized 125 Textbook Figures.
- Fixes stray CJK words (e.g. '折射率' -> 'chiết suất')
- Strips empty VLM boilerplate lines ('Không có ... được hiển thị')
- Applies verified textbook ground-truth patches for critical diagrams (Hình 2.36 DB-9, Hình 2.45 Termination)
- Outputs clean data/compiled/figures_catalog.md ready for Hybrid Indexing.
"""

import json
import re
import unicodedata
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
IN_JSONL = PROJECT_ROOT / "data" / "figures" / "figures_catalog.jsonl"
OUT_MD = PROJECT_ROOT / "data" / "compiled" / "figures_catalog.md"

GROUND_TRUTH_PATCHES = {
    88: (
        "### Hình 2.36: Sơ đồ giắc cắm và chiều tín hiệu RS-232 loại DB-9 (Trang sách 88)\n"
        "- **Sơ đồ 9 chân chuẩn RS-232 DB-9 (DTE):**\n"
        "  - Chân 1: **DCD** (Data Carrier Detect — phát hiện sóng mang, vào DTE)\n"
        "  - Chân 2: **RxD** (Receive Data — nhận dữ liệu, vào DTE)\n"
        "  - Chân 3: **TxD** (Transmit Data — phát dữ liệu, ra từ DTE)\n"
        "  - Chân 4: **DTR** (Data Terminal Ready — đầu cuối sẵn sàng, ra từ DTE)\n"
        "  - Chân 5: **GND** (Signal Ground — đất tín hiệu chung)\n"
        "  - Chân 6: **DSR** (Data Set Ready — modem/DCE sẵn sàng, vào DTE)\n"
        "  - Chân 7: **RTS** (Request To Send — yêu cầu phát, ra từ DTE)\n"
        "  - Chân 8: **CTS** (Clear To Send — cho phép phát, vào DTE)\n"
        "  - Chân 9: **RI** (Ring Indicator — báo chuông, vào DTE)\n"
        "- **Ghép nối 3 dây tối thiểu (Null-modem full-duplex):** TxD (chân 3) ↔ RxD (chân 2), RxD (chân 2) ↔ TxD (chân 3), GND (chân 5) ↔ GND (chân 5)."
    ),
    97: (
        "### Hình 2.45: Các phương pháp chặn đầu cuối RS-485/RS-422 (Trang sách 97)\n"
        "- **4 sơ đồ chặn đầu cuối (Termination) trên 2 dây vi sai A, B:**\n"
        "  1. **Không chặn (No termination):** Dùng khi tốc độ thấp, dây ngắn.\n"
        "  2. **Chặn song song (Parallel termination):** Mắc 1 điện trở $R_T \\approx 120\\,\\Omega$ (bằng trở kháng đặc tính cáp) song song giữa hai dây A và B tại hai đầu cuối.\n"
        "  3. **Chặn nối tiếp RC (AC termination):** Mắc nối tiếp điện trở $R$ và tụ điện $C$ giữa A và B để triệt tiêu dòng tiêu thụ một chiều DC.\n"
        "  4. **Chặn tin cậy / Phân cực (Fail-safe biasing):** Kết hợp điện trở chặn giữa A-B với điện trở kéo lên nguồn dương ($+5\\text{V}$) ở dây B và điện trở kéo xuống đất (GND) ở dây A (thường $R_{\\text{pull}} \\approx 390\\,\\Omega$, $R_T \\approx 220\\,\\Omega$) để xác định mức logic rỗi khi không có trạm nào phát."
    ),
}

BOILERPLATE_RE = re.compile(
    r"^\s*[-*]?\s*(?:\*\*[^*]+\*\*\s*:?\s*)?Không có (?:giắc cắm|trục|dữ liệu|mức điện áp|mũi tên|thông tin).*$",
    re.I,
)


def clean_text(txt: str) -> str:
    txt = unicodedata.normalize("NFC", txt)
    txt = txt.replace("折射率", "chiết suất")
    # Strip any remaining stray CJK characters
    txt = re.sub(r"[\u4e00-\u9fff]+", "", txt)
    lines = []
    for line in txt.splitlines():
        if BOILERPLATE_RE.match(line):
            continue
        lines.append(line)
    out = "\n".join(lines)
    out = re.sub(r"\n{3,}", "\n\n", out).strip()
    return out


def main():
    rows = [json.loads(l) for l in open(IN_JSONL, encoding="utf-8") if l.strip()]
    rows.sort(key=lambda r: r["pdf_page"])

    parts = ["# DANH MỤC MÔ TẢ CHI TIẾT 125 HÌNH VẼ & SƠ ĐỒ KỸ THUẬT (GIÁO TRÌNH MẠNG TRUYỀN THÔNG CÔNG NGHIỆP)\n"]
    patched = 0
    for r in rows:
        bp = r["book_page"]
        pp = r["pdf_page"]
        fids = ", ".join(f"Hình {x['fig_id']}" for x in r["figures"])
        if bp in GROUND_TRUTH_PATCHES:
            body = GROUND_TRUTH_PATCHES[bp]
            patched += 1
        else:
            body = clean_text(r["description_md"])
        parts.append(f"## Hình vẽ Trang sách {bp} (PDF {pp} — {fids})\n\n{body}\n")

    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("\n---\n\n".join(parts))

    total_chars = OUT_MD.stat().st_size
    print(f"[DONE] Cleaned {len(rows)} figure pages ({patched} ground-truth patched) -> {OUT_MD} ({total_chars/1024:.1f} KB)")


if __name__ == "__main__":
    main()
