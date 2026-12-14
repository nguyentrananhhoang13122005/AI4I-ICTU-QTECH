"""
Lightweight Deterministic Industrial Networking Knowledge Graph (0B params, <1 ms CPU).
100% grounded in Hoàng Minh Sơn (2006) — Giáo trình Mạng truyền thông công nghiệp.
Supports bidirectional 1-hop graph traversal (Entity -> Properties & Property -> Entities)
to improve cross-chapter Multi-select RAG without adding LLM latency or parameters.
"""
import re
from typing import Optional
from src.retrieval.tokenizer import normalize_nfc


# Ground-truth Entity -> Relations -> Values triples (100% from the textbook)
KG_ENTITIES: dict[str, dict] = {
    "PROFIBUS-DP": {
        "aliases": ["profibus-dp", "profibus dp"],
        "page": "Mục 4.1 (tr.155–165)",
        "facts": [
            "Truyền dẫn: RS-485 (cáp đôi dây xoắn STP, tốc độ 9,6 kbit/s đến 12 Mbit/s) hoặc cáp quang",
            "Mã hóa bit: NRZ",
            "Truy nhập bus: Token Passing giữa các trạm chủ (DPM1/DPM2) kết hợp Master/Slave với trạm tớ",
            "Ứng dụng: Tự động hóa xí nghiệp/dây chuyền, vào/ra phân tán tốc độ cao",
            "Mô hình OSI: Chỉ sử dụng Lớp 1 (Vật lý), Lớp 2 (FDL) và Giao diện người dùng (DDLM)",
        ],
        "tags": ["rs-485", "nrz", "token passing", "master/slave", "cáp quang"],
    },
    "PROFIBUS-PA": {
        "aliases": ["profibus-pa", "profibus pa"],
        "page": "Mục 4.1 (tr.157, 166)",
        "facts": [
            "Truyền dẫn: MBP (Manchester Bus Powered, chuẩn IEC 1158-2) tốc độ cố định 31,25 kbit/s",
            "Mã hóa bit: Manchester đồng bộ (triệt tiêu dòng một chiều)",
            "Đặc điểm: Đồng tải nguồn nuôi và tín hiệu trên 2 dây, an toàn cháy nổ (Ex / Intrinsic Safety)",
            "Ứng dụng: Tự động hóa quá trình (hóa chất, dầu khí, thực phẩm)",
        ],
        "tags": ["mbp", "iec 1158-2", "31,25 kbit/s", "31.25 kbit/s", "manchester", "an toàn cháy nổ", "đồng tải nguồn"],
    },
    "PROFIBUS-FMS": {
        "aliases": ["profibus-fms", "profibus fms"],
        "page": "Mục 4.1 (tr.155–156)",
        "facts": [
            "Truyền dẫn: RS-485 hoặc cáp quang",
            "Mô hình OSI: Sử dụng Lớp 1, Lớp 2 (FDL) và Lớp 7 (FMS/LLI)",
            "Ứng dụng: Giao tiếp đa năng giữa các bộ điều khiển/máy tính cấp điều khiển giám sát",
        ],
        "tags": ["rs-485", "token passing", "lớp 7"],
    },
    "Foundation Fieldbus": {
        "aliases": ["foundation fieldbus", "ff h1", "ff-h1", "hse", "las", "link active scheduler"],
        "page": "Mục 4.7 (tr.212–223)",
        "facts": [
            "Nhánh H1: Truyền dẫn MBP (IEC 1158-2), tốc độ cố định 31,25 kbit/s, mã hóa Manchester, đồng tải nguồn nuôi và an toàn cháy nổ",
            "Nhánh HSE (High Speed Ethernet): Tốc độ 100 Mbit/s dựa trên Fast Ethernet (IEEE 802.3u)",
            "Truy nhập bus H1: Điều khiển tập trung qua trạm chủ LAS (Link Active Scheduler) kết hợp Token Passing",
            "Chức năng nổi bật: Hỗ trợ phân tán các khối chức năng điều khiển (Function Blocks: AI, AO, PID) xuống trực tiếp thiết bị trường",
            "Đối tượng ảo: VFD (Virtual Field Device), mô tả thiết bị bằng DD (Device Description)",
        ],
        "tags": ["mbp", "iec 1158-2", "31,25 kbit/s", "31.25 kbit/s", "manchester", "an toàn cháy nổ", "đồng tải nguồn", "fast ethernet", "100 mbit/s", "token passing"],
    },
    "AS-i": {
        "aliases": ["as-i", "as-interface", "actuator sensor interface"],
        "page": "Mục 4.6 (tr.203–211)",
        "facts": [
            "Tốc độ truyền: 167 kbit/s, chu kỳ bus tối đa ~5 ms cho 31 trạm tớ (tối đa 62 trạm với chuẩn mở rộng)",
            "Mã hóa bit: APM (Alternating Pulse Modulation) giúp triệt tiêu dòng một chiều và tự đồng bộ nhịp",
            "Cáp truyền: Cáp dẹt 2 dây màu vàng (chống cắm ngược cực) đồng tải nguồn nuôi 24V/30V DC và tín hiệu; cho phép cấu trúc mạng cây/sao/đường thẳng tự do không cần điện trở chặn đầu cuối",
            "Truy nhập bus: Master/Slave (1 chủ duy nhất quét tuần tự các trạm tớ)",
            "Ứng dụng: Cấp chấp hành – cảm biến (tầng thấp nhất), kết nối cảm biến/cơ cấu chấp hành nhị phân",
        ],
        "tags": ["apm", "master/slave", "đồng tải nguồn", "triệt tiêu dòng một chiều"],
    },
    "CAN": {
        "aliases": ["can bus", "mạng can", "chuẩn can", "canopen", "devicenet"],
        "page": "Mục 4.2 & 4.3 (tr.169–185)",
        "facts": [
            "Truy nhập bus: CSMA/CA (phân xử theo mức ưu tiên định danh ID không phá hủy bit — bit trội 0 thắng bit lặn 1)",
            "Tốc độ truyền: Tối đa 1 Mbit/s (dây ≤ 40 m), giảm theo chiều dài dây (125 kbit/s ở 500 m)",
            "Mã hóa bit: NRZ kết hợp nhồi bit (Bit Stuffing sau 5 bit giống nhau liên tiếp)",
            "Kiểm soát lỗi: CRC 15 bit, kiểm tra khung, ACK và giám sát bit",
            "DeviceNet: Xây dựng trên nền CAN (Lớp 1 & 2) kết hợp giao thức ứng dụng hướng đối tượng CIP (Common Industrial Protocol), hỗ trợ cấp nguồn trên cáp 4 dây",
        ],
        "tags": ["csma/ca", "nrz", "bit stuffing", "crc", "cip"],
    },
    "Modbus": {
        "aliases": ["modbus", "modbus rtu", "modbus ascii", "modbus tcp"],
        "page": "Mục 4.4 (tr.186–194)",
        "facts": [
            "Truy nhập bus: Master/Slave (trên đường nối tiếp RS-485/RS-232) hoặc Client/Server (Modbus/TCP trên Ethernet cổng 502)",
            "Chế độ Modbus RTU: Mã hóa nhị phân 8 bit, kiểm soát lỗi bằng CRC-16 (16 bit), khoảng lặng 3,5 ký tự đánh dấu đầu/cuối khung",
            "Chế độ Modbus ASCII: Mã hóa ký tự Hex ASCII 7 bit, kiểm soát lỗi bằng LRC (8 bit), bắt đầu bằng ':' và kết thúc bằng CR/LF",
            "Mô hình dữ liệu: 4 bảng thanh ghi (Coils, Discrete Inputs, Input Registers, Holding Registers)",
        ],
        "tags": ["rs-485", "rs-232", "master/slave", "crc", "lrc", "ethernet"],
    },
    "INTERBUS": {
        "aliases": ["interbus"],
        "page": "Mục 4.5 (tr.195–202)",
        "facts": [
            "Cấu trúc vật lý: Cấu trúc vòng (Ring) chủ động (thanh ghi dịch nối tiếp qua tất cả thiết bị), sử dụng truyền dẫn RS-485 hoặc cáp quang",
            "Truyền song công toàn phần (Full-duplex): Gửi dữ liệu ra và nhận dữ liệu vào đồng thời trong 1 chu kỳ quét vòng",
            "Tốc độ: 500 kbit/s (chuẩn) hoặc 2 Mbit/s, tối đa 512 thiết bị, tổng chiều dài vòng lên tới 12,8 km",
            "Kiểm soát lỗi: CRC-16, tự động định vị điểm đứt cáp trên vòng",
        ],
        "tags": ["rs-485", "cáp quang", "ring", "cấu trúc vòng", "full-duplex", "crc"],
    },
    "Industrial Ethernet": {
        "aliases": ["ethernet", "10base-t", "10base2", "10base5", "100base-tx", "ieee 802.3"],
        "page": "Mục 4.8 (tr.224–236)",
        "facts": [
            "Chuẩn IEEE 802.3: Truy nhập bus CSMA/CD (Ethernet nửa song công) hoặc chuyển mạch Switch song công toàn phần (Full-duplex loại bỏ xung đột)",
            "10BASE5: Cáp đồng trục dày, tối đa 500 m/đoạn, đầu nối vampire tap (AUI)",
            "10BASE2: Cáp đồng trục mảnh, tối đa 185 m/đoạn, đầu nối BNC chữ T",
            "10BASE-T / 100BASE-TX (Fast Ethernet): Cáp đôi dây xoắn UTP/STP, tối đa 100 m/đoạn, đầu nối RJ-45, cấu trúc sao (Hub/Switch)",
            "Mã hóa bit: Manchester (10 Mbit/s), 4B/5B + MLT-3 (100BASE-TX)",
        ],
        "tags": ["csma/cd", "manchester", "fast ethernet", "switch", "stp", "utp"],
    },
    "OPC": {
        "aliases": ["opc", "opc-server", "opc-group", "opc-item", "hình 5.2", "ole for process control"],
        "page": "Chương 5 — Mục 5.2 (tr.249–253, Hình 5.2)",
        "facts": [
            "Kiến trúc phân cấp 3 đối tượng trong OPC-Server (Hình 5.2, từ cao xuống thấp): OPC-Server -> OPC-Group -> OPC-Item",
            "Nền tảng công nghệ: Dựa trên COM/DCOM của Microsoft Windows (OPC cổ điển: OPC DA, OPC A&E, OPC HDA)",
            "Mục đích: Tạo giao diện phần mềm chuẩn hóa độc lập nhà cung cấp giữa thiết bị/PLC tầng dưới và phần mềm SCADA/HMI/MES tầng trên",
        ],
        "tags": ["opc-server", "opc-group", "opc-item", "com/dcom"],
    },
    "RS-232 / RS-422 / RS-485": {
        "aliases": ["rs-232", "rs-422", "rs-485", "chặn đầu cuối", "termination", "hình 2.45", "hình 2.36"],
        "page": "Mục 2.8 & 3.1 (tr.85–95, Hình 2.36 & 2.45)",
        "facts": [
            "RS-232: Truyền không đối xứng (1 đầu), logic âm (+3V..+15V = logic 0; -3V..-15V = logic 1), điểm-điểm (1 phát – 1 thu), khoảng cách ≤ 15 m; DB-9: chân 2 RxD, chân 3 TxD, chân 5 GND",
            "RS-422: Truyền vi sai cân bằng (2 dây/chiều), 1 trạm phát – tối đa 10 trạm thu, khoảng cách tới 1200 m",
            "RS-485: Truyền vi sai cân bằng (2 dây bán song công hoặc 4 dây), đa điểm tối đa 32 tải đơn vị (UL) trên 1 đoạn mạng, tốc độ tới 10–12 Mbit/s, khoảng cách tới 1200 m",
            "4 phương pháp chặn đầu cuối RS-485/422 (Hình 2.45): (1) Điện trở đơn song song R_T ≈ 120 Ω, (2) Chặn nối tiếp RC (giảm tiêu hao công suất DC), (3) Mạng phân cực 3 điện trở (fail-safe bias), (4) Chặn diode kẹp xung",
        ],
        "tags": ["rs-232", "rs-422", "rs-485", "termination", "chặn đầu cuối"],
    },
    "Thiết bị liên kết mạng (Ch.3)": {
        "aliases": ["repeater", "bridge", "switch", "router", "gateway", "liên kết mạng"],
        "page": "Mục 3.4 (tr.135–145)",
        "facts": [
            "Repeater (Bộ lặp): Hoạt động ở Lớp 1 (Vật lý), khuếch đại/tái tạo tín hiệu để mở rộng chiều dài và số trạm",
            "Bridge / Switch (Cầu nối / Bộ chuyển mạch): Hoạt động ở Lớp 2 (Liên kết dữ liệu), lọc và chuyển tiếp khung theo địa chỉ MAC",
            "Router (Bộ định tuyến): Hoạt động ở Lớp 3 (Mạng), định tuyến gói tin giữa các mạng khác nhau theo địa chỉ mạng/IP",
            "Gateway (Cổng nối): Hoạt động từ Lớp 4 đến Lớp 7 (Ứng dụng), chuyển đổi giao thức giữa hai hệ thống mạng hoàn toàn khác nhau",
        ],
        "tags": ["lớp 1", "lớp 2", "lớp 3", "lớp 7", "osi"],
    },
    "Mã hóa bit (Mục 2.7)": {
        "aliases": ["mã hóa bit", "mã hoá bit", "nrz", "manchester", "fsk", "apm", "afp"],
        "page": "Mục 2.7 (tr.77–84)",
        "facts": [
            "NRZ: Hiệu suất băng thông cao nhưng KHÔNG có khả năng tự đồng bộ nhịp (khi chuỗi dài 0 hoặc 1) và KHÔNG triệt tiêu dòng một chiều",
            "RZ: Có khả năng tự đồng bộ tốt hơn NRZ nhưng tốn băng thông gấp đôi và vẫn có thành phần một chiều",
            "Manchester-II: Chuyển mức giữa mỗi chu kỳ bit -> tự đồng bộ nhịp tốt và triệt tiêu hoàn toàn thành phần dòng một chiều (dùng trong Ethernet 10M, MBP/PROFIBUS-PA/FF H1)",
            "FSK (Điều chế dịch tần): Dùng 2 tần số phân biệt bit 0 và 1 -> chống nhiễu tốt, triệt tiêu dòng một chiều (dùng trong HART)",
            "APM (Alternating Pulse Modulation): Xung sin xoay chiều luân phiên -> triệt tiêu dòng một chiều và tự đồng bộ (dùng trong AS-i)",
        ],
        "tags": ["nrz", "manchester", "fsk", "apm", "triệt tiêu dòng một chiều", "đồng bộ nhịp"],
    },
    "Truy nhập bus (Mục 2.5)": {
        "aliases": ["truy nhập bus", "master/slave", "tdma", "token passing", "csma/cd", "csma/ca"],
        "page": "Mục 2.5 (tr.58–68)",
        "facts": [
            "Master/Slave: Tiền định (deterministic), 1 trạm chủ điều phối tuần tự (Modbus, AS-i, PROFIBUS-DP nhánh tớ)",
            "TDMA: Phân chia khe thời gian cố định, tiền định chặt chẽ cho thời gian thực",
            "Token Passing: Luân chuyển thẻ bài giữa các trạm chủ, tiền định (có giới hạn thời gian quay vòng thẻ bài; dùng trong PROFIBUS, Foundation Fieldbus)",
            "CSMA/CD: Ngẫu nhiên (không tiền định chặt), phát hiện xung đột và lùi ngẫu nhiên BEB (Ethernet cổ điển IEEE 802.3)",
            "CSMA/CA: Tránh xung đột bằng phân xử ưu tiên theo mã định danh không phá hủy bit (CAN, DeviceNet)",
        ],
        "tags": ["master/slave", "tdma", "token passing", "csma/cd", "csma/ca", "tiền định"],
    },
}

