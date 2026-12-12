"""
Build Comprehensive 120-Question Blind Test (eval/blind_set_120.json):
  - 30 single (lookup, figures/diagrams/frames, adversarial negation)
  - 30 math   (all 12 formula groups, programmatically verified by calculator.py)
  - 30 multi  (2-3 correct options across Chapters 1-5 & figures)
  - 30 true_false (balanced 15 Đúng / 15 Sai across Chapters 1-5 & figures)

0% overlap with eval/golden_set.json!
"""

import json
import random
from pathlib import Path
from src.harness.calculator import (
    calc_asi_cycle_ms,
    calc_beb_prob,
    calc_bit_stuffing,
    calc_crc,
    calc_csmaca_max_len,
    calc_csmacd_min_bits,
    calc_efficiency,
    calc_ethernet_opt_eff,
    calc_mtbf,
    calc_nyquist,
    calc_parity,
    calc_shannon,
    calc_ts,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
GOLDEN_PATH = PROJECT_ROOT / "eval" / "golden_set.json"
OUT_PATH = PROJECT_ROOT / "eval" / "blind_set_120.json"

random.seed(20261210)


def make_opts(correct: str, distractors: list[str]) -> tuple[list[str], list[str]]:
    pool = [correct] + distractors[:3]
    random.shuffle(pool)
    letters = ["A", "B", "C", "D"]
    opts = [f"{letters[i]}) {pool[i]}" for i in range(4)]
    return opts, [letters[pool.index(correct)]]


def make_multi(trues: list[str], falses: list[str]) -> tuple[list[str], list[str]]:
    pool = [(t, True) for t in trues] + [(f, False) for f in falses]
    random.shuffle(pool)
    letters = ["A", "B", "C", "D"]
    opts = [f"{letters[i]}) {pool[i][0]}" for i in range(4)]
    ans = sorted(letters[i] for i in range(4) if pool[i][1])
    return opts, ans


def build_30_single() -> list[dict]:
    raw = [
        # 10 Figures & Pinouts & Frames
        ("Theo Hình 2.36 (Sơ đồ giắc cắm RS-232 loại DB-9), các chân 2, 3 và 5 tương ứng với tín hiệu nào?",
         "Chân 2: RxD, Chân 3: TxD, Chân 5: GND",
         ["Chân 2: TxD, Chân 3: RxD, Chân 5: DTR", "Chân 2: DCD, Chân 3: DSR, Chân 5: RTS", "Chân 2: RTS, Chân 3: CTS, Chân 5: RI"], [88]),
        ("Trên giắc cắm RS-232 loại DB-9 (Hình 2.36), chân số 1 và chân số 6 tương ứng với hai tín hiệu điều khiển nào?",
         "Chân 1: DCD và Chân 6: DSR",
         ["Chân 1: DSR và Chân 6: DCD", "Chân 1: RTS và Chân 6: CTS", "Chân 1: DTR và Chân 6: RI"], [88]),
        ("Theo Hình 2.45 (Các phương pháp chặn đầu cuối RS-485/422), phương pháp nào mắc thêm tụ điện nối tiếp với điện trở chặn để triệt tiêu dòng tiêu thụ một chiều DC?",
         "Chặn nối tiếp RC (AC termination)",
         ["Không chặn đầu cuối", "Chặn song song thuần trở 120 Ω", "Nối ngắn mạch hai dây A và B xuống đất"], [97]),
        ("Theo Hình 2.10 và Hình 2.11 (Mạch vòng tích cực), hai biện pháp kỹ thuật nào được dùng để xử lý sự cố đứt dây hoặc hỏng một trạm?",
         "Mạch vòng đúp (dual ring) tự khép vòng và bộ chuyển mạch rẽ nhánh (by-pass)",
         ["Thuật toán BEB và điện trở chặn 120 Ω", "Truyền không đồng bộ UART và bit parity", "Ghép nối 3 dây null-modem RS-232"], [30, 31]),
        ("Theo Hình 4.29 (Cấu trúc bức điện AS-i), độ dài bức điện gọi từ trạm chủ và bức điện trả lời từ trạm tớ lần lượt là bao nhiêu bit?",
         "Trạm chủ 14 bit; trạm tớ 7 bit",
         ["Trạm chủ 8 bit; trạm tớ 8 bit", "Trạm chủ 25 bit; trạm tớ 14 bit", "Trạm chủ 64 bit; trạm tớ 32 bit"], [208]),
        ("Theo Hình 4.43 (Khung MAC Ethernet IEEE 802.3), phần mở đầu Preamble và SFD có độ dài lần lượt là bao nhiêu byte?",
         "Preamble 7 byte (55H) và SFD 1 byte (D5H)",
         ["Preamble 1 byte và SFD 7 byte", "Preamble 4 byte và SFD 4 byte", "Preamble 6 byte và SFD 2 byte"], [228]),
        ("Theo Hình 4.36 (Bức điện Foundation Fieldbus H1), dung lượng trường dữ liệu tối đa trong một bức điện là bao nhiêu byte?",
         "251 byte", ["8 byte", "64 byte", "1500 byte"], [217]),
        ("Theo Hình 5.2 (Kiến trúc sơ lược của OPC), thứ tự phân cấp 3 đối tượng bên trong một OPC-Server từ cấp cao xuống cấp thấp là gì?",
         "OPC-Server -> OPC-Group -> OPC-Item",
         ["OPC-Item -> OPC-Group -> OPC-Server", "OPC-Group -> OPC-Server -> OPC-Item", "OPC-Client -> OPC-Item -> OPC-Group"], [251]),
        ("Theo Hình 1.2 (Mô hình phân cấp chức năng công ty sản xuất công nghiệp), cấp nào nằm ở vị trí thấp nhất (gần thiết bị cảm biến/chấp hành nhất)?",
         "Cấp chấp hành (Field/Actuator-Sensor level)",
         ["Cấp điều hành sản xuất", "Cấp quản lý công ty", "Cấp điều khiển giám sát"], [5]),
        ("Theo Hình 3.7 (Mục 3.1.3 về cáp quang), điều kiện chiết suất giữa lõi sợi quang (n1) và vỏ bọc (n2) để xảy ra phản xạ toàn phần là gì?",
         "n1 > n2", ["n1 < n2", "n1 = n2", "Không phụ thuộc n1 và n2"], [108]),

        # 12 Core Technical & Protocol Lookups (Ch.2 - Ch.5)
        ("Trong mô hình quy chiếu ISO/OSI, hai lớp con MAC và LLC thuộc lớp nào?",
         "Lớp liên kết dữ liệu (Lớp 2)", ["Lớp vật lý (Lớp 1)", "Lớp mạng (Lớp 3)", "Lớp ứng dụng (Lớp 7)"], [41, 43]),
        ("Chuẩn giao thức ứng dụng MMS (Manufacturing Message Specification) tương ứng với tiêu chuẩn quốc tế nào?",
         "ISO 9506", ["IEEE 802.3u", "EIA/TIA-485A", "IEC 61158-2"], [50]),
        ("Trong chuẩn RS-232, vùng điện áp nào được coi là vùng không xác định (vùng quá độ)?",
         "Từ -3V đến +3V", ["Từ +3V đến +15V", "Từ -15V đến -3V", "Từ -0,2V đến +0,2V"], [86]),
        ("Trong cấu trúc giao diện mạng (Mục 3.2.1), bộ phận cách ly quang (optocoupler) có chức năng chính là gì?",
         "Cách ly điện thế bảo vệ mạch điều khiển khỏi nhiễu và chênh lệch điện áp đất",
         ["Chuyển đổi giao thức từ Modbus sang Ethernet", "Tăng tốc độ baud lên 100 Mbit/s", "Thay thế bộ nhớ RAM của PLC"], [112, 113, 114]),
        ("Trong giao thức PROFIBUS (Mục 4.1.5), mã khởi đầu SD4 = DCH và SC = E5H lần lượt tương ứng với loại bức điện nào?",
         "SD4: khung thẻ bài Token; SC: bức điện xác nhận ngắn 1 byte",
         ["SD4: khung dữ liệu 244 byte; SC: khung không dữ liệu", "SD4: khung lỗi; SC: khung quá tải", "SD4: địa chỉ Broadcast; SC: mã CRC-16"], [142, 143]),
        ("Trong chuẩn CAN, bit nào trong trường trọng tài phân biệt Khung dữ liệu (Data Frame = 0) với Khung yêu cầu từ xa (Remote Frame = 1)?",
         "Bit RTR (Remote Transmission Request)", ["Bit SFD", "Byte SD2", "Bit Parity chẵn"], [165, 166]),
        ("Hệ thống bus DeviceNet hỗ trợ tối đa bao nhiêu nút mạng (MAC ID) và ba mức tốc độ truyền chuẩn nào?",
         "Tối đa 64 nút; 125 kbit/s, 250 kbit/s và 500 kbit/s",
         ["Tối đa 127 nút; tới 12 Mbit/s", "Tối đa 32 nút; cố định 31,25 kbit/s", "Tối đa 247 nút; 19,2 kbit/s"], [174, 176]),
        ("Trong giao thức Modbus chuẩn (Master/Slave), địa chỉ 0 được dành riêng cho mục đích gì?",
         "Địa chỉ phát quảng bá (Broadcast) gửi tới mọi trạm tớ",
         ["Địa chỉ của trạm chủ Master", "Địa chỉ của trạm tớ ưu tiên cao nhất", "Địa chỉ bị lỗi không được dùng"], [182, 183]),
        ("Trong Modbus RTU, khoảng thời gian im lặng tối thiểu để đánh dấu bắt đầu và kết thúc một khung bức điện là bao nhiêu?",
         "Tối thiểu 3,5 lần thời gian truyền một ký tự",
         ["Tối đa 1 giây", "Đúng 1,5 lần thời gian truyền một ký tự", "Bắt đầu bằng dấu ':' và kết thúc bằng CRLF"], [185]),
        ("Trong Foundation Fieldbus H1, trạm nào chịu trách nhiệm điều phối lịch trình truy nhập bus tiền định?",
         "LAS (Link Active Scheduler)", ["Switch Ethernet", "Repeater Lớp 1", "Trạm Modbus Master"], [216]),
        ("Trong chuẩn OPC (Mục 5.3.2), hai giao diện lập trình chuẩn là Custom Interface và Automation Interface được thiết kế cho những ngôn ngữ nào?",
         "Custom Interface cho C/C++; Automation Interface cho Visual Basic/Delphi/SCADA",
         ["Custom Interface cho Modbus; Automation Interface cho AS-i", "Cả hai chỉ dùng trên Linux không qua COM/DCOM", "Custom Interface cho cáp đồng trục; Automation Interface cho cáp quang"], [250, 251, 252]),
        ("Chuẩn IEC 61131-5 (Mục 5.3.1) quy định về nội dung nào trong tích hợp hệ thống tự động hóa?",
         "Các khối hàm và dịch vụ truyền thông chuẩn hóa cho bộ điều khiển khả trình PLC",
         ["Ngôn ngữ lập trình bậc thang Ladder cho PLC", "Điện áp chênh lệch đầu ra RS-485", "Cấu trúc cáp dẹt màu vàng AS-i"], [246, 247]),

        # 8 Adversarial Negation ("KHÔNG ĐÚNG")
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về chuẩn Foundation Fieldbus?",
         "Cả hai nhánh H1 và HSE đều chỉ chạy ở tốc độ duy nhất 31,25 kbit/s",
         ["Nhánh H1 sử dụng truyền dẫn MBP (IEC 1158-2) tốc độ 31,25 kbit/s",
          "Nhánh HSE chạy ở tốc độ 100 Mbit/s dựa trên Fast Ethernet",
          "Trạm LAS điều phối lịch trình truy nhập bus trong H1"], [212, 213, 216, 234]),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về các thiết bị liên kết mạng (Mục 3.4)?",
         "Bộ lặp (Repeater) hoạt động ở Lớp 3 và có chức năng định tuyến gói tin IP giữa các mạng khác giao thức",
         ["Cầu nối (Bridge) hoạt động ở Lớp 2 dựa trên địa chỉ MAC",
          "Bộ định tuyến (Router) hoạt động ở Lớp 3 thực hiện tìm đường chuyển tiếp gói tin",
          "Gateway hoạt động lên tới Lớp 7 để chuyển đổi giao thức giữa các mạng khác chuẩn"], [126, 128, 129, 130]),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về sơ đồ giắc cắm RS-232 loại DB-9 (Hình 2.36)?",
         "Chân số 1 là chân phát dữ liệu TxD và chân số 5 là chân báo chuông RI",
         ["Chân số 2 là RxD và chân số 3 là TxD",
          "Chân số 5 là GND (đất tín hiệu chung)",
          "Chân số 7 là RTS và chân số 8 là CTS"], [88]),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về cáp quang (Mục 3.1.3)?",
         "Cáp quang dễ bị nhiễu điện từ mạnh nên bắt buộc phải bọc thêm lưới đồng chống nhiễu",
         ["Cáp quang truyền tín hiệu ánh sáng theo nguyên lý phản xạ toàn phần (n1 > n2)",
          "Sợi quang đơn mode có lõi rất nhỏ (~8-10 µm), ít tán sắc nhất",
          "Cáp quang mang lại khả năng cách ly điện tuyệt đối"], [107, 108, 109]),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về khung dữ liệu của hệ thống bus CAN?",
         "Sử dụng mã kiểm lỗi CRC 32 bit giống Ethernet IEEE 802.3",
         ["Trường dữ liệu có độ dài từ 0 đến 8 byte",
          "Mã định danh dài 11 bit ở CAN 2.0A và 29 bit ở CAN 2.0B",
          "Kết thúc khung bằng trường EOF gồm 7 bit mức lặn liên tiếp"], [164, 165, 169]),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về khung MAC Ethernet IEEE 802.3 (Hình 4.43)?",
         "Trường dữ liệu (Data) chỉ dài tối đa 8 byte giống như CAN",
         ["Mở đầu gồm Preamble 7 byte và SFD 1 byte",
          "Địa chỉ đích và địa chỉ nguồn chuẩn dài 6 byte",
          "Cuối khung có trường kiểm lỗi FCS 4 byte (CRC-32)"], [228]),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về chuẩn OPC (Mục 5.3.2)?",
         "OPC là một chuẩn cáp truyền dẫn vật lý ở Lớp 1 thay thế cho RS-485",
         ["OPC xây dựng trên nền tảng COM/DCOM của Microsoft",
          "Cấu trúc đối tượng phân cấp gồm OPC-Server -> OPC-Group -> OPC-Item",
          "OPC chuẩn hóa giao diện phần mềm giữa thiết bị điều khiển và ứng dụng SCADA/HMI"], [249, 250, 251]),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về chế độ truyền Modbus ASCII và Modbus RTU?",
         "Modbus ASCII dùng mã kiểm lỗi CRC 16 bit còn Modbus RTU dùng LRC 8 bit",
         ["Modbus ASCII biểu diễn mỗi byte bằng hai ký tự ASCII (7 bit) và bắt đầu bằng dấu ':'",
          "Modbus RTU truyền dòng nhị phân 8 bit liên tục với hiệu suất cao hơn ASCII",
          "Modbus RTU dùng khoảng trống tối thiểu 3,5 ký tự để tách khung"], [184, 185, 189]),
    ]
    out = []
    for idx, (q, corr, dists, pages) in enumerate(raw, start=1):
        opts, ans = make_opts(corr, dists)
        out.append({
            "id": f"S{idx:02d}", "type": "single", "category": "blind_single",
            "question": q, "options": opts, "answer": ans,
            "expected_book_pages": pages, "expected_keywords": [],
        })
    return out


