"""
Lightweight Deterministic Industrial Networking Knowledge Graph (0B params, <0.3 ms CPU).
100% grounded in Hoàng Minh Sơn (2006) — Giáo trình Mạng truyền thông công nghiệp (Chapters 1–5).
20 core entities + 16 reverse cross-chapter relation tags for 1-hop bidirectional graph traversal.
"""
import re
from typing import Optional
from src.retrieval.tokenizer import normalize_nfc


KG_ENTITIES: dict[str, dict] = {
    # ---------------- CHƯƠNG 1 ----------------
    "Phân cấp mạng công nghiệp": {
        "aliases": ["phân cấp", "cấp mạng", "cấp trường", "mes", "erp", "mô hình phân cấp"],
        "page": "Chương 1 — Mục 1.2 (tr.15–22)",
        "facts": [
            "5 cấp mạng từ dưới lên trên: (1) Cấp chấp hành – cảm biến / cấp trường -> (2) Cấp điều khiển -> (3) Cấp điều khiển giám sát -> (4) Cấp điều hành sản xuất (MES) -> (5) Cấp quản lý công ty (ERP)",
            "Càng xuống cấp dưới: yêu cầu thời gian thực càng khắt khe (ms), lượng dữ liệu mỗi gói nhỏ (bit/byte), khoảng cách ngắn",
            "Càng lên cấp trên: lượng dữ liệu lớn (MB/GB), khoảng cách rộng (LAN/WAN), thời gian thực mềm hơn",
        ],
        "tags": ["thời gian thực", "cấp trường"],
    },
    # ---------------- CHƯƠNG 2 ----------------
    "Mô hình ISO/OSI": {
        "aliases": ["iso/osi", "mô hình osi", "bảy lớp", "7 lớp", "lớp con mac", "lớp con llc", "epa", "ba lớp"],
        "page": "Chương 2 — Mục 2.1 (tr.27–38)",
        "facts": [
            "7 lớp ISO/OSI từ thấp lên cao: (1) Vật lý (Physical), (2) Liên kết dữ liệu (Data Link — gồm 2 lớp con MAC và LLC), (3) Mạng (Network), (4) Vận chuyển (Transport), (5) Phiên (Session), (6) Trình diễn (Presentation), (7) Ứng dụng (Application)",
            "Kiến trúc rút gọn EPA (Enhanced Performance Architecture) cho bus trường công nghiệp chỉ dùng 3 lớp: Lớp 1 (Vật lý), Lớp 2 (Liên kết dữ liệu) và Lớp 7 (Ứng dụng) để giảm độ trễ thời gian thực",
        ],
        "tags": ["osi", "lớp 1", "lớp 2", "lớp 3", "lớp 7"],
    },
    "Chế độ truyền & Đồng bộ": {
        "aliases": ["đơn công", "bán song công", "song công", "half-duplex", "full-duplex", "không đồng bộ", "uart", "băng gốc", "baseband"],
        "page": "Chương 2 — Mục 2.2 & 2.3 (tr.39–50)",
        "facts": [
            "3 chế độ truyền theo hướng: Đơn công (Simplex — 1 chiều), Bán song công (Half-duplex — 2 chiều luân phiên), Song công toàn phần (Full-duplex — 2 chiều đồng thời)",
            "Truyền không đồng bộ (UART): khung ký tự gồm bit Start, 5–8 bit dữ liệu, bit Parity (tùy chọn) và 1–2 bit Stop; không cần dây xung nhịp riêng",
            "Truyền đồng bộ: gửi theo khối/khung lớn có dãy cờ đầu/cuối, hiệu suất cao hơn truyền không đồng bộ",
        ],
        "tags": ["full-duplex", "half-duplex"],
    },
    "Cấu trúc mạng (Topology)": {
        "aliases": ["cấu trúc mạng", "topology", "đường thẳng", "mạch vòng", "hình sao", "hình cây", "daisy-chain"],
        "page": "Chương 2 — Mục 2.4 (tr.51–57)",
        "facts": [
            "4 cấu trúc mạng cơ bản: Đường thẳng (Bus), Mạch vòng (Ring), Hình sao (Star) và Hình cây (Tree)",
            "Cấu trúc Bus: tiết kiệm dây, dễ mở rộng, cần điện trở chặn đầu cuối chống phản xạ tín hiệu",
            "Cấu trúc Star (Hub/Switch): dễ cô lập lỗi từng nhánh nhưng phụ thuộc nút trung tâm",
            "Cấu trúc Ring: truyền tuần tự qua từng trạm (như INTERBUS), dễ định vị điểm đứt cáp",
        ],
        "tags": ["ring", "cấu trúc vòng", "bus", "star"],
    },
    "Truy nhập bus (Mục 2.5)": {
        "aliases": ["truy nhập bus", "master/slave", "tdma", "token passing", "csma/cd", "csma/ca", "tiền định"],
        "page": "Chương 2 — Mục 2.5 (tr.58–68)",
        "facts": [
            "Nhóm tiền định (Deterministic): Master/Slave (Modbus, AS-i, PROFIBUS-DP nhánh tớ), TDMA (khe thời gian cố định), Token Passing (luân chuyển thẻ bài: PROFIBUS, Foundation Fieldbus)",
            "Nhóm ngẫu nhiên: CSMA/CD (phát hiện xung đột & lùi BEB: Ethernet cổ điển IEEE 802.3)",
            "CSMA/CA (CAN, DeviceNet): phân xử ưu tiên theo mã định danh ID không phá hủy bit (bit trội 0 thắng bit lặn 1)",
        ],
        "tags": ["master/slave", "tdma", "token passing", "csma/cd", "csma/ca", "tiền định"],
    },
    "Bảo toàn dữ liệu (Mục 2.6)": {
        "aliases": ["bảo toàn dữ liệu", "hamming", "khoảng cách hamming", "parity", "bit chẵn lẻ", "crc", "nhồi bit", "bit stuffing"],
        "page": "Chương 2 — Mục 2.6 (tr.69–76)",
        "facts": [
            "Khoảng cách Hamming (HD): phát hiện chắc chắn tối đa k = HD - 1 bit lỗi; sửa được tối đa t = floor((HD - 1)/2) bit lỗi",
            "Kiểm tra chẵn lẻ (Parity 1 chiều): HD = 2 (phát hiện lỗi lẻ bit); Parity 2 chiều (LRC + VRC): HD = 4 (phát hiện 3 bit lỗi, sửa 1 bit lỗi đơn)",
            "CRC (Cyclic Redundancy Check): chia đa thức nhị phân (XOR không nhớ), độ tin cậy phát hiện lỗi cụm rất cao (HD >= 4)",
            "Bit Stuffing (HDLC/CAN): chèn thêm 1 bit ngược sau 5 bit giống nhau liên tiếp để tránh trùng cờ và duy trì đồng bộ nhịp",
        ],
        "tags": ["crc", "parity", "hamming", "bit stuffing"],
    },
    "Mã hóa bit (Mục 2.7)": {
        "aliases": ["mã hóa bit", "mã hoá bit", "nrz", "manchester", "fsk", "apm", "afp", "dòng một chiều"],
        "page": "Chương 2 — Mục 2.7 (tr.77–84)",
        "facts": [
            "NRZ: hiệu suất băng thông cao nhưng KHÔNG tự đồng bộ nhịp và KHÔNG triệt tiêu dòng một chiều",
            "RZ: đồng bộ tốt hơn NRZ nhưng tốn băng thông gấp đôi và vẫn còn thành phần một chiều",
            "Manchester-II: chuyển mức giữa mỗi chu kỳ bit -> tự đồng bộ nhịp tốt và triệt tiêu hoàn toàn dòng một chiều (Ethernet 10M, MBP/PROFIBUS-PA/FF H1)",
            "FSK (dịch tần): dùng 2 tần số phân biệt 0 và 1 -> chống nhiễu tốt, triệt tiêu dòng một chiều (HART)",
            "APM (Alternating Pulse Modulation): xung sin luân phiên -> triệt tiêu dòng một chiều và tự đồng bộ (AS-i)",
        ],
        "tags": ["nrz", "manchester", "fsk", "apm", "triệt tiêu dòng một chiều", "đồng bộ nhịp"],
    },
    "RS-232 / RS-422 / RS-485": {
        "aliases": ["rs-232", "rs-422", "rs-485", "chặn đầu cuối", "termination", "hình 2.45", "hình 2.36", "db-9"],
        "page": "Chương 2 — Mục 2.8 (tr.85–95, Hình 2.36 & 2.45)",
        "facts": [
            "RS-232: truyền không đối xứng, logic âm (+3V..+15V = logic 0; -3V..-15V = logic 1), điểm-điểm (1 phát – 1 thu), ≤ 15 m; DB-9: chân 2 RxD, chân 3 TxD, chân 5 GND",
            "RS-422: truyền vi sai cân bằng, 1 phát – tối đa 10 thu, ≤ 1200 m",
            "RS-485: truyền vi sai cân bằng (2 dây bán song công hoặc 4 dây), đa điểm tối đa 32 tải đơn vị (UL) trên 1 đoạn, tốc độ tới 10–12 Mbit/s, ≤ 1200 m",
            "4 phương pháp chặn đầu cuối RS-485/422 (Hình 2.45): (1) Điện trở đơn song song R_T ≈ 120 Ω, (2) Chặn nối tiếp RC (giảm tiêu hao DC), (3) Mạng phân cực 3 điện trở (fail-safe bias), (4) Diode kẹp xung",
        ],
        "tags": ["rs-232", "rs-422", "rs-485", "termination"],
    },
    # ---------------- CHƯƠNG 3 ----------------
    "Môi trường truyền dẫn (Mục 3.1)": {
        "aliases": ["cáp quang", "cáp đồng trục", "đôi dây xoắn", "utp", "stp", "hình 3.7", "môi trường truyền dẫn", "vô tuyến"],
        "page": "Chương 3 — Mục 3.1 (tr.112–126, Hình 3.7)",
        "facts": [
            "Cáp đôi dây xoắn: STP có lớp vỏ bọc chống nhiễu điện từ tốt hơn UTP; xoắn đôi giúp triệt tiêu nhiễu xuyên âm và nhiễu cảm ứng",
            "Cáp đồng trục: băng thông rộng hơn cáp xoắn không bọc, chống nhiễu tốt (dùng trong 10BASE5 dày 500m, 10BASE2 mảnh 185m)",
            "Cáp quang (Hình 3.7): điều kiện phản xạ toàn phần là chiết suất lõi n1 > chiết suất vỏ bọc n2; miễn nhiễm hoàn toàn nhiễu điện từ (EMI), cách ly điện tuyệt đối, truyền xa và tốc độ rất cao",
        ],
        "tags": ["cáp quang", "stp", "utp", "cáp đồng trục"],
    },
    "Thiết bị liên kết mạng (Mục 3.4)": {
        "aliases": ["repeater", "bridge", "switch", "router", "gateway", "liên kết mạng", "bộ lặp", "cầu nối", "bộ chuyển mạch"],
        "page": "Chương 3 — Mục 3.4 (tr.135–145)",
        "facts": [
            "Repeater (Bộ lặp): Lớp 1 (Vật lý), khuếch đại/tái tạo tín hiệu để mở rộng chiều dài cáp và số lượng trạm",
            "Bridge / Switch (Cầu nối / Chuyển mạch): Lớp 2 (Liên kết dữ liệu), lọc và chuyển tiếp khung theo địa chỉ MAC, phân tách miền xung đột",
            "Router (Bộ định tuyến): Lớp 3 (Mạng), định tuyến gói tin giữa các mạng khác nhau theo địa chỉ mạng/IP",
            "Gateway (Cổng nối): Lớp 4 đến Lớp 7 (Ứng dụng), chuyển đổi giao thức giữa hai hệ thống mạng hoàn toàn khác nhau",
        ],
        "tags": ["lớp 1", "lớp 2", "lớp 3", "lớp 7", "osi"],
    },
    # ---------------- CHƯƠNG 4 ----------------
    "PROFIBUS-DP": {
        "aliases": ["profibus-dp", "profibus dp", "dpm1", "dpm2"],
        "page": "Chương 4 — Mục 4.1 (tr.155–165)",
        "facts": [
            "Truyền dẫn: RS-485 (STP, 9,6 kbit/s đến 12 Mbit/s) hoặc cáp quang; Mã hóa bit: NRZ",
            "Truy nhập bus: Token Passing giữa các trạm chủ (DPM1/DPM2) kết hợp Master/Slave với trạm tớ",
            "Mô hình OSI: Lớp 1 (Vật lý), Lớp 2 (FDL) và Giao diện người dùng (DDLM)",
        ],
        "tags": ["rs-485", "nrz", "token passing", "master/slave", "cáp quang"],
    },
    "PROFIBUS-PA": {
        "aliases": ["profibus-pa", "profibus pa"],
        "page": "Chương 4 — Mục 4.1 (tr.157, 166)",
        "facts": [
            "Truyền dẫn: MBP (Manchester Bus Powered, IEC 1158-2) tốc độ cố định 31,25 kbit/s",
            "Mã hóa bit: Manchester đồng bộ (triệt tiêu dòng một chiều); đồng tải nguồn nuôi trên 2 dây, an toàn cháy nổ (Ex / Intrinsic Safety)",
            "Ứng dụng: Tự động hóa quá trình (hóa chất, dầu khí)",
        ],
        "tags": ["mbp", "iec 1158-2", "31,25 kbit/s", "31.25 kbit/s", "manchester", "an toàn cháy nổ", "đồng tải nguồn"],
    },
    "PROFIBUS-FMS": {
        "aliases": ["profibus-fms", "profibus fms"],
        "page": "Chương 4 — Mục 4.1 (tr.155–156)",
        "facts": [
            "Truyền dẫn: RS-485 hoặc cáp quang; Mã hóa bit: NRZ; Truy nhập: Token Passing",
            "Mô hình OSI: Lớp 1, Lớp 2 (FDL) và Lớp 7 (FMS/LLI); ứng dụng giao tiếp đa năng giữa các bộ điều khiển/máy tính",
        ],
        "tags": ["rs-485", "nrz", "token passing", "lớp 7"],
    },
    "CAN & DeviceNet": {
        "aliases": ["can bus", "mạng can", "chuẩn can", "canopen", "devicenet", "cip"],
        "page": "Chương 4 — Mục 4.2 & 4.3 (tr.169–185)",
        "facts": [
            "CAN: Truy nhập CSMA/CA (phân xử ưu tiên ID không phá hủy bit — bit trội 0 thắng bit lặn 1); tốc độ tối đa 1 Mbit/s (≤ 40 m)",
            "CAN: Mã hóa NRZ + nhồi bit (Bit Stuffing sau 5 bit giống nhau); kiểm soát lỗi CRC 15 bit",
            "DeviceNet: Xây dựng trên nền CAN (Lớp 1 & 2) + giao thức ứng dụng hướng đối tượng CIP (Common Industrial Protocol), cấp nguồn trên cáp 4 dây",
        ],
        "tags": ["csma/ca", "nrz", "bit stuffing", "crc", "cip"],
    },
    "Modbus": {
        "aliases": ["modbus", "modbus rtu", "modbus ascii", "modbus tcp"],
        "page": "Chương 4 — Mục 4.4 (tr.186–194)",
        "facts": [
            "Truy nhập: Master/Slave (RS-485/RS-232) hoặc Client/Server (Modbus/TCP trên Ethernet cổng 502)",
            "Modbus RTU: mã hóa nhị phân 8 bit, kiểm soát lỗi CRC-16 (16 bit), khoảng lặng 3,5 ký tự",
            "Modbus ASCII: mã hóa Hex ASCII 7 bit, kiểm soát lỗi LRC (8 bit), bắt đầu ':' và kết thúc CR/LF",
        ],
        "tags": ["rs-485", "rs-232", "master/slave", "crc", "lrc", "ethernet"],
    },
    "INTERBUS": {
        "aliases": ["interbus"],
        "page": "Chương 4 — Mục 4.5 (tr.195–202)",
        "facts": [
            "Cấu trúc vòng (Ring) chủ động (thanh ghi dịch nối tiếp), truyền dẫn RS-485 hoặc cáp quang, mã hóa bit NRZ (mạch vòng chính)",
            "Truyền song công toàn phần (Full-duplex) trong 1 chu kỳ quét vòng; tốc độ 500 kbit/s hoặc 2 Mbit/s; tối đa 256–512 thiết bị; FCS 32 bit (16 bit CRC + 16 bit CNTR)",
        ],
        "tags": ["rs-485", "nrz", "cáp quang", "ring", "cấu trúc vòng", "full-duplex", "crc"],
    },
    "AS-i": {
        "aliases": ["as-i", "as-interface", "actuator sensor interface"],
        "page": "Chương 4 — Mục 4.6 (tr.203–211)",
        "facts": [
            "Tốc độ truyền: 167 kbit/s, chu kỳ bus ~5 ms cho 31 trạm tớ (62 trạm bản mở rộng)",
            "Mã hóa bit: APM (Alternating Pulse Modulation) triệt tiêu dòng một chiều và tự đồng bộ nhịp",
            "Cáp truyền: Cáp dẹt 2 dây màu vàng đồng tải nguồn nuôi và tín hiệu; không cần điện trở chặn đầu cuối; Truy nhập Master/Slave",
        ],
        "tags": ["apm", "master/slave", "đồng tải nguồn", "triệt tiêu dòng một chiều"],
    },
    "Foundation Fieldbus": {
        "aliases": ["foundation fieldbus", "ff h1", "ff-h1", "hse", "las", "link active scheduler"],
        "page": "Chương 4 — Mục 4.7 (tr.212–223)",
        "facts": [
            "Nhánh H1: Truyền dẫn MBP (IEC 1158-2), tốc độ 31,25 kbit/s, mã hóa Manchester, đồng tải nguồn nuôi và an toàn cháy nổ",
            "Nhánh HSE (High Speed Ethernet): Tốc độ 100 Mbit/s dựa trên Fast Ethernet (IEEE 802.3u)",
            "Truy nhập bus H1: Trạm chủ LAS (Link Active Scheduler) kết hợp Token Passing",
            "Chức năng: Hỗ trợ phân tán các khối chức năng điều khiển (AI, AO, PID) xuống thiết bị trường; đối tượng ảo VFD",
        ],
        "tags": ["mbp", "iec 1158-2", "31,25 kbit/s", "31.25 kbit/s", "manchester", "an toàn cháy nổ", "đồng tải nguồn", "fast ethernet", "token passing"],
    },
    "Industrial Ethernet": {
        "aliases": ["ethernet", "10base-t", "10base2", "10base5", "100base-tx", "ieee 802.3"],
        "page": "Chương 4 — Mục 4.8 (tr.224–236)",
        "facts": [
            "Chuẩn IEEE 802.3: CSMA/CD (nửa song công) hoặc Switch song công toàn phần (loại bỏ xung đột)",
            "10BASE5: đồng trục dày 500 m (vampire tap); 10BASE2: đồng trục mảnh 185 m (BNC); 10BASE-T/100BASE-TX: đôi dây xoắn UTP/STP 100 m (RJ-45)",
            "Mã hóa bit: Manchester (10 Mbit/s), 4B/5B + MLT-3 (100BASE-TX)",
        ],
        "tags": ["csma/cd", "manchester", "fast ethernet", "switch", "stp", "utp"],
    },
    # ---------------- CHƯƠNG 5 ----------------
    "OPC & Chuẩn ứng dụng (Ch.5)": {
        "aliases": ["opc", "opc-server", "opc-group", "opc-item", "hình 5.2", "mms", "iso 9506", "iec 61131", "fdt", "dtm", "eddl", "hart", "tích hợp thiết bị"],
        "page": "Chương 5 (tr.240–265, Hình 5.2)",
        "facts": [
            "Kiến trúc phân cấp của một OPC-Server (Hình 5.2) gồm đầy đủ 3 đối tượng thành phần từ cao xuống thấp: OPC-Server, OPC-Group và OPC-Item",
            "OPC cổ điển dựa trên công nghệ COM/DCOM của Microsoft Windows (OPC DA, OPC A&E, OPC HDA)",
            "MMS (Manufacturing Message Specification): chuẩn ứng dụng ISO 9506 (mô hình VMD); IEC 61131-5: truyền thông giữa các PLC",
            "HART: điều chế FSK chồng trên tín hiệu analog 4–20 mA (1200 Hz = bit 1, 2200 Hz = bit 0); FDT/DTM và EDDL: chuẩn tích hợp/cấu hình thiết bị trường",
        ],
        "tags": ["opc-server", "opc-group", "opc-item", "com/dcom", "fsk"],
    },
}

