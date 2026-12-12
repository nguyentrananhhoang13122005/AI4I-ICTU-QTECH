import json
import os
import re
import unicodedata

RAW_MD = r"c:\Users\ADMIN\Desktop\hackathon\data\ocr_raw\Data-AI4I-Hackathon\Data-AI4I-Hackathon.md"
OUT_DIR = r"c:\Users\ADMIN\Desktop\hackathon\data\cleaned"
os.makedirs(OUT_DIR, exist_ok=True)

# Deterministic Vietnamese OCR typo fixes (safe, pattern-verified on this book)
REGEX_FIXES = [
    (r"\bthời glan\b", "thời gian"),
    (r"\bThời glan\b", "Thời gian"),
    (r"\bglao tiếp\b", "giao tiếp"),
    (r"\bGlao tiếp\b", "Giao tiếp"),
    (r"\bglao diện\b", "giao diện"),
    (r"\bglá trị\b", "giá trị"),
    (r"\bđánh glá\b", "đánh giá"),
    (r"\bglây\b", "giây"),
    (r"\bglảm\b", "giảm"),
    (r"\bglữa\b", "giữa"),
    (r"\bBáng\s+(\d+\.\d+)", r"Bảng \1"),
    (r"\bBảng\s+(\d+)\.\s+(\d+)", r"Bảng \1.\2"),
    (r"\bHinh\s+(\d+\.\d+)", r"Hình \1"),
    (r"\btruyển\b", "truyền"),
    (r"\bTruyển\b", "Truyền"),
    (r"\bđiếu khiến\b", "điều khiển"),
    (r"\bđiếu khiển\b", "điều khiển"),
    (r"\bĐiếu kiện\b", "Điều kiện"),
    (r"\bĐiểu kiện\b", "Điều kiện"),
    (r"\bChiếu dài\b", "Chiều dài"),
    (r"\bChiểu dài\b", "Chiều dài"),
    (r"\bĐô!\s*dây\s*xoản\b", "Đôi dây xoắn"),
    (r"\bĐôi dây xoản\b", "Đôi dây xoắn"),
    (r"\bĐôi dây xoấn\b", "Đôi dây xoắn"),
    (r"\bCáp đóng trục dấy\b", "Cáp đồng trục dày"),
    (r"\bcáp mông\b", "cáp mỏng"),
    (r"\b2T2\b", "2T_s"),
    (r"\bgừi\b", "gửi"),
    (r"\bcở hiệu\b", "cờ hiệu"),
    (r"\bbị lối\b", "bị lỗi"),
    (r"\bmột lối\b", "một lỗi"),
    (r"\b200 lối\b", "200 lỗi"),
    (r"\bbtt/s\b", "bit/s"),
    (r"\bti lệ\b", "tỉ lệ"),
    (r"\bTi lệ\b", "Tỉ lệ"),
]

