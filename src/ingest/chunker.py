import json
import os
import re
import unicodedata

PAGES_CLEAN = r"c:\Users\ADMIN\Desktop\hackathon\data\cleaned\pages_clean.json"
COMPILED_KB = r"c:\Users\ADMIN\Desktop\hackathon\data\compiled\bus_comparison_and_formulas.md"
OUT_CHUNKS = r"c:\Users\ADMIN\Desktop\hackathon\data\cleaned\chunks.jsonl"
OUT_PARENTS = r"c:\Users\ADMIN\Desktop\hackathon\data\cleaned\parents.json"

# Exact book_page -> (Chapter, Section, Protocol/Topic) mapping from Table of Contents (PDF p.7-11)
TOC_SECTIONS = [
    (1, "Chương 1: Mở đầu", "1.1 Mạng truyền thông công nghiệp là gì?", "Tổng quan MCN"),
    (2, "Chương 1: Mở đầu", "1.2 Vai trò của mạng truyền thông công nghiệp", "Tổng quan MCN"),
    (4, "Chương 1: Mở đầu", "1.3 Phân loại và đặc trưng các hệ thống MCN", "Phân cấp MCN"),
    (9, "Chương 1: Mở đầu", "1.4-1.5 Nội dung sách và tài liệu tham khảo", "Tổng quan MCN"),
    (11, "Chương 2: Cơ sở kỹ thuật", "2.1.1 Thông tin, dữ liệu và tín hiệu", "Cơ sở truyền thông"),
    (15, "Chương 2: Cơ sở kỹ thuật", "2.1.2 Truyền thông, truyền dữ liệu và truyền tín hiệu", "Cơ sở truyền thông"),
    (19, "Chương 2: Cơ sở kỹ thuật", "2.1.3 Tính năng thời gian thực", "Thời gian thực"),
    (20, "Chương 2: Cơ sở kỹ thuật", "2.2 Chế độ truyền tải (Song song/Nối tiếp, Đồng bộ, Simplex/Duplex, Dải cơ sở/mang/rộng)", "Chế độ truyền tải"),
    (26, "Chương 2: Cơ sở kỹ thuật", "2.3 Cấu trúc mạng - Topology (Bus, Mạch vòng, Hình sao, Cây)", "Topology"),
    (33, "Chương 2: Cơ sở kỹ thuật", "2.4.1-2.4.3 Dịch vụ truyền thông, Giao thức (HDLC, UART), Mô hình lớp", "Giao thức HDLC/UART"),
    (39, "Chương 2: Cơ sở kỹ thuật", "2.4.4 Kiến trúc giao thức OSI", "Mô hình OSI"),
    (48, "Chương 2: Cơ sở kỹ thuật", "2.4.5 Kiến trúc giao thức TCP/IP", "TCP/IP"),
    (50, "Chương 2: Cơ sở kỹ thuật", "2.4.6 Chuẩn MMS (ISO/IEC 9506)", "MMS"),
    (54, "Chương 2: Cơ sở kỹ thuật", "2.5.1-2.5.2 Truy nhập bus & Chủ/tớ (Master/Slave)", "Truy nhập bus"),
    (59, "Chương 2: Cơ sở kỹ thuật", "2.5.3-2.5.4 TDMA & Token Passing", "TDMA / Token Passing"),
    (62, "Chương 2: Cơ sở kỹ thuật", "2.5.5 CSMA/CD", "CSMA/CD"),
    (65, "Chương 2: Cơ sở kỹ thuật", "2.5.6 CSMA/CA", "CSMA/CA"),
    (66, "Chương 2: Cơ sở kỹ thuật", "2.6.1 Bảo toàn dữ liệu (Tỉ lệ lỗi, MTBF, Hamming, Hiệu suất E)", "Bảo toàn dữ liệu"),
    (70, "Chương 2: Cơ sở kỹ thuật", "2.6.2-2.6.3 Bit chẵn lẻ (Parity 1D & 2D)", "Parity bit"),
    (73, "Chương 2: Cơ sở kỹ thuật", "2.6.4-2.6.5 CRC & Nhồi bit (Bit Stuffing)", "CRC & Bit Stuffing"),
    (76, "Chương 2: Cơ sở kỹ thuật", "2.7 Mã hóa bit (NRZ, RZ, Manchester, AFP, FSK)", "Mã hóa bit"),
    (80, "Chương 2: Cơ sở kỹ thuật", "2.8.1 Phương thức truyền dẫn tín hiệu & Trở đầu cuối", "Kỹ thuật truyền dẫn"),
    (85, "Chương 2: Cơ sở kỹ thuật", "2.8.2 RS-232", "RS-232"),
    (90, "Chương 2: Cơ sở kỹ thuật", "2.8.3 RS-422", "RS-422"),
    (91, "Chương 2: Cơ sở kỹ thuật", "2.8.4 RS-485", "RS-485"),
    (98, "Chương 2: Cơ sở kỹ thuật", "2.8.5 MBP (IEC 1158-2)", "MBP IEC 1158-2"),
    (102, "Chương 3: Các thành phần hệ thống mạng", "3.1 Phương tiện truyền dẫn (Nyquist, Shannon, Đôi dây xoắn, Đồng trục, Cáp quang, Vô tuyến)", "Phương tiện truyền dẫn"),
    (112, "Chương 3: Các thành phần hệ thống mạng", "3.2 Giao diện mạng (PLC, PC, Vào/ra phân tán, Thiết bị trường)", "Giao diện mạng"),
    (123, "Chương 3: Các thành phần hệ thống mạng", "3.3 Phần mềm trong hệ thống mạng", "Phần mềm mạng"),
    (126, "Chương 3: Các thành phần hệ thống mạng", "3.4-3.5 Thiết bị liên kết mạng (Repeater, Bridge, Router, Gateway, Hub, Switch)", "Thiết bị liên kết mạng"),
    (134, "Chương 4: Các hệ thống bus tiêu biểu", "4.1.1-4.1.5 PROFIBUS (Kiến trúc, RS-485/MBP, Truy nhập bus, FDL, Khung bức điện)", "PROFIBUS"),
    (144, "Chương 4: Các hệ thống bus tiêu biểu", "4.1.6 PROFIBUS-FMS", "PROFIBUS-FMS"),
    (150, "Chương 4: Các hệ thống bus tiêu biểu", "4.1.7 PROFIBUS-DP", "PROFIBUS-DP"),
    (157, "Chương 4: Các hệ thống bus tiêu biểu", "4.1.8 PROFIBUS-PA", "PROFIBUS-PA"),
    (161, "Chương 4: Các hệ thống bus tiêu biểu", "4.2 CAN (Kiến trúc, CSMA/CA, Khung CAN, Bảo toàn, CANopen, SDS)", "CAN"),
    (174, "Chương 4: Các hệ thống bus tiêu biểu", "4.3 DeviceNet", "DeviceNet"),
    (182, "Chương 4: Các hệ thống bus tiêu biểu", "4.4 Modbus & Modbus Plus", "Modbus"),
    (193, "Chương 4: Các hệ thống bus tiêu biểu", "4.5 INTERBUS", "INTERBUS"),
    (203, "Chương 4: Các hệ thống bus tiêu biểu", "4.6 AS-i (Actuator Sensor Interface)", "AS-i"),
    (212, "Chương 4: Các hệ thống bus tiêu biểu", "4.7 Foundation Fieldbus (H1)", "Foundation Fieldbus"),
    (224, "Chương 4: Các hệ thống bus tiêu biểu", "4.8.1-4.8.7 Ethernet (IEEE 802.3, 10BASE5/2/T/F, Khung MAC, BEB, Hiệu suất, Switch)", "Ethernet"),
    (232, "Chương 4: Các hệ thống bus tiêu biểu", "4.8.8-4.8.10 Fast Ethernet, High Speed Ethernet (HSE), Industrial Ethernet", "Fast Ethernet / HSE / IE"),
    (238, "Chương 5: Một số vấn đề trong tích hợp hệ thống", "5.1-5.2 Thiết kế, đánh giá và lựa chọn giải pháp mạng", "Tích hợp hệ thống"),
    (246, "Chương 5: Một số vấn đề trong tích hợp hệ thống", "5.3.1 Chuẩn IEC 61131-5", "IEC 61131-5"),
    (249, "Chương 5: Một số vấn đề trong tích hợp hệ thống", "5.3.2 OPC (OLE for Process Control)", "OPC"),
    (255, "Phụ lục", "Danh mục thuật ngữ", "Thuật ngữ"),
]

