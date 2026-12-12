import json
import os
import re
import unicodedata
from collections import Counter

RAW_MD = r"c:\Users\ADMIN\Desktop\hackathon\data\ocr_raw\Data-AI4I-Hackathon\Data-AI4I-Hackathon.md"
REPORT_PATH = r"c:\Users\ADMIN\Desktop\hackathon\data\ocr_raw\quality_report.json"

with open(RAW_MD, "r", encoding="utf-8") as f:
    raw = f.read()

# Marker --paginate_output format: \n\n{0}------------------------------------------------\n\n
page_splits = re.split(r"\{(\d+)\}-{10,}", raw)
# page_splits = [prefix, '0', content0, '1', content1, ...]
pages = {}
for i in range(1, len(page_splits) - 1, 2):
    p_idx = int(page_splits[i])  # 0-indexed
    pages[p_idx + 1] = page_splits[i + 1].strip()  # 1-indexed PDF page

print(f"Total chars: {len(raw):,}")
print(f"Detected pages: {len(pages)} (min={min(pages) if pages else None}, max={max(pages) if pages else None})")

missing_pages = [p for p in range(1, 272) if p not in pages]
print(f"Missing pages: {missing_pages}")

# Check Unicode NFC vs NFD
nfc_diff = sum(1 for p, t in pages.items() if t != unicodedata.normalize("NFC", t))
print(f"Pages needing Unicode NFC normalization: {nfc_diff}")

# Check short / empty pages
short_pages = [(p, len(t), t[:80].replace("\n", " ")) for p, t in sorted(pages.items()) if len(t) < 350]
print(f"\nShort pages (<350 chars): {len(short_pages)}")
for p, ln, prev in short_pages:
    print(f"  PDF p.{p:3d} (Book p.{p-15:3d}): {ln:4d} chars | {prev}")

# Check image placeholders & HTML tags
img_links = re.findall(r"!\[[^\]]*\]\([^\)]+\)", raw)
html_tables = re.findall(r"<table", raw, re.I)
md_table_lines = re.findall(r"^\|.+\|$", raw, re.M)
latex_blocks = re.findall(r"\$\$[^$]+\$\$|\$[^$\n]+\$", raw)
print(f"\nImage links: {len(img_links)} | HTML tables: {len(html_tables)} | MD table rows: {len(md_table_lines)} | LaTeX spans: {len(latex_blocks)}")

# Check all 20 key tables
expected_tables = [
    "2.1", "2.2", "2.3", "2.4", "2.5", "2.6", "2.7",
    "3.1", "3.2",
    "4.1", "4.2", "4.3", "4.4", "4.5", "4.6", "4.7", "4.8", "4.9", "4.10", "4.11", "4.12",
    "5.1", "5.2"
]
norm_raw = unicodedata.normalize("NFC", raw)
missing_tables = []
found_tables = []
for tb in expected_tables:
    pat = rf"(?:Bảng|Bang|Băng)\s*{re.escape(tb)}"
    if re.search(pat, norm_raw, re.I):
        found_tables.append(tb)
    else:
        missing_tables.append(tb)
print(f"\nTables found ({len(found_tables)}/{len(expected_tables)}): {found_tables}")
print(f"Tables MISSING: {missing_tables}")

# Check key technical keywords
keywords = [
    "10BASE-T", "10BASE2", "10BASE5", "10BASE-F", "100BASE-TX", "100BASE-T4",
    "RS-232", "RS-422", "RS-485", "IEC 1158-2", "FISCO",
    "PROFIBUS-FMS", "PROFIBUS-DP", "PROFIBUS-PA", "DP-V2", "CSRD",
    "CANopen", "DeviceNet", "Modbus", "Modbus Plus", "INTERBUS", "AS-i", "APM",
    "Foundation Fieldbus", "LAS", "High Speed Ethernet", "Industrial Ethernet",
    "CSMA/CD", "CSMA/CA", "Token Passing", "TDMA", "Hamming", "MTBF", "Nyquist", "Shannon",
    "IEC 61131-5", "OPC"
]
missing_kw = [k for k in keywords if not re.search(re.escape(k), norm_raw, re.I)]
print(f"\nKey terms check: {len(keywords)-len(missing_kw)}/{len(keywords)} found | Missing: {missing_kw}")

# Check weird OCR garbled chars (non-Latin, non-Vietnamese, non-math)
weird_chars = Counter()
for ch in norm_raw:
    cp = ord(ch)
    if cp > 127:
        cat = unicodedata.category(ch)
        name = unicodedata.name(ch, "")
        if not any(k in name for k in ["LATIN", "GREEK", "MATHEMATICAL", "MINUS", "DASH", "QUOTE", "BULLET", "ARROW", "SUPER", "SUB", "DEGREE", "MULTIPLICATION", "PLUS-MINUS", "LESS-THAN", "GREATER-THAN", "ALMOST EQUAL", "MICRO", "OHM", "ELLIPSIS", "SECTION", "SPACE", "HYPHEN", "APPROX"]):
            weird_chars[ch] += 1
print(f"\nTop unusual characters (potential OCR noise): {weird_chars.most_common(20)}")

# Save summary report
report = {
    "total_chars": len(raw),
    "detected_pages": len(pages),
    "missing_pages": missing_pages,
    "nfc_diff_pages": nfc_diff,
    "short_pages": short_pages,
    "tables_found": found_tables,
    "tables_missing": missing_tables,
    "missing_keywords": missing_kw,
    "image_links": len(img_links),
    "md_table_rows": len(md_table_lines),
    "latex_spans": len(latex_blocks),
}
with open(REPORT_PATH, "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print(f"\nSaved report to {REPORT_PATH}")