# Ground-truth patches for critical broken formulas & tables verified directly against PDF scan
PAGE_APPEND_GROUND_TRUTH = {
    34: """
### [Bổ sung công thức chuẩn — Trang 19 sách]
- Thời gian lan truyền tín hiệu: `T_s = l / (k * c)`, với `l` là chiều dài dây dẫn (m), `c = 300.000.000 m/s` (tốc độ ánh sáng trong chân không), `k = 1 / sqrt(ε)` là hệ số giảm tốc độ truyền (`ε` là hằng số điện môi lớp cách ly).
- Với cáp cách ly Polyethylen (`ε = 2,3`) hoặc cáp quang: `k ≈ 0,67`, suy ra `T_s (giây) = l (mét) / 200.000.000`.
""",
    83: """
### [Bổ sung bảng chuẩn — Trang 68 sách]
- Công thức thời gian trung bình giữa hai lần lỗi: `T_MTBF = n / (v * R)` (giây), với `n` là chiều dài bức điện (bit), `v` là tốc độ truyền (bit/s), `R` là tỉ lệ lỗi còn lại.
- Ví dụ với `n = 100 bit`, `v = 1200 bit/s`:
| Tỉ lệ lỗi còn lại R | T_MTBF |
|---|---|
| 10^-6 | 1 ngày |
| 10^-10 | 26 năm |
| 10^-14 | 260 000 năm |
""",
    84: """
### [Bổ sung công thức & ví dụ chuẩn — Trang 69 sách]
- Hiệu suất truyền dữ liệu: `E = m * (1 - p)^n / n`, với `m` là số bit dữ liệu, `n` là tổng chiều dài bức điện (bit), `p` là tỉ lệ bit lỗi.
- Ví dụ 1: `m = 8 bit`, `n = 11 bit` (1 bit đầu + 8 bit dữ liệu + 1 bit chẵn lẻ + 1 bit cuối), `p = 10^-3` => `E = 0,72`.
- Ví dụ 2: `m = 8 bit`, `n = 24 bit` (4 bit đầu + 8 bit dữ liệu + 8 bit CRC + 4 bit cuối), `p = 10^-3` => `E = 0,325`.
- Ví dụ 3: `m = 8 bit`, `n = 19 bit` (4 start bit + 8 bit dữ liệu + 3 bit CRC + 4 stop bit), `p = 10^-3` => `E = 0,413`.
""",
    102: """
### [Bảng 2.2 chuẩn hóa từ PDF gốc — Thông số điện học RS-232 (Trang 87 sách)]
| Thông số | Điều kiện | Tối thiểu | Tối đa |
|---|---|---|---|
| Điện áp đầu ra hở mạch | | | 25V |
| Điện áp đầu ra khi có tải | 3kΩ ≤ R_L ≤ 7kΩ | 5V | 15V |
| Trở kháng đầu ra khi cắt nguồn | -2V ≤ V_O ≤ 2V | | 300Ω |
| Dòng ra ngắn mạch | | | 500mA |
| Điện dung tải | | | 2500pF |
| Trở kháng đầu vào | 3V ≤ V_I ≤ 25V | 3kΩ | 7kΩ |
| Ngưỡng cho giá trị logic 0 | | | 3V |
| Ngưỡng cho giá trị logic 1 | | -3V | |
""",
    105: """
### [Bảng 2.3 chuẩn hóa từ PDF gốc — Thông số điện học RS-422 (Trang 90 sách)]
| Thông số | Điều kiện | Tối thiểu | Tối đa |
|---|---|---|---|
| Điện áp đầu ra hở mạch | | | ±10V |
| Điện áp đầu ra khi có tải | R_T = 100Ω | ±2V | |
| Trở kháng đầu ra | | | 100Ω |
| Dòng ra ngắn mạch | | | ±150mA |
| Thời gian quá độ đầu ra | R_T = 100Ω | | 10% T_B |
| Điện áp chế độ chung đầu ra V_OC | R_T = 100Ω | | ±3V |
| Độ nhạy cảm đầu vào | -7V ≤ V_CM ≤ 7V | | ±200mV |
| Điện áp chế độ chung V_CM | | -7V | 7V |
| Trở kháng đầu vào | | 4kΩ | |
""",
    106: """
### [Bảng 2.4 chuẩn hóa từ PDF gốc — Thông số điện học RS-485 (Trang 91 sách)]
| Thông số | Điều kiện | Tối thiểu | Tối đa |
|---|---|---|---|
| Điện áp đầu ra hở mạch | | ±1,5V | ±6V |
| Điện áp đầu ra khi có tải | R_LOAD = 54Ω | ±1,5V | ±5V |
| Dòng ra ngắn mạch | | | ±250mA |
| Thời gian quá độ đầu ra | R_LOAD = 54Ω, C_LOAD = 54pF | | 30% T_B |
| Điện áp chế độ chung đầu ra V_OC | R_LOAD = 54Ω | -1V | 3V |
| Độ nhạy cảm đầu vào | -7V ≤ V_CM ≤ 12V | | ±200mV |
| Điện áp chế độ chung V_CM | | -7V | 12V |
| Trở kháng đầu vào | | 12kΩ | |
""",
    245: """
### [Bổ sung công thức chuẩn — Hiệu suất tối ưu Ethernet (Trang 230 sách)]
- Hiệu suất tối ưu của mạng Ethernet: `Hiệu suất tối ưu = 1 / (1 + 2 * e * v * l / (c * n))`, với `e` là giá trị tối ưu cho số khe thời gian tranh chấp trên một khung, `v` là tốc độ truyền, `l` là chiều dài dây dẫn, `c` là tốc độ lan truyền tín hiệu, `n` là chiều dài trung bình của một khung tính bằng bit.
""",
    262: """
### [Bảng 5.1 chuẩn hóa từ PDF gốc — Các dịch vụ giao tiếp cho PLC theo IEC 61131-5 (Trang 247 sách)]
| STT | Các dịch vụ giao tiếp cho PLC | PLC yêu cầu | PLC đáp ứng | Khối chức năng có sẵn |
|---|---|---|---|---|
| 1 | Kiểm tra thiết bị | X | X | X |
| 2 | Thu thập dữ liệu | X | X | X |
| 3 | Điều khiển | X | X | X |
| 4 | Đồng bộ hóa giữa các chương trình ứng dụng | X | X | X |
| 5 | Báo động | X | 0 | X |
| 6 | Thực hiện chương trình và điều khiển vào/ra | 0 | X | 0 |
| 7 | Truyền nạp chương trình ứng dụng | 0 | X | 0 |
| 8 | Quản lý nối | X | X | X |
""",
}