def get_toc_meta(book_page: int):
    if book_page < 1:
        return ("Phần mở đầu", "Lời nói đầu & Mục lục", "Mục lục")
    chosen = TOC_SECTIONS[0]
    for item in TOC_SECTIONS:
        if book_page >= item[0]:
            chosen = item
        else:
            break
    return chosen[1], chosen[2], chosen[3]

def split_into_blocks(text: str):
    """Split text into atomic blocks so Markdown tables are NEVER split mid-table."""
    lines = text.splitlines()
    blocks = []
    cur = []
    in_table = False

    for line in lines:
        is_tbl = line.strip().startswith("|")
        if is_tbl and not in_table:
            if cur:
                blocks.append(("text", "\n".join(cur).strip()))
                cur = []
            in_table = True
            cur.append(line)
        elif not is_tbl and in_table:
            blocks.append(("table", "\n".join(cur).strip()))
            cur = []
            in_table = False
            if line.strip():
                cur.append(line)
        else:
            if not is_tbl and not line.strip():
                if cur:
                    blocks.append(("text", "\n".join(cur).strip()))
                    cur = []
            else:
                cur.append(line)

    if cur:
        blocks.append(("table" if in_table else "text", "\n".join(cur).strip()))
    return [b for b in blocks if b[1]]