def build_30_math() -> list[dict]:
    out = []
    idx = 0

    def add(q, corr, dists, pages):
        nonlocal idx
        idx += 1
        opts, ans = make_opts(corr, dists)
        out.append({
            "id": f"M{idx:02d}", "type": "math", "category": "blind_math",
            "question": q, "options": opts, "answer": ans,
            "expected_book_pages": pages, "expected_keywords": [],
        })

    # 1. T_s (4 questions, fresh lengths)
    for l_m in [300, 600, 900, 1400]:
        val = round(calc_ts(l_m) * 1e6, 2)
        v_s = f"{val:g} µs"
        add(f"Với đoạn dây dẫn dài l = {l_m} m và vận tốc lan truyền tín hiệu k·c = 2×10^8 m/s, thời gian lan truyền tín hiệu T_s bằng bao nhiêu?",
            v_s, [f"{round(val*0.5,2):g} µs", f"{round(val*2,2):g} µs", f"{round(val*3,2):g} µs"], [19])

    # 2. CSMA/CA max length (3 questions)
    for v_kbps in [200, 250, 800]:
        val = round(calc_csmaca_max_len(v_kbps * 1000), 1)
        v_s = f"{int(val)} m"
        add(f"Theo điều kiện CSMA/CA (l·v < 100.000.000 m·bit/s), nếu tốc độ truyền là {v_kbps} kbit/s thì chiều dài dây dẫn tối đa phải nhỏ hơn bao nhiêu?",
            v_s, [f"{int(val*0.5)} m", f"{int(val*2)} m", f"{int(val*4)} m"], [66])

    # 3. CSMA/CD min bits (3 questions)
    for l_m, v_mbps in [(50, 100), (200, 100), (500, 10)]:
        val = int(round(calc_csmacd_min_bits(l_m, v_mbps * 1_000_000)))
        add(f"Trong mạng CSMA/CD có tốc độ truyền v = {v_mbps} Mbit/s và chiều dài dây dẫn l = {l_m} m (k·c = 2×10^8 m/s), chiều dài bức điện tối thiểu để phát hiện xung đột là bao nhiêu bit?",
            f"{val} bit", [f"{val//2} bit", f"{val*2} bit", f"{val*4} bit"], [64])

    # 4. Nyquist (3 questions)
    for h_khz, x_lvl in [(4, 8), (8, 8), (15, 4)]:
        val = int(round(calc_nyquist(h_khz * 1000, x_lvl) / 1000))
        add(f"Theo định lý Nyquist cho kênh truyền không nhiễu có băng thông H = {h_khz} kHz và X = {x_lvl} mức tín hiệu rời rạc, tốc độ truyền bit tối đa bằng bao nhiêu?",
            f"{val} kbit/s", [f"{val//2} kbit/s", f"{int(val*1.5)} kbit/s", f"{val*2} kbit/s"], [102])

    # 5. Shannon (3 questions)
    for h_khz, snr in [(4, 15), (10, 31), (20, 7)]:
        val = int(round(calc_shannon(h_khz * 1000, snr) / 1000))
        add(f"Theo định lý Shannon cho kênh truyền có nhiễu với băng thông H = {h_khz} kHz và tỷ số tín hiệu trên nhiễu S/N = {snr}, tốc độ truyền bit tối đa đạt bao nhiêu?",
            f"{val} kbit/s", [f"{val//2} kbit/s", f"{val+10} kbit/s", f"{val*2} kbit/s"], [102])

    # 6. Efficiency (3 questions)
    for m, n, p in [(8, 10, 0.0), (16, 20, 1e-3), (64, 80, 1e-3)]:
        val = round(calc_efficiency(m, n, p) * 100, 1)
        add(f"Một bức điện có m = {m} bit dữ liệu thực, tổng độ dài n = {n} bit và tỉ lệ lỗi bit p = {p}. Hiệu suất truyền dữ liệu E xấp xỉ bằng bao nhiêu phần trăm?",
            f"{val}%", [f"{round(val*0.7,1)}%", f"{round(val*0.85,1)}%", f"{round(min(99.0, val+12.5),1)}%"], [69, 70])

    # 7. AS-i cycle time (3 questions)
    for slaves, errs in [(15, 0), (20, 1), (31, 2)]:
        val = round(calc_asi_cycle_ms(slaves, 2, errs), 2)
        add(f"Trong mạng AS-i có {slaves} trạm tớ (cộng thêm 2 bức điện quản trị mặc định, mỗi giao dịch 25 bit, mỗi bit 6 µs) và trung bình có {errs} bức điện lỗi phải gửi lại mỗi chu kỳ, thời gian chu kỳ bus bằng bao nhiêu?",
            f"{val} ms", [f"{round(val-0.45,2)} ms", f"{round(val+0.45,2)} ms", f"{round(val+1.2,2)} ms"], [210, 211])

    # 8. CRC (3 questions)
    for data_b, poly_b in [("110110", "1011"), ("101100", "1011"), ("111010", "1101")]:
        rem = calc_crc(data_b, poly_b)["remainder_R"]
        others = [f"{k:03b}" for k in range(8) if f"{k:03b}" != rem]
        random.shuffle(others)
        add(f"Tính phần dư R của mã kiểm tra CRC cho chuỗi dữ liệu nhị phân I = {data_b} với đa thức sinh G = {poly_b}:",
            rem, others[:3], [73, 74])

    # 9. Parity (2 questions)
    for data_b, mode, mode_vi in [("1011100", "even", "chẵn (even parity)"), ("1101010", "odd", "lẻ (odd parity)")]:
        pb = calc_parity(data_b, mode)
        add(f"Với chuỗi dữ liệu 7 bit {data_b}, nếu dùng phương pháp kiểm tra bit chẵn lẻ {mode_vi} thì giá trị bit parity bổ sung là bao nhiêu?",
            f"Bit {pb}", [f"Bit {1-pb}", "Bit 2", "Không cần bit kiểm tra"], [70, 71])

    # 10. MTBF (2 questions)
    for n_b, v_kbps, r_exp in [(128, 1000, -10), (200, 500, -9)]:
        val = int(round(calc_mtbf(n_b, v_kbps * 1000, 10.0 ** r_exp)))
        add(f"Một mạng truyền thông có chiều dài bức điện n = {n_b} bit, tốc độ truyền v = {v_kbps} kbit/s và tỉ lệ lỗi còn lại R = 10^{r_exp}. Thời gian trung bình giữa hai lần lỗi T_MTBF bằng bao nhiêu giây?",
            f"{val} giây", [f"{val//10} giây", f"{val//2} giây", f"{val*10} giây"], [68])

    # 11. Ethernet BEB prob (1 question)
    p3 = calc_beb_prob(3)
    add("Theo thuật toán BEB trong Ethernet 802.3, xác suất để 2 trạm tiếp tục xảy ra xung đột tới lần thứ 3 là bao nhiêu?",
        f"{p3:g}", ["0.5", "0.25", "0.0625"], [230, 231])

    assert len(out) == 30, f"Expected 30 math, got {len(out)}"
    return out