REVERSE_TAG_PATTERNS: list[tuple[str, str]] = [
    (r"\bmbp\b|iec\s*1158-2|31[,\.]25\s*kbit", "mbp"),
    (r"\brs-?485\b", "rs-485"),
    (r"\brs-?232\b", "rs-232"),
    (r"\bmanchester\b", "manchester"),
    (r"triệt tiêu dòng một chiều|thành phần một chiều", "triệt tiêu dòng một chiều"),
    (r"đồng tải nguồn|cấp nguồn qua (?:đường )?bus", "đồng tải nguồn"),
    (r"an toàn cháy nổ|intrinsic safety|\bex\b", "an toàn cháy nổ"),
    (r"token\s*passing|thẻ bài", "token passing"),
    (r"master\s*/\s*slave|chủ\s*/\s*tớ", "master/slave"),
    (r"csma\s*/\s*cd", "csma/cd"),
    (r"csma\s*/\s*ca", "csma/ca"),
    (r"\bnrz\b", "nrz"),
    (r"\bfsk\b", "fsk"),
    (r"\bcrc\b", "crc"),
    (r"cáp quang", "cáp quang"),
    (r"song công toàn phần|full-?duplex", "full-duplex"),
]


def query_kg_context(question: str, options: Optional[list[str]] = None, max_chars: int = 950) -> str:
    """
    Deterministic 1-hop Knowledge Graph lookup (<0.3 ms, 0B params).
    Returns a compact grounded summary string or "" if no strong graph match.
    """
    q_norm = normalize_nfc(question or "").lower()
    opts_norm = " ".join(normalize_nfc(o or "").lower() for o in (options or []))
    full_norm = q_norm + " " + opts_norm

    matched_entities: list[str] = []

    # 1. Direct entity match in question (highest precision)
    for ent, info in KG_ENTITIES.items():
        if any(alias in q_norm for alias in info["aliases"]):
            matched_entities.append(ent)

    # 2. Reverse property match in question (cross-chapter multi-hop queries)
    rev_lines: list[str] = []
    for pat, tag in REVERSE_TAG_PATTERNS:
        if re.search(pat, q_norm, re.I):
            ents_with_tag = [ent for ent, info in KG_ENTITIES.items() if tag in info.get("tags", [])]
            if len(ents_with_tag) >= 2:
                rev_lines.append(f"- Thuộc tính [{tag.upper()}] xuất hiện ở: {', '.join(ents_with_tag)}.")
                for e in ents_with_tag:
                    if e not in matched_entities and any(a in full_norm for a in KG_ENTITIES[e]["aliases"]):
                        matched_entities.append(e)

    if not matched_entities and not rev_lines:
        return ""

    parts: list[str] = ["[ĐỒ THỊ TRI THỨC LIÊN CHƯƠNG — TỔNG HỢP TỪ GIÁO TRÌNH]"]
    parts.extend(rev_lines[:3])

    for ent in matched_entities[:3]:
        info = KG_ENTITIES[ent]
        parts.append(f"• {ent} ({info['page']}):")
        for f in info["facts"]:
            parts.append(f"  - {f}")

    out = "\n".join(parts)
    if len(out) > max_chars:
        out = out[:max_chars].rsplit("\n", 1)[0]
    return out.strip()