def make_child_chunks(blocks, max_chars=750, overlap_chars=120):
    """Group atomic blocks into child chunks without breaking tables."""
    chunks = []
    cur_text = ""
    cur_type = "text"

    for btype, bcontent in blocks:
        if btype == "table":
            if cur_text.strip():
                chunks.append((cur_type, cur_text.strip()))
                cur_text = ""
            # Keep entire table intact (or split only if huge > 2200 chars by rows keeping header)
            if len(bcontent) <= 2200:
                chunks.append(("table", bcontent))
            else:
                tlines = bcontent.splitlines()
                header = "\n".join(tlines[:2])
                buf = header
                for row in tlines[2:]:
                    if len(buf) + len(row) + 1 > 1800 and buf != header:
                        chunks.append(("table", buf))
                        buf = header + "\n" + row
                    else:
                        buf += "\n" + row
                if buf != header:
                    chunks.append(("table", buf))
            cur_type = "text"
        else:
            if len(cur_text) + len(bcontent) + 2 > max_chars and cur_text.strip():
                chunks.append((cur_type, cur_text.strip()))
                tail = cur_text.strip()[-overlap_chars:] if overlap_chars > 0 else ""
                cur_text = (tail + "\n" + bcontent).strip()
            else:
                cur_text = (cur_text + "\n\n" + bcontent).strip() if cur_text else bcontent
    if cur_text.strip():
        chunks.append((cur_type, cur_text.strip()))
    return chunks