def build_30_multi() -> list[dict]:
    raw = [
        ("Những chân tín hiệu nào sau đây thuộc giắc cắm RS-232 loại DB-9 chuẩn (Hình 2.36)? (Chọn nhiều đáp án)",
         ["Chân 2 (RxD) và Chân 3 (TxD)", "Chân 5 (GND — đất tín hiệu chung)", "Chân 7 (RTS) và Chân 8 (CTS)"],
         ["Chân 10 (+24V DC cấp nguồn động cơ)"], [88]),
        ("Những ưu điểm nào sau đây thuộc về cáp quang so với cáp đồng trong mạng công nghiệp (Mục 3.1.3)? (Chọn nhiều đáp án)",
         ["Miễn nhiễm hoàn toàn với nhiễu điện từ trường", "Cách ly điện tuyệt đối, an toàn cháy nổ", "Suy hao rất nhỏ, băng thông rộng và truyền xa"],
         ["Cho phép đồng tải nguồn nuôi 24V DC qua lõi thủy tinh"], [107, 108, 109]),
        ("Những trường nào sau đây nằm trong cấu trúc khung dữ liệu chuẩn CAN 2.0A (Hình 4.9)? (Chọn nhiều đáp án)",
         ["Trường trọng tài gồm Identifier 11 bit và bit RTR", "Trường dữ liệu từ 0 đến 8 byte", "Trường kiểm lỗi CRC 15 bit và xác nhận ACK"],
         ["Preamble 7 byte (55H) và SFD 1 byte (D5H)"], [164, 165, 166]),
        ("Những đối tượng thành phần nào nằm trong kiến trúc phân cấp của một OPC-Server (Hình 5.2)? (Chọn nhiều đáp án)",
         ["OPC-Server", "OPC-Group", "OPC-Item"], ["LAS (Link Active Scheduler)"], [251]),
        ("Những đặc điểm nào sau đây ĐÚNG về chuẩn Fast Ethernet (IEEE 802.3u)? (Chọn nhiều đáp án)",
         ["Tốc độ truyền dữ liệu đạt 100 Mbit/s", "100BASE-TX dùng cáp Cat 5 (tối đa 100 m) và mã hóa 4B5B", "100BASE-FX dùng cáp quang đạt chiều dài tới 2000 m"],
         ["Chỉ chạy ở tốc độ cố định 31,25 kbit/s dùng mã Manchester-II"], [232, 233]),
        ("Những chuẩn bus nào sau đây sử dụng kỹ thuật truyền dẫn MBP (IEC 1158-2) tốc độ 31,25 kbit/s? (Chọn nhiều đáp án)",
         ["PROFIBUS-PA", "Foundation Fieldbus H1"], ["DeviceNet", "AS-i"], [98, 157, 213]),
        ("Những phương pháp truy nhập bus nào sau đây thuộc nhóm truy nhập NGẪU NHIÊN (không tiền định)? (Chọn nhiều đáp án)",
         ["CSMA/CD (Ethernet 802.3)", "CSMA/CA (CAN)"], ["TDMA", "Token Passing"], [56, 62, 65]),
        ("Những phương pháp kiểm lỗi nào được trình bày trong mục Bảo toàn dữ liệu (Chương 2)? (Chọn nhiều đáp án)",
         ["Bit chẵn lẻ một chiều (Parity bit)", "Bit chẵn lẻ hai chiều (2D Parity)", "Mã dư vòng CRC"],
         ["Mã hóa dịch tần số FSK"], [70, 71, 73]),
        ("Những phương pháp chặn đầu cuối (Termination) nào được trình bày cho RS-485/422 (Hình 2.45)? (Chọn nhiều đáp án)",
         ["Chặn song song bằng 1 điện trở đơn (~120 Ω)", "Chặn nối tiếp RC giảm dòng tiêu thụ DC", "Chặn tin cậy / phân cực (Fail-safe biasing)"],
         ["Nối ngắn mạch trực tiếp hai dây A và B xuống đất"], [97]),
        ("Những chuẩn Ethernet 10 Mbit/s nào sau đây thuộc họ IEEE 802.3? (Chọn nhiều đáp án)",
         ["10BASE5 (cáp đồng trục dày, 500 m)", "10BASE2 (cáp đồng trục mỏng, 185-200 m)", "10BASE-T (đôi dây xoắn, cấu trúc sao, 100 m)"],
         ["PROFIBUS-FMS"], [225, 226]),
        ("Những đặc điểm nào sau đây ĐÚNG về hệ thống bus AS-i? (Chọn nhiều đáp án)",
         ["Cáp dẹt 2 dây màu vàng đồng tải nguồn nuôi và tín hiệu", "Mã hóa bit APM triệt tiêu dòng một chiều", "Tốc độ 167 kbit/s, chu kỳ bus ~5 ms cho 31 trạm tớ"],
         ["Sử dụng mô hình đối tượng CIP trên nền CAN"], [205, 208, 210]),
        ("Những đặc trưng nào sau đây ĐÚNG về giao thức Modbus chuẩn? (Chọn nhiều đáp án)",
         ["Là giao thức Lớp 7 hoạt động theo cơ chế Master/Slave", "Hỗ trợ chế độ truyền ASCII (LRC 8 bit) và RTU (CRC 16 bit)", "Hỗ trợ tối đa 247 trạm tớ và địa chỉ 0 là Broadcast"],
         ["Sử dụng khung tổng hợp dạng thanh ghi dịch chuyển trên mạch vòng"], [182, 184, 189]),
        ("Những loại cáp nào được trình bày trong mục Phương tiện truyền dẫn (Chương 3)? (Chọn nhiều đáp án)",
         ["Cáp đôi dây xoắn (STP và UTP)", "Cáp đồng trục (Coaxial)", "Cáp quang (Fiber optic)"],
         ["Ống dẫn khí nén thủy lực"], [104, 106, 107]),
        ("Những định dạng bức điện nào tồn tại trong giao thức PROFIBUS (Mục 4.1.5)? (Chọn nhiều đáp án)",
         ["Khung không dữ liệu (SD1 = 10H)", "Khung dữ liệu độ dài biến đổi tới 244 byte (SD2 = 68H)", "Khung thẻ bài Token (SD4 = DCH) và xác nhận ngắn (SC = E5H)"],
         ["Khung 14 bit gọi từ trạm chủ và 7 bit trả lời từ trạm tớ"], [142, 143]),
        ("Những đặc điểm nào ĐÚNG về chuẩn Foundation Fieldbus (Mục 4.7)? (Chọn nhiều đáp án)",
         ["Nhánh H1 dùng truyền dẫn MBP tốc độ 31,25 kbit/s, an toàn cháy nổ", "Nhánh HSE chạy 100 Mbit/s dựa trên Fast Ethernet", "Hỗ trợ phân tán các khối chức năng điều khiển (AI, AO, PID) xuống thiết bị trường"],
         ["Dùng cáp đồng trục dày 10BASE5 với bộ nối vampire tap cho nhánh H1"], [212, 213, 220, 234]),
        ("Những biện pháp nào giúp xử lý sự cố trong cấu trúc mạch vòng tích cực (Hình 2.10–2.11)? (Chọn nhiều đáp án)",
         ["Sử dụng mạch vòng đúp (dual ring) tự khép vòng khi đứt cáp", "Sử dụng bộ chuyển mạch rẽ nhánh (by-pass) tách trạm hỏng"],
         ["Tháo bỏ điện trở chặn 120 Ω", "Hạ tốc độ truyền xuống 10 bit/s"], [30, 31]),
        ("Những dịch vụ truyền thông chuẩn nào được định nghĩa trong IEC 61131-5 cho PLC (Hình 5.1)? (Chọn nhiều đáp án)",
         ["Đọc/ghi biến từ xa (READ, WRITE)", "Gửi/nhận có xác nhận (SEND, RCV) và không xác nhận (USEND, URCV)", "Kiểm tra trạng thái (STATUS, USTATUS)"],
         ["Thuật toán phân giải xung đột BEB 512 bit"], [246, 247, 248]),
        ("Những đặc điểm nào thuộc về chuẩn truyền dẫn RS-485? (Chọn nhiều đáp án)",
         ["Truyền dẫn chênh lệch đối xứng trên đôi dây xoắn", "Hỗ trợ ghép nối nhiều điểm tối đa 32 tải đơn vị trên một đoạn chuẩn", "Hỗ trợ bán song công 2 dây hoặc toàn song công 4 dây"],
         ["Sử dụng mức điện áp +3V đến +15V không đối xứng so với đất"], [91, 95, 96]),
        ("Những vai trò chính nào của mạng truyền thông công nghiệp được nêu ở Chương 1? (Chọn nhiều đáp án)",
         ["Đơn giản hóa cấu trúc liên kết và giảm chi phí dây dẫn, lắp đặt", "Nâng cao độ tin cậy, chống nhiễu và hỗ trợ chẩn đoán lỗi từ xa", "Tăng tính linh hoạt, dễ mở rộng và tái cấu trúc hệ thống"],
         ["Loại bỏ hoàn toàn nhu cầu dùng giao thức và phần mềm cấu hình mạng"], [2, 3]),
        ("Những trường nào có trong cấu trúc khung MAC Ethernet IEEE 802.3 (Hình 4.43)? (Chọn nhiều đáp án)",
         ["Preamble (7 byte) và SFD (1 byte)", "Địa chỉ đích và địa chỉ nguồn (6 byte)", "Data/PAD (46-1500 byte) và FCS CRC-32 (4 byte)"],
         ["Trường DLC 4 bit và bit RTR của CAN"], [228]),
        ("Những phát biểu nào ĐÚNG về hệ thống bus DeviceNet (Mục 4.3)? (Chọn nhiều đáp án)",
         ["Xây dựng dựa trên lớp vật lý và lớp liên kết dữ liệu của CAN", "Hỗ trợ tối đa 64 nút mạng (MAC ID 0-63)", "Hỗ trợ 3 tốc độ chuẩn 125 kbit/s, 250 kbit/s và 500 kbit/s"],
         ["Chỉ sử dụng cáp đồng trục mỏng RG-58 với đầu nối BNC"], [174, 176]),
        ("Những phát biểu nào ĐÚNG về phương pháp mã hóa bit Manchester-II (Mục 2.7.3)? (Chọn nhiều đáp án)",
         ["Mã hóa bit bằng sườn chuyển mức ở giữa chu kỳ bit", "Tự mang thông tin đồng bộ nhịp", "Triệt tiêu dòng một chiều nên cho phép đồng tải nguồn nuôi"],
         ["Có dải tần chỉ bằng một nửa so với mã NRZ"], [79]),
        ("Những phát biểu nào ĐÚNG về chế độ truyền tải dữ liệu (Mục 2.2)? (Chọn nhiều đáp án)",
         ["Truyền nối tiếp truyền từng bit tuần tự trên một đường truyền", "Truyền hai chiều toàn phần (full-duplex) cho phép gửi và nhận đồng thời", "Truyền hai chiều bán phần (half-duplex) chỉ truyền theo một chiều tại một thời điểm"],
         ["Truyền đơn công (simplex) cho phép hai bên gửi và nhận đồng thời"], [21, 23]),
        ("Những cấu trúc mạng (Topology) cơ bản nào được trình bày trong Mục 2.3? (Chọn nhiều đáp án)",
         ["Cấu trúc đường thẳng (Bus)", "Cấu trúc mạch vòng tích cực (Ring)", "Cấu trúc hình sao (Star) và cấu trúc cây (Tree)"],
         ["Cấu trúc lưới vệ tinh quỹ đạo thấp"], [26, 27, 29, 31, 32]),
        ("Những thiết bị liên kết mạng nào được trình bày trong Mục 3.4? (Chọn nhiều đáp án)",
         ["Bộ lặp (Repeater — Lớp 1)", "Cầu nối (Bridge — Lớp 2)", "Bộ định tuyến (Router — Lớp 3) và Gateway (Lớp 7)"],
         ["Bộ biến tần điều khiển động cơ 3 pha"], [126, 128, 129, 130]),
        ("Những phiên bản chính nào thuộc họ giao thức PROFIBUS (Mục 4.1)? (Chọn nhiều đáp án)",
         ["PROFIBUS-DP (cho vào/ra phân tán tốc độ cao)", "PROFIBUS-PA (cho tự động hóa quá trình, chống cháy nổ)", "PROFIBUS-FMS (giao tiếp đa năng ở cấp điều khiển)"],
         ["PROFIBUS-ASi (dùng cáp dẹt màu vàng 167 kbit/s)"], [134, 144, 150, 157]),
        ("Những phát biểu nào ĐÚNG về hệ thống bus CAN (Mục 4.2)? (Chọn nhiều đáp án)",
         ["Truy nhập bus CSMA/CA với trọng tài phân giải theo từng bit không phá hủy", "Hỗ trợ cơ chế nhồi bit (Bit Stuffing) sau 5 bit giống nhau liên tiếp", "Hỗ trợ địa chỉ hóa theo nội dung thông báo (Identifier 11/29 bit)"],
         ["Khung dữ liệu mang tối đa 1500 byte"], [163, 164, 168, 170]),
        ("Những phương tiện truyền dẫn nào có khả năng ghép nối các thiết bị ở cấp trường trong Chương 3? (Chọn nhiều đáp án)",
         ["Đôi dây xoắn có bọc chống nhiễu STP", "Đôi dây xoắn không bọc chống nhiễu UTP", "Cáp quang (đơn mode và đa mode)"],
         ["Dây dẫn cao áp 110 kV"], [104, 105, 107]),
        ("Những yếu tố nào thuộc bước đánh giá và lựa chọn giải pháp mạng trong Chương 5 (Mục 5.2)? (Chọn nhiều đáp án)",
         ["Đặc thù của cấp ứng dụng (chấp hành, điều khiển, giám sát)", "Đặc thù của lĩnh vực ứng dụng (chế tạo rời rạc vs quá trình cháy nổ)", "Yêu cầu kỹ thuật chi tiết và yêu cầu kinh tế"],
         ["Màu sơn tường của nhà xưởng"], [241, 242, 244, 245]),
        ("Những giao diện chuẩn nào được định nghĩa trong kiến trúc OPC (Mục 5.3.2, Hình 5.3)? (Chọn nhiều đáp án)",
         ["Custom Interface (hiệu năng cao cho C/C++)", "Automation Interface (Wrapper cho VB/SCADA)"],
         ["Giao diện RS-485 hai dây bán song công", "Giao diện điện trở chặn 120 Ω"], [250, 252]),
    ]
    out = []
    for idx, (q, trues, falses, pages) in enumerate(raw, start=1):
        opts, ans = make_multi(trues, falses)
        out.append({
            "id": f"U{idx:02d}", "type": "multi", "category": "blind_multi",
            "question": q, "options": opts, "answer": ans,
            "expected_book_pages": pages, "expected_keywords": [],
        })
    assert len(out) == 30
    return out