# Reverse property keywords -> matching entities (for cross-chapter property queries like U06!)
REVERSE_TAG_PATTERNS: list[tuple[str, str]] = [
    (r"\bmbp\b|iec\s*1158-2|31[,\.]25\s*kbit", "mbp"),
    (r"\brs-?485\b", "rs-485"),
    (r"\bmanchester\b", "manchester"),
    (r"triệt tiêu dòng một chiều|thành phần một chiều", "triệt tiêu dòng một chiều"),
    (r"đồng tải nguồn|cấp nguồn qua (?:đường )?bus", "đồng tải nguồn"),
    (r"an toàn cháy nổ|intrinsic safety|\bex\b", "an toàn cháy nổ"),
    (r"token\s*passing|thẻ bài", "token passing"),
    (r"master\s*/\s*slave|chủ\s*/\s*tớ", "master/slave"),
    (r"csma\s*/\s*cd", "csma/cd"),
    (r"csma\s*/\s*ca", "csma/ca"),
    (r"\bnrz\b", "nrz"),
    (r"\bcrc\b", "crc"),
]


def query_kg_context(question: str, options: Optional[list[str]] = None, max_chars: int = 950) -> str:
    """
    Deterministic 1-hop Knowledge Graph lookup (<1 ms, 0B params).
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

    # 2. Reverse property match in question (solves cross-chapter queries like "chuẩn nào dùng MBP?")
    rev_lines: list[str] = []
    for pat, tag in REVERSE_TAG_PATTERNS:
        if re.search(pat, q_norm, re.I):
            ents_with_tag = [ent for ent, info in KG_ENTITIES.items() if tag in info.get("tags", [])]
            if len(ents_with_tag) >= 2:
                rev_lines.append(f"- Thuộc tính [{tag.upper()}] xuất hiện ở các chuẩn/mục: {', '.join(ents_with_tag)}.")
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
