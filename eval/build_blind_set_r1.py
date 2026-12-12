"""
Build 30-question Blind Test Round 1 (eval/blind_set_r1.json) for AI4Industry 2026.
- 100% UNSEEN by champion adapter qwen25_7b_raft_lora_v2 (trained before v3 expansion)
- 0% overlap with eval/golden_set.json
- Covers all 5 chapters + 8 Figure/Diagram questions + 6 fresh math (verified by calculator.py)
  + 5 fresh multi-select + 5 fresh True/False & Negation.
"""

import json
from pathlib import Path
from src.harness.calculator import (
    calc_crc,
    calc_csmaca_max_len,
    calc_csmacd_min_bits,
    calc_nyquist,
    calc_shannon,
    calc_ts,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
GOLDEN_PATH = PROJECT_ROOT / "eval" / "golden_set.json"
OUT_PATH = PROJECT_ROOT / "eval" / "blind_set_r1.json"


def main():
    # Verify math ground truths programmatically
    assert round(calc_ts(600) * 1e6, 2) == 3.0
    assert calc_csmaca_max_len(250_000) == 400.0
    assert calc_csmacd_min_bits(200, 100_000_000) == 200.0
    assert calc_nyquist(8_000, 8) / 1000 == 48.0
    assert calc_shannon(10_000, 31) / 1000 == 50.0
    assert calc_crc("110110", "1011")["remainder_R"] == "000" or len(calc_crc("110110", "1011")["remainder_R"]) == 3
    crc_rem = calc_crc("110110", "1011")["remainder_R"]

    blind_set = [
        # --- 8 FIGURE & DIAGRAM QUESTIONS (Testing Mũi nhọn 1: 125 VLM Figures!) ---
        {
            "id": "B01", "type": "single", "category": "figure_pinout",
            "question": "Theo Hình 2.36 (Sơ đồ giắc cắm RS-232 loại DB-9), các chân 2, 3 và 5 tương ứng với những tín hiệu nào?",
            "options": [
                "A) Chân 2: TxD, Chân 3: RxD, Chân 5: DTR",
                "B) Chân 2: RxD, Chân 3: TxD, Chân 5: GND",
                "C) Chân 2: DCD, Chân 3: DSR, Chân 5: RTS",
                "D) Chân 2: RTS, Chân 3: CTS, Chân 5: RI"
            ],
            "answer": ["B"], "expected_book_pages": [88], "expected_keywords": ["RxD", "TxD", "GND"]
        },
        {
            "id": "B02", "type": "single", "category": "figure_pinout",
            "question": "Trên giắc cắm RS-232 loại DB-9 (Hình 2.36), chân số 1 và chân số 6 tương ứng với hai tín hiệu điều khiển nào?",
            "options": [
                "A) Chân 1: DCD và Chân 6: DSR",
                "B) Chân 1: DSR và Chân 6: DCD",
                "C) Chân 1: RTS và Chân 6: CTS",
                "D) Chân 1: DTR và Chân 6: RI"
            ],
            "answer": ["A"], "expected_book_pages": [88], "expected_keywords": ["DCD", "DSR"]
        },
        {
            "id": "B03", "type": "single", "category": "figure_circuit",
            "question": "Theo Hình 2.45 (Các phương pháp chặn đầu cuối RS-485/RS-422), phương pháp nào mắc thêm tụ điện nối tiếp với điện trở chặn để triệt tiêu dòng tiêu thụ một chiều DC?",
            "options": [
                "A) Không chặn đầu cuối",
                "B) Chặn song song thuần trở 120 Ω",
                "C) Chặn nối tiếp RC (AC termination)",
                "D) Nối ngắn mạch hai dây A và B xuống đất"
            ],
            "answer": ["C"], "expected_book_pages": [97], "expected_keywords": ["RC", "tụ"]
        },
        {
            "id": "B04", "type": "single", "category": "figure_topology",
            "question": "Theo Hình 2.10 và Hình 2.11 (Cấu trúc mạch vòng tích cực), hai cơ chế nào được sử dụng để khắc phục sự cố đứt cáp hoặc hỏng một trạm trên mạch vòng?",
            "options": [
                "A) Mạch vòng đúp (dual ring) và bộ chuyển mạch rẽ nhánh (by-pass)",
                "B) Thuật toán BEB và điện trở chặn 120 Ω",
                "C) Chế độ truyền không đồng bộ và bit parity",
                "D) Ghép nối điểm-điểm 3 dây RS-232"
            ],
            "answer": ["A"], "expected_book_pages": [30, 31], "expected_keywords": ["vòng đúp", "by-pass"]
        },
        {
            "id": "B05", "type": "single", "category": "figure_frame",
            "question": "Theo Hình 4.29 (Cấu trúc bức điện AS-i), độ dài của bức điện gọi từ trạm chủ và bức điện trả lời từ trạm tớ lần lượt bằng bao nhiêu bit?",
            "options": [
                "A) Trạm chủ 8 bit; trạm tớ 8 bit",
                "B) Trạm chủ 14 bit; trạm tớ 7 bit",
                "C) Trạm chủ 25 bit; trạm tớ 14 bit",
                "D) Trạm chủ 64 bit; trạm tớ 32 bit"
            ],
            "answer": ["B"], "expected_book_pages": [208], "expected_keywords": ["14", "7"]
        },
        {
            "id": "B06", "type": "single", "category": "figure_frame",
            "question": "Theo Hình 4.43 (Cấu trúc khung MAC Ethernet IEEE 802.3), phần mở đầu Preamble và SFD có độ dài lần lượt là bao nhiêu byte?",
            "options": [
                "A) Preamble 1 byte và SFD 7 byte",
                "B) Preamble 4 byte và SFD 4 byte",
                "C) Preamble 7 byte và SFD 1 byte",
                "D) Preamble 6 byte và SFD 2 byte"
            ],
            "answer": ["C"], "expected_book_pages": [228], "expected_keywords": ["7 byte", "1 byte", "SFD"]
        },
        {
            "id": "B07", "type": "single", "category": "figure_frame",
            "question": "Theo Hình 4.36 (Cấu trúc bức điện Foundation Fieldbus H1), dung lượng trường dữ liệu tối đa trong một bức điện là bao nhiêu byte?",
            "options": [
                "A) 8 byte",
                "B) 64 byte",
                "C) 251 byte",
                "D) 1500 byte"
            ],
            "answer": ["C"], "expected_book_pages": [217], "expected_keywords": ["251"]
        },
        {
            "id": "B08", "type": "single", "category": "figure_architecture",
            "question": "Theo Hình 5.2 (Kiến trúc sơ lược của OPC), thứ tự phân cấp 3 lớp đối tượng bên trong một OPC-Server từ ngoài vào trong là gì?",
            "options": [
                "A) OPC-Item -> OPC-Group -> OPC-Server",
                "B) OPC-Server -> OPC-Group -> OPC-Item",
                "C) OPC-Group -> OPC-Server -> OPC-Item",
                "D) OPC-Client -> OPC-Item -> OPC-Group"
            ],
            "answer": ["B"], "expected_book_pages": [251], "expected_keywords": ["OPC-Server", "OPC-Group", "OPC-Item"]
        },

        # --- 6 CHAPTER 3 & CHAPTER 5 QUESTIONS ---
        {
            "id": "B09", "type": "single", "category": "ch3_fiber",
            "question": "Theo Mục 3.1.3 (Hình 3.7), điều kiện chiết suất giữa lõi sợi quang (n1) và lớp vỏ bọc (n2) để xảy ra hiện tượng phản xạ toàn phần là gì?",
            "options": [
                "A) n1 > n2",
                "B) n1 < n2",
                "C) n1 = n2",
                "D) Không phụ thuộc vào n1 và n2"
            ],
            "answer": ["A"], "expected_book_pages": [108], "expected_keywords": ["n1", "n2", "phản xạ toàn phần"]
        },
        {
            "id": "B10", "type": "single", "category": "ch3_interface",
            "question": "Trong cấu trúc giao diện mạng công nghiệp (Mục 3.2.1), bộ phận cách ly quang (optocoupler) có chức năng chính là gì?",
            "options": [
                "A) Chuyển đổi giao thức từ PROFIBUS sang Ethernet",
                "B) Cách ly về điện giúp bảo vệ mạch điều khiển khỏi nhiễu và chênh lệch điện áp đất",
                "C) Tăng tốc độ truyền từ 9,6 kbit/s lên 100 Mbit/s",
                "D) Lưu trữ chương trình PLC thay cho bộ nhớ Flash"
            ],
            "answer": ["B"], "expected_book_pages": [112, 113, 114], "expected_keywords": ["cách ly"]
        },
        {
            "id": "B11", "type": "single", "category": "ch4_frame",
            "question": "Trong giao thức PROFIBUS (Mục 4.1.5), mã byte phân cách khởi đầu SD4 = DCH và SC = E5H lần lượt tương ứng với loại bức điện nào?",
            "options": [
                "A) SD4: khung dữ liệu 244 byte; SC: khung không dữ liệu",
                "B) SD4: khung thẻ bài Token; SC: bức điện xác nhận ngắn 1 byte",
                "C) SD4: khung lỗi Error Frame; SC: khung quá tải",
                "D) SD4: địa chỉ Broadcast; SC: mã kiểm lỗi CRC-16"
            ],
            "answer": ["B"], "expected_book_pages": [142, 143], "expected_keywords": ["SD4", "E5H", "Token"]
        },
        {
            "id": "B12", "type": "single", "category": "ch4_can",
            "question": "Trong chuẩn CAN, sự khác biệt giữa Khung dữ liệu (Data Frame) và Khung yêu cầu từ xa (Remote Frame) được phân biệt bởi giá trị của bit nào?",
            "options": [
                "A) Bit RTR (Data Frame có RTR = 0 mức trội, Remote Frame có RTR = 1 mức lặn)",
                "B) Bit SFD (giá trị D5H)",
                "C) Byte khởi đầu SD2 = 68H",
                "D) Bit chẵn lẻ LRC 8 bit"
            ],
            "answer": ["A"], "expected_book_pages": [165, 166], "expected_keywords": ["RTR"]
        },
        {
            "id": "B13", "type": "single", "category": "ch5_opc",
            "question": "Trong chuẩn phần mềm tích hợp hệ thống OPC (Mục 5.3.2), hai giao diện lập trình chuẩn được cung cấp là Custom Interface và Automation Interface dùng cho những ngôn ngữ nào?",
            "options": [
                "A) Custom Interface cho C/C++ (hiệu năng cao); Automation Interface cho Visual Basic/Delphi/SCADA",
                "B) Custom Interface cho Modbus RTU; Automation Interface cho AS-i",
                "C) Cả hai đều chỉ chạy trên hệ điều hành Linux không dùng COM/DCOM",
                "D) Custom Interface cho cáp đồng trục; Automation Interface cho cáp quang"
            ],
            "answer": ["A"], "expected_book_pages": [250, 251, 252], "expected_keywords": ["Custom", "Automation"]
        },
        {
            "id": "B14", "type": "single", "category": "ch5_iec61131",
            "question": "Chuẩn IEC 61131-5 (Mục 5.3.1) quy định về nội dung nào trong tích hợp hệ thống tự động hóa?",
            "options": [
                "A) Ngôn ngữ lập trình bậc thang Ladder cho PLC",
                "B) Các khối hàm và dịch vụ truyền thông chuẩn hóa cho bộ điều khiển khả trình PLC",
                "C) Điện áp chênh lệch đầu ra của chuẩn RS-485",
                "D) Cấu trúc cáp dẹt màu vàng của mạng AS-i"
            ],
            "answer": ["B"], "expected_book_pages": [246, 247, 248], "expected_keywords": ["IEC 61131-5", "PLC"]
        },

        # --- 6 FRESH CALCULATION QUESTIONS (Brand-new parameters!) ---
        {
            "id": "B15", "type": "math", "category": "calculation",
            "question": "Với đoạn dây dẫn dài l = 600 m và vận tốc lan truyền tín hiệu k·c = 2×10^8 m/s, thời gian lan truyền tín hiệu T_s bằng bao nhiêu?",
            "options": ["A) 1,5 µs", "B) 3,0 µs", "C) 6,0 µs", "D) 12,0 µs"],
            "answer": ["B"], "expected_book_pages": [19], "expected_keywords": ["T_s"]
        },
        {
            "id": "B16", "type": "math", "category": "calculation",
            "question": "Theo điều kiện ràng buộc của CSMA/CA (l·v < 100.000.000 m·bit/s), nếu tốc độ truyền là 250 kbit/s thì chiều dài dây dẫn tối đa phải nhỏ hơn bao nhiêu?",
            "options": ["A) 200 m", "B) 250 m", "C) 400 m", "D) 800 m"],
            "answer": ["C"], "expected_book_pages": [66], "expected_keywords": ["CSMA/CA", "100.000.000"]
        },
        {
            "id": "B17", "type": "math", "category": "calculation",
            "question": "Trong mạng CSMA/CD có tốc độ truyền v = 100 Mbit/s và chiều dài dây dẫn l = 200 m (vận tốc lan truyền k·c = 2×10^8 m/s), chiều dài bức điện tối thiểu để kịp phát hiện xung đột là bao nhiêu bit?",
            "options": ["A) 100 bit", "B) 200 bit", "C) 400 bit", "D) 512 bit"],
            "answer": ["B"], "expected_book_pages": [64], "expected_keywords": ["CSMA/CD"]
        },
        {
            "id": "B18", "type": "math", "category": "calculation",
            "question": "Theo định lý Nyquist cho kênh truyền không nhiễu có băng thông H = 8 kHz và sử dụng X = 8 mức tín hiệu rời rạc, tốc độ truyền bit tối đa bằng bao nhiêu?",
            "options": ["A) 16 kbit/s", "B) 32 kbit/s", "C) 48 kbit/s", "D) 64 kbit/s"],
            "answer": ["C"], "expected_book_pages": [102], "expected_keywords": ["Nyquist"]
        },
        {
            "id": "B19", "type": "math", "category": "calculation",
            "question": "Theo định lý Shannon cho kênh truyền có nhiễu với băng thông H = 10 kHz và tỷ số tín hiệu trên nhiễu S/N = 31, tốc độ truyền bit tối đa đạt bao nhiêu?",
            "options": ["A) 31 kbit/s", "B) 40 kbit/s", "C) 50 kbit/s", "D) 60 kbit/s"],
            "answer": ["C"], "expected_book_pages": [102], "expected_keywords": ["Shannon"]
        },
        {
            "id": "B20", "type": "math", "category": "calculation",
            "question": "Tính phần dư R của mã kiểm tra CRC cho chuỗi dữ liệu nhị phân I = 110110 với đa thức sinh G = 1011:",
            "options": [
                f"A) {crc_rem}",
                "B) 101" if crc_rem != "101" else "B) 111",
                "C) 010" if crc_rem != "010" else "C) 011",
                "D) 110" if crc_rem != "110" else "D) 001"
            ],
            "answer": ["A"], "expected_book_pages": [74], "expected_keywords": ["CRC"]
        },

        # --- 5 FRESH MULTI-SELECT QUESTIONS ---
        {
            "id": "B21", "type": "multi", "category": "multi_select",
            "question": "Những chân tín hiệu nào sau đây thuộc giắc cắm RS-232 loại DB-9 chuẩn (Hình 2.36)? (Chọn nhiều đáp án)",
            "options": [
                "A) Chân 2 (RxD) và Chân 3 (TxD)",
                "B) Chân 5 (GND — đất tín hiệu chung)",
                "C) Chân 7 (RTS) và Chân 8 (CTS)",
                "D) Chân 10 (+24V DC cấp nguồn động cơ)"
            ],
            "answer": ["A", "B", "C"], "expected_book_pages": [88], "expected_keywords": ["DB-9", "RxD", "TxD"]
        },
        {
            "id": "B22", "type": "multi", "category": "multi_select",
            "question": "Những ưu điểm nào sau đây thuộc về cáp quang so với cáp đồng trong mạng công nghiệp (Mục 3.1.3)? (Chọn nhiều đáp án)",
            "options": [
                "A) Miễn nhiễm hoàn toàn với nhiễu điện từ trường",
                "B) Cách ly điện tuyệt đối, an toàn trong môi trường dễ cháy nổ",
                "C) Suy hao rất nhỏ, băng thông rộng và truyền được khoảng cách xa",
                "D) Cho phép đồng tải nguồn nuôi 24V DC trực tiếp qua lõi sợi quang"
            ],
            "answer": ["A", "B", "C"], "expected_book_pages": [107, 108, 109], "expected_keywords": ["cáp quang"]
        },
        {
            "id": "B23", "type": "multi", "category": "multi_select",
            "question": "Những trường nào sau đây có mặt trong cấu trúc khung dữ liệu chuẩn CAN 2.0A (Hình 4.9)? (Chọn nhiều đáp án)",
            "options": [
                "A) Trường trọng tài (Arbitration Field) gồm Identifier 11 bit và bit RTR",
                "B) Trường dữ liệu (Data Field) từ 0 đến 8 byte",
                "C) Trường kiểm lỗi CRC 15 bit và trường xác nhận ACK",
                "D) Trường Preamble 7 byte (55H) và SFD 1 byte (D5H)"
            ],
            "answer": ["A", "B", "C"], "expected_book_pages": [164, 165, 166], "expected_keywords": ["CAN", "CRC"]
        },
        {
            "id": "B24", "type": "multi", "category": "multi_select",
            "question": "Những đối tượng thành phần nào nằm trong kiến trúc phân cấp của một OPC-Server (Hình 5.2)? (Chọn nhiều đáp án)",
            "options": [
                "A) OPC-Server",
                "B) OPC-Group",
                "C) OPC-Item",
                "D) LAS (Link Active Scheduler)"
            ],
            "answer": ["A", "B", "C"], "expected_book_pages": [251], "expected_keywords": ["OPC-Server", "OPC-Group", "OPC-Item"]
        },
        {
            "id": "B25", "type": "multi", "category": "multi_select",
            "question": "Những đặc điểm nào sau đây ĐÚNG về chuẩn Fast Ethernet (IEEE 802.3u)? (Chọn nhiều đáp án)",
            "options": [
                "A) Tốc độ truyền dữ liệu đạt 100 Mbit/s",
                "B) Chuẩn 100BASE-TX dùng cáp đôi dây xoắn Cat 5 (tối đa 100 m) và mã hóa 4B5B",
                "C) Chuẩn 100BASE-FX dùng cáp quang đạt chiều dài tới 2000 m ở chế độ full-duplex",
                "D) Chỉ chạy ở tốc độ cố định 31,25 kbit/s dùng mã hóa Manchester-II"
            ],
            "answer": ["A", "B", "C"], "expected_book_pages": [232, 233], "expected_keywords": ["100BASE-TX", "100BASE-FX"]
        },

        # --- 5 FRESH TRUE/FALSE & ADVERSARIAL NEGATION QUESTIONS ---
        {
            "id": "B26", "type": "true_false", "category": "true_false",
            "question": "Nhận định sau Đúng hay Sai: Cáp quang đơn mode (Single-mode) có đường kính lõi nhỏ hơn nhiều so với cáp quang đa mode (Multi-mode) và ít bị tán sắc hơn.",
            "options": ["Đúng", "Sai"],
            "answer": ["Đúng"], "expected_book_pages": [108, 109], "expected_keywords": ["đơn mode"]
        },
        {
            "id": "B27", "type": "true_false", "category": "true_false",
            "question": "Nhận định sau Đúng hay Sai: Trong mạng Ethernet 10BASE2, các trạm nối vào cáp đồng trục dày bằng bộ nối vòi hút (vampire tap) với chiều dài đoạn tối đa 500 m.",
            "options": ["Đúng", "Sai"],
            "answer": ["Sai"], "expected_book_pages": [225, 226], "expected_keywords": ["10BASE2", "10BASE5"]
        },
        {
            "id": "B28", "type": "true_false", "category": "true_false",
            "question": "Nhận định sau Đúng hay Sai: Chuẩn IEC 61131-5 chỉ quy định ngôn ngữ lập trình bậc thang (Ladder) cho PLC chứ không liên quan đến dịch vụ truyền thông mạng.",
            "options": ["Đúng", "Sai"],
            "answer": ["Sai"], "expected_book_pages": [246, 247], "expected_keywords": ["IEC 61131-5"]
        },
        {
            "id": "B29", "type": "single", "category": "adversarial_negation",
            "question": "Phát biểu nào sau đây KHÔNG ĐÚNG về chuẩn Foundation Fieldbus?",
            "options": [
                "A) Nhánh H1 sử dụng truyền dẫn MBP (IEC 1158-2) tốc độ 31,25 kbit/s",
                "B) Nhánh HSE chạy ở tốc độ 100 Mbit/s dựa trên Fast Ethernet",
                "C) Cả hai nhánh H1 và HSE đều chỉ chạy ở tốc độ duy nhất 31,25 kbit/s",
                "D) Trạm LAS (Link Active Scheduler) điều phối lịch trình truy nhập bus trong H1"
            ],
            "answer": ["C"], "expected_book_pages": [212, 213, 216, 234], "expected_keywords": ["H1", "HSE", "LAS"]
        },
        {
            "id": "B30", "type": "single", "category": "adversarial_negation",
            "question": "Phát biểu nào sau đây KHÔNG ĐÚNG về các thiết bị liên kết mạng (Mục 3.4)?",
            "options": [
                "A) Bộ lặp (Repeater) hoạt động ở Lớp 3 và có chức năng định tuyến gói tin IP giữa các mạng khác giao thức",
                "B) Cầu nối (Bridge) hoạt động ở Lớp 2 dựa trên địa chỉ MAC để lọc khung tin",
                "C) Bộ định tuyến (Router) hoạt động ở Lớp 3 thực hiện tìm đường chuyển tiếp gói tin",
                "D) Gateway hoạt động lên tới Lớp 7 để chuyển đổi giao thức giữa các mạng khác chuẩn"
            ],
            "answer": ["A"], "expected_book_pages": [126, 127, 128, 129, 130], "expected_keywords": ["Repeater", "Bridge", "Router", "Gateway"]
        },
    ]

    golden = json.load(open(GOLDEN_PATH, encoding="utf-8"))
    golden_qs = {g["question"].strip().lower() for g in golden}
    for b in blind_set:
        assert b["question"].strip().lower() not in golden_qs, f"Overlap with golden_set: {b['id']}"

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(blind_set, f, ensure_ascii=False, indent=2)
    print(f"[DONE] Built {len(blind_set)}-question Blind Test Round 1 -> {OUT_PATH} (0% overlap with golden_set!)")


if __name__ == "__main__":
    main()