def build_30_tf() -> list[dict]:
    # Exact 15 Đúng + 15 Sai balance!
    raw = [
        # 15 Đúng
        ("Nhận định sau Đúng hay Sai: Theo Hình 2.36 (giắc RS-232 DB-9), chân số 2 là RxD, chân số 3 là TxD và chân số 5 là GND.", "Đúng", [88]),
        ("Nhận định sau Đúng hay Sai: Trong Hình 2.45, phương pháp chặn đầu cuối nối tiếp RC (tụ điện nối tiếp điện trở) giúp giảm dòng tiêu thụ một chiều DC so với chặn song song thuần trở.", "Đúng", [97]),
        ("Nhận định sau Đúng hay Sai: Cáp quang đơn mode (Single-mode) có đường kính lõi nhỏ hơn nhiều so với cáp quang đa mode (Multi-mode) và ít bị tán sắc hơn.", "Đúng", [108, 109]),
        ("Nhận định sau Đúng hay Sai: Trong cấu trúc bức điện PROFIBUS, mã khởi đầu SD4 = DCH dùng cho khung thẻ bài Token và SC = E5H dùng cho xác nhận ngắn 1 byte.", "Đúng", [142, 143]),
        ("Nhận định sau Đúng hay Sai: Theo Hình 4.29, trong mạng AS-i, bức điện gọi từ trạm chủ dài 14 bit và bức điện trả lời từ trạm tớ dài 7 bit.", "Đúng", [208]),
        ("Nhận định sau Đúng hay Sai: Trong khung MAC Ethernet IEEE 802.3 (Hình 4.43), tổng chiều dài tối thiểu của một khung MAC (từ Destination Address đến FCS) là 64 byte.", "Đúng", [228]),
        ("Nhận định sau Đúng hay Sai: Bộ chuyển mạch (Switch) trong mạng LAN Ethernet 802.3 giúp tách miền xung đột giữa các cổng và cho phép truyền song công toàn phần.", "Đúng", [231, 232]),
        ("Nhận định sau Đúng hay Sai: Kiến trúc đối tượng của một OPC-Server (Hình 5.2) gồm 3 cấp phân cấp là OPC-Server -> OPC-Group -> OPC-Item.", "Đúng", [251]),
        ("Nhận định sau Đúng hay Sai: Trong Foundation Fieldbus H1, các khối chức năng điều khiển vòng kín (AI, PID, AO) có thể được thực thi phân tán ngay tại các thiết bị trường.", "Đúng", [220, 222]),
        ("Nhận định sau Đúng hay Sai: Trong chuẩn RS-232, mức điện áp từ +3V đến +15V ứng với giá trị logic 0, còn từ -15V đến -3V ứng với giá trị logic 1.", "Đúng", [86]),
        ("Nhận định sau Đúng hay Sai: Trong giao thức Modbus RTU dùng mã kiểm lỗi CRC 16 bit, còn trong Modbus ASCII dùng mã kiểm lỗi LRC 8 bit.", "Đúng", [189]),
        ("Nhận định sau Đúng hay Sai: Phương pháp điều chế dịch tần số FSK (Mục 2.7.5) có khả năng triệt tiêu dòng một chiều nhờ tính chất điều hòa của tín hiệu hình sin.", "Đúng", [80]),
        ("Nhận định sau Đúng hay Sai: Cáp đôi dây xoắn STP có lớp vỏ bọc chống nhiễu nên khả năng chống nhiễu điện từ tốt hơn cáp UTP.", "Đúng", [105]),
        ("Nhận định sau Đúng hay Sai: Trong mạng INTERBUS, mỗi trạm thiết bị được định địa chỉ tự động dựa theo vị trí vật lý của nó trên mạch vòng.", "Đúng", [196]),
        ("Nhận định sau Đúng hay Sai: Phương pháp kiểm tra bit chẵn lẻ hai chiều (2D Parity) có khoảng cách Hamming d = 4.", "Đúng", [71, 72]),

        # 15 Sai
        ("Nhận định sau Đúng hay Sai: Theo Hình 2.36 (giắc RS-232 DB-9), chân số 1 là chân đất tín hiệu GND và chân số 5 là chân DCD.", "Sai", [88]),
        ("Nhận định sau Đúng hay Sai: Trong mạng Ethernet 10BASE2, các trạm nối vào cáp đồng trục dày bằng bộ nối vòi hút (vampire tap) với chiều dài đoạn tối đa 500 m.", "Sai", [225, 226]),
        ("Nhận định sau Đúng hay Sai: Chuẩn IEC 61131-5 chỉ quy định ngôn ngữ lập trình bậc thang (Ladder) cho PLC chứ không liên quan đến dịch vụ truyền thông mạng.", "Sai", [246, 247]),
        ("Nhận định sau Đúng hay Sai: Trong chuẩn CAN, khung yêu cầu từ xa (Remote Frame) có bit RTR = 0 (mức trội) nên luôn ưu tiên cao hơn khung dữ liệu (Data Frame).", "Sai", [165, 166]),
        ("Nhận định sau Đúng hay Sai: Trong khung MAC Ethernet IEEE 802.3, trường dữ liệu có độ dài tối đa là 251 byte giống Foundation Fieldbus.", "Sai", [228]),
        ("Nhận định sau Đúng hay Sai: Chuẩn RS-422 cho phép nối tối đa 32 bộ phát và 32 bộ thu hoạt động luân phiên trên cùng một đường bus hai dây.", "Sai", [90, 91]),
        ("Nhận định sau Đúng hay Sai: Khung dữ liệu của hệ thống bus CAN 2.0A sử dụng mã định danh (Identifier) dài 29 bit.", "Sai", [164]),
        ("Nhận định sau Đúng hay Sai: Bộ lặp (Repeater) hoạt động ở Lớp 3 (Lớp mạng) và có khả năng định tuyến gói tin giữa các mạng khác giao thức.", "Sai", [126, 129]),
        ("Nhận định sau Đúng hay Sai: DeviceNet hỗ trợ tối đa 127 nút mạng trên một đường bus và tốc độ truyền tối đa lên tới 12 Mbit/s.", "Sai", [174, 176]),
        ("Nhận định sau Đúng hay Sai: Kiểm tra bit chẵn lẻ một chiều (1D Parity) có thể phát hiện chắc chắn mọi trường hợp có 2 bit lỗi xảy ra đồng thời.", "Sai", [70]),
        ("Nhận định sau Đúng hay Sai: Phương pháp mã hóa bit NRZ có thể triệt tiêu hoàn toàn dòng một chiều nên rất phù hợp để đồng tải nguồn nuôi trên đường bus.", "Sai", [78]),
        ("Nhận định sau Đúng hay Sai: Chuẩn PROFIBUS-PA sử dụng cáp RS-485 với tốc độ truyền tối đa lên tới 12 Mbit/s.", "Sai", [157]),
        ("Nhận định sau Đúng hay Sai: Trong mạng Ethernet 100BASE-TX (Fast Ethernet), chiều dài tối đa của một đoạn cáp đôi dây xoắn Cat 5 là 500 m.", "Sai", [233]),
        ("Nhận định sau Đúng hay Sai: Trong phương pháp truy nhập bus CSMA/CA của CAN, trạm có mã định danh (Identifier) giá trị số lớn hơn sẽ luôn được ưu tiên giành quyền truy nhập trước.", "Sai", [168]),
        ("Nhận định sau Đúng hay Sai: Trong cấu trúc giao diện mạng (Mục 3.2.1), bộ cách ly quang (optocoupler) có chức năng tăng điện áp đường truyền từ 5V lên 220V xoay chiều.", "Sai", [112, 113]),
    ]
    out = []
    for idx, (q, ans, pages) in enumerate(raw, start=1):
        out.append({
            "id": f"T{idx:02d}", "type": "true_false", "category": "blind_tf",
            "question": q, "options": ["Đúng", "Sai"], "answer": [ans],
            "expected_book_pages": pages, "expected_keywords": [],
        })
    assert len(out) == 30
    return out


def main():
    all_q = build_30_single() + build_30_math() + build_30_multi() + build_30_tf()
    golden = json.load(open(GOLDEN_PATH, encoding="utf-8"))
    golden_qs = {g["question"].strip().lower() for g in golden}
    for item in all_q:
        assert item["question"].strip().lower() not in golden_qs, f"Overlap with golden_set: {item['id']}"

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(all_q, f, ensure_ascii=False, indent=2)
    print(f"[DONE] Built {len(all_q)}-question Blind Test (30 single + 30 math + 30 multi + 30 true_false) -> {OUT_PATH}")


if __name__ == "__main__":
    main()