def main():
    with open(PAGES_CLEAN, "r", encoding="utf-8") as f:
        pages = json.load(f)

    parents = {}
    children = []
    child_id = 0

    # 1. Process textbook pages (skip cover pages 1-3, keep TOC & all content pages 4..271)
    for p in pages:
        pdf_page = p["pdf_page"]
        book_page = p["book_page"]
        if pdf_page <= 3 or len(p["text"]) < 80:
            continue

        chapter, section, protocol = get_toc_meta(book_page)
        prefix = f"[{chapter} > {section} | Chuẩn: {protocol} | Trang sách: {book_page} (PDF {pdf_page})]"

        parent_id = f"p_{pdf_page:03d}"
        parents[parent_id] = {
            "parent_id": parent_id,
            "pdf_page": pdf_page,
            "book_page": book_page,
            "chapter": chapter,
            "section": section,
            "protocol": protocol,
            "text": f"{prefix}\n{p['text']}",
        }

        blocks = split_into_blocks(p["text"])
        c_list = make_child_chunks(blocks, max_chars=750, overlap_chars=120)
        for ctype, ctext in c_list:
            child_id += 1
            children.append({
                "chunk_id": f"c_{child_id:04d}",
                "parent_id": parent_id,
                "pdf_page": pdf_page,
                "book_page": book_page,
                "chapter": chapter,
                "section": section,
                "protocol": protocol,
                "chunk_type": ctype,
                "text": f"{prefix}\n{ctext}",
            })

    # 2. Add Compiled Knowledge Base (Day 17 LLM Wiki: 8-bus comparison & 12 formula groups)
    if os.path.exists(COMPILED_KB):
        with open(COMPILED_KB, "r", encoding="utf-8") as f:
            comp = unicodedata.normalize("NFC", f.read())
        sections = re.split(r"(?=^##\s+)", comp, flags=re.M)
        for idx, sec in enumerate(sections):
            sec = sec.strip()
            if len(sec) < 80:
                continue
            first_line = sec.splitlines()[0].lstrip("#").strip()
            parent_id = f"compiled_{idx:02d}"
            prefix = f"[Tổng hợp biên dịch | {first_line}]"
            parents[parent_id] = {
                "parent_id": parent_id,
                "pdf_page": 0,
                "book_page": 0,
                "chapter": "Tổng hợp biên dịch",
                "section": first_line,
                "protocol": "Tổng hợp 8 bus & 12 công thức",
                "text": f"{prefix}\n{sec}",
            }
            blocks = split_into_blocks(sec)
            for ctype, ctext in make_child_chunks(blocks, max_chars=900, overlap_chars=100):
                child_id += 1
                children.append({
                    "chunk_id": f"c_{child_id:04d}",
                    "parent_id": parent_id,
                    "pdf_page": 0,
                    "book_page": 0,
                    "chapter": "Tổng hợp biên dịch",
                    "section": first_line,
                    "protocol": "Tổng hợp 8 bus & 12 công thức",
                    "chunk_type": "compiled",
                    "text": f"{prefix}\n{ctext}",
                })

    # 3. Add Digitized 125 Figures & Diagrams Catalog (Multimodal VLM Figure-to-Text)
    FIGURES_MD = os.path.join(os.path.dirname(COMPILED_KB), "figures_catalog.md")
    if os.path.exists(FIGURES_MD):
        with open(FIGURES_MD, "r", encoding="utf-8") as f:
            fig_raw = unicodedata.normalize("NFC", f.read())
        fig_sections = re.split(r"(?=^##\s+Hình vẽ Trang sách )", fig_raw, flags=re.M)
        for sec in fig_sections:
            sec = sec.strip()
            m_hdr = re.match(r"^##\s+Hình vẽ Trang sách (\d+)\s*\(PDF (\d+)\s*—\s*([^)]+)\)", sec)
            if not m_hdr:
                continue
            bp = int(m_hdr.group(1))
            pp = int(m_hdr.group(2))
            fids_str = m_hdr.group(3).strip()
            chapter, section, protocol = get_toc_meta(bp)
            body = sec[sec.find("\n") + 1:].strip().strip("-").strip()
            if len(body) < 40:
                continue
            prefix = f"[Mô tả Hình vẽ/Sơ đồ | {fids_str} | {chapter} > {section} | Trang sách: {bp} (PDF {pp})]"
            parent_id = f"p_{pp:03d}" if f"p_{pp:03d}" in parents else f"fig_{pp:03d}"
            if parent_id not in parents:
                parents[parent_id] = {
                    "parent_id": parent_id,
                    "pdf_page": pp,
                    "book_page": bp,
                    "chapter": chapter,
                    "section": section,
                    "protocol": protocol,
                    "text": f"{prefix}\n{body}",
                }
            child_id += 1
            children.append({
                "chunk_id": f"c_{child_id:04d}",
                "parent_id": parent_id,
                "pdf_page": pp,
                "book_page": bp,
                "chapter": chapter,
                "section": section,
                "protocol": protocol,
                "chunk_type": "figure",
                "text": f"{prefix}\n{body}",
            })

    with open(OUT_PARENTS, "w", encoding="utf-8") as f:
        json.dump(parents, f, ensure_ascii=False, indent=2)

    with open(OUT_CHUNKS, "w", encoding="utf-8") as f:
        for ch in children:
            f.write(json.dumps(ch, ensure_ascii=False) + "\n")

    types = {}
    for ch in children:
        types[ch["chunk_type"]] = types.get(ch["chunk_type"], 0) + 1
    avg_len = sum(len(c["text"]) for c in children) / max(len(children), 1)
    print(f"Built {len(parents)} parent docs -> {OUT_PARENTS}")
    print(f"Built {len(children)} child chunks -> {OUT_CHUNKS} (avg {avg_len:.0f} chars)")
    print(f"Chunk types: {types}")

if __name__ == "__main__":
    main()