def strip_noise_chars(text: str) -> str:
    # Remove stray Arabic/Devanagari/Hebrew/Thai OCR artifacts while preserving Latin, Vietnamese, Greek, Math
    out = []
    for ch in text:
        cp = ord(ch)
        if cp < 128:
            out.append(ch)
            continue
        name = unicodedata.name(ch, "")
        if any(k in name for k in [
            "LATIN", "GREEK", "MATHEMATICAL", "MINUS", "DASH", "QUOTE", "BULLET",
            "ARROW", "SUPER", "SUB", "DEGREE", "MULTIPLICATION", "PLUS-MINUS",
            "LESS-THAN", "GREATER-THAN", "ALMOST EQUAL", "MICRO", "OHM",
            "ELLIPSIS", "SECTION", "SPACE", "HYPHEN", "APPROX", "DIVISION",
            "SQUARE ROOT", "INFINITY", "INTEGRAL", "MIDDLE DOT"
        ]):
            out.append(ch)
    return "".join(out)

def clean_page(text: str, pdf_page: int) -> str:
    text = unicodedata.normalize("NFC", text)
    text = strip_noise_chars(text)
    for pat, repl in REGEX_FIXES:
        text = re.sub(pat, repl, text)
    # Remove repeated running headers/footers like "Chương 2: Cơ sở kỹ thuật" alone on line 1
    lines = text.splitlines()
    cleaned_lines = []
    for idx, line in enumerate(lines):
        s = line.strip()
        if idx <= 1 and re.match(r"^(?:\d+\s+)?(?:Mạng truyền thông công nghiệp|Chương\s+\d+:.*|\d+\.\d+\s+.*)$", s) and len(s) < 65:
            # Keep real markdown headings (starting with #)
            if not s.startswith("#"):
                continue
        cleaned_lines.append(line)
    text = "\n".join(cleaned_lines)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if pdf_page in PAGE_APPEND_GROUND_TRUTH:
        text = text + "\n\n" + PAGE_APPEND_GROUND_TRUTH[pdf_page].strip()
    return text

def main():
    with open(RAW_MD, "r", encoding="utf-8") as f:
        raw = f.read()

    sp = re.split(r"\{(\d+)\}-{10,}", raw)
    pages_clean = []
    for i in range(1, len(sp) - 1, 2):
        pdf_page = int(sp[i]) + 1
        book_page = pdf_page - 15
        cleaned = clean_page(sp[i + 1].strip(), pdf_page)
        pages_clean.append({
            "pdf_page": pdf_page,
            "book_page": book_page,
            "char_count": len(cleaned),
            "text": cleaned,
        })

    pages_json_path = os.path.join(OUT_DIR, "pages_clean.json")
    with open(pages_json_path, "w", encoding="utf-8") as f:
        json.dump(pages_clean, f, ensure_ascii=False, indent=2)

    full_md_path = os.path.join(OUT_DIR, "book_clean.md")
    with open(full_md_path, "w", encoding="utf-8") as f:
        for p in pages_clean:
            f.write(f"\n\n<!-- PDF_PAGE: {p['pdf_page']} | BOOK_PAGE: {p['book_page']} -->\n\n")
            f.write(p["text"])

    print(f"Cleaned {len(pages_clean)} pages -> {pages_json_path} & {full_md_path}")
    print(f"Total clean chars: {sum(p['char_count'] for p in pages_clean):,}")
    print(f"Applied ground-truth patches to {len(PAGE_APPEND_GROUND_TRUTH)} critical formula/table pages.")

if __name__ == "__main__":
    main()