def query_math_formula_kg(question: str, options: Optional[list[str]] = None) -> str:
    """
    Selective Formula Knowledge Graph (0B params, <0.1 ms) for the 2 error-prone
    formula families (AS-i cycle time & Propagation delay T_s / CSMA).
    Returns "" for all other math families (CRC, Parity, Bit Stuffing, Nyquist, Efficiency)
    to guarantee zero interference.
    """
    q_norm = normalize_nfc(question or "").lower()
    parts: list[str] = []

    # 1. AS-i cycle time (Hoang Minh Son pp. 210-211)
    if re.search(r"as-?i\b|as-?interface", q_norm) and re.search(
        r"chu\s*kỳ|thời\s*gian|slave|trạm|bức\s*điện|lỗi|ms|µs|us", q_norm
    ):
        parts.append(
            "• Chu kỳ mạng AS-i (Hoàng Minh Sơn, tr. 210–211):\n"
            "  - Công thức chuẩn: T_cycle = (N_slave + 2 + N_error) * 25 * 6 µs = (N_slave + 2 + N_error) * 0.15 ms.\n"
            "  - BẮT BUỘC luôn cộng +2 bức điện quản trị (1 bức điện tìm trạm mới + 1 bức điện quản trị/tham số hóa).\n"
            "  - Ưu tiên gọi hàm có sẵn trong <python>: result = calc_asi_cycle_ms(n_slaves, n_errors) (tự cộng +2, trả về đơn vị ms)."
        )

    # 2. Propagation delay T_s & CSMA/CD, CSMA/CA (Hoang Minh Son pp. 19, 64-68)
    if re.search(
        r"lan\s*truyền|tốc\s*độ\s*truyền\s*sóng|hệ\s*số\s*vận\s*tốc|hằng\s*số\s*điện\s*môi|csma\s*/\s*c[da]|độ\s*dài\s*khung\s*tối\s*thiểu|chiều\s*dài\s*cáp\s*tối\s*đa",
        q_norm,
    ):
        parts.append(
            "• Thời gian lan truyền T_s & CSMA/CD, CSMA/CA (Hoàng Minh Sơn, tr. 19, 64–68):\n"
            "  - c = 3e8 m/s. Hệ số vận tốc k < 1 (VD 0.66, 0.67): T_s = l / (k * c). Hằng số điện môi eps > 1 (VD 2.25, 4): T_s = l * sqrt(eps) / c.\n"
            "  - Đổi đơn vị: 1 s = 1e3 ms = 1e6 µs; 1 Mbit/s = 1e6 bit/s; 1 kbit/s = 1e3 bit/s.\n"
            "  - CSMA/CD luôn có hệ số 2 (đi-về 2*T_s): n_min = 2 * l * v / (k * c).\n"
            "  - Ưu tiên gọi hàm có sẵn trong <python>: calc_ts(l_m, k=...) hoặc calc_ts(l_m, eps=...), calc_csmacd_nmin(l_m, v_bps, k=...), calc_csmaca_lmax(v_bps, k=...)."
        )

    if not parts:
        return ""
    return "[TÓM TẮT CÔNG THỨC CHUẨN GIÁO TRÌNH]\n" + "\n".join(parts)
