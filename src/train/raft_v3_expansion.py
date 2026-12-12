"""
RAFT v3 Comprehensive Expansion Bank (Chapters 1-5 + 125 Figures/Diagrams + Protocol Frames).
100% textbook-verified (Hoàng Minh Sơn, 2006), 0% overlap with eval/golden_set.json.
"""

from src.harness.calculator import calc_beb_prob, calc_ethernet_opt_eff, calc_mtbf


def get_v3_extra_math(make_options) -> list[dict]:
    items = []
    # MTBF = n / (v * R) (Golden Q18 uses n=100, v=1e6, R=1e-10 -> exclude that combo)
    for n_b, v_kbps, r_exp in [(64, 500, -9), (128, 1000, -10), (200, 1000, -10), (256, 2000, -10), (500, 1000, -9)]:
        v_bps = v_kbps * 1000
        R = 10.0 ** r_exp
        val_s = round(calc_mtbf(n_b, v_bps, R), 1)
        val_str = f"{int(val_s)} giây" if val_s == int(val_s) else f"{val_s} giây"
        d_vals = [f"{int(val_s * m)} giây" for m in [0.1, 0.5, 10.0]]
        opts, ans = make_options(val_str, d_vals)
        code = f"result = round(calc_mtbf({n_b}, {v_bps}, 1e{r_exp}), 1)"
        items.append({
            "q_type": "math",
            "question": f"Một hệ thống truyền thông có chiều dài bức điện n = {n_b} bit, tốc độ truyền v = {v_kbps} kbit/s và tỉ lệ lỗi còn lại R = 10^{r_exp}. Thời gian trung bình giữa hai lần lỗi (T_MTBF) bằng bao nhiêu giây?",
            "options": opts,
            "answer": [ans],
            "code": code,
            "calc_val": val_s,
            "explain": f"Áp dụng T_MTBF = n / (v * R) = {n_b} / ({v_bps} * 10^{r_exp}) = {val_s} giây, chọn {ans}.",
        })

    # Ethernet BEB collision probability p(i)
    for i_col in [2, 3, 4, 5]:
        val = calc_beb_prob(i_col)
        val_str = f"{val:g}"
        d_vals = [f"{v:g}" for v in [val * 2, val / 2, val * 4] if v <= 1.0]
        while len(d_vals) < 3:
            d_vals.append(f"{round(val * 0.25, 6):g}")
        opts, ans = make_options(val_str, d_vals[:3])
        code = f"result = calc_beb_prob({i_col})"
        items.append({
            "q_type": "math",
            "question": f"Theo thuật toán BEB (Binary Exponential Backoff) trong Ethernet 802.3, xác suất để 2 trạm tiếp tục xảy ra xung đột tới lần thứ {i_col} là bao nhiêu?",
            "options": opts,
            "answer": [ans],
            "code": code,
            "calc_val": val,
            "explain": f"Áp dụng công thức BEB calc_beb_prob({i_col}) = {val_str}, chọn phương án {ans}.",
        })

    # Ethernet optimal efficiency eta = 1 / (1 + 2*e*v*l/(c*n))
    for v_mbps, l_m, n_bits in [(10, 500, 512), (10, 1000, 1024), (10, 2500, 12000), (100, 100, 512), (100, 100, 12000)]:
        v_bps = v_mbps * 1_000_000
        val = round(calc_ethernet_opt_eff(2.71828, v_bps, l_m, 200_000_000, n_bits) * 100, 1)
        d_vals = [f"{round(max(5.0, min(99.5, val + d)), 1)}%" for d in [-18.0, 12.0, -30.0]]
        opts, ans = make_options(f"{val}%", d_vals)
        code = f"result = round(calc_ethernet_opt_eff(2.71828, {v_bps}, {l_m}, 200_000_000, {n_bits}) * 100, 1)"
        items.append({
            "q_type": "math",
            "question": f"Tính hiệu suất đường truyền tối ưu của mạng Ethernet (η = 1 / (1 + 2·e·v·l/(c·n))) với v = {v_mbps} Mbit/s, chiều dài cáp l = {l_m} m, c = 2×10^8 m/s và chiều dài khung n = {n_bits} bit:",
            "options": opts,
            "answer": [ans],
            "code": code,
            "calc_val": val,
            "explain": f"Tính bằng calc_ethernet_opt_eff cho hiệu suất tối ưu xấp xỉ {val}%, chọn {ans}.",
        })

    return items


def get_v3_extra_single() -> list[tuple[str, str, list[str], str]]:
    """Verified Single-Choice questions covering 125 Figures, Protocol Frames, Ch.3 & Ch.5."""
    return [
        # Figures & Pinouts (Ch.2)
        ("Theo Hình 2.36 (Sơ đồ giắc cắm RS-232 loại DB-9), các chân 2, 3 và 5 tương ứng với các tín hiệu nào?",
         "Chân 2: RxD (nhận dữ liệu), Chân 3: TxD (phát dữ liệu), Chân 5: GND (đất tín hiệu)",
         ["Chân 2: TxD, Chân 3: RxD, Chân 5: DTR",
          "Chân 2: DCD, Chân 3: DSR, Chân 5: RTS",
          "Chân 2: RTS, Chân 3: CTS, Chân 5: RI"],
         "Theo Hình 2.36 (trang 88), trên giắc DB-9 chuẩn RS-232: chân 2 là RxD, chân 3 là TxD và chân 5 là GND."),
        ("Trên giắc cắm RS-232 loại DB-9 (Hình 2.36), chân số 1 và chân số 6 tương ứng với hai tín hiệu điều khiển nào?",
         "Chân 1: DCD (Data Carrier Detect) và Chân 6: DSR (Data Set Ready)",
         ["Chân 1: DSR và Chân 6: DCD",
          "Chân 1: RTS và Chân 6: CTS",
          "Chân 1: TxD và Chân 6: RxD"],
         "Theo Hình 2.36 (trang 88), chân 1 là DCD và chân 6 là DSR (chân 7=RTS, chân 8=CTS, chân 9=RI)."),
        ("Khi ghép nối trực tiếp hai máy tính (DTE-DTE) qua cổng RS-232 DB-9 tối thiểu 3 dây (null-modem), sơ đồ đấu chéo đúng là gì?",
         "TxD (chân 3) nối với RxD (chân 2), RxD (chân 2) nối với TxD (chân 3), và GND (chân 5) nối với GND (chân 5)",
         ["Nối thẳng chân 2 với chân 2, chân 3 với chân 3, chân 5 với chân 5",
          "Chỉ cần nối chân 1 (DCD) với chân 9 (RI) và chân 5 (GND)",
          "Nối chân 7 (RTS) với chân 5 (GND) và chân 3 với chân 3"],
         "Ghép nối null-modem 3 dây bắt buộc đấu chéo TxD↔RxD (chân 3↔2) và nối chung GND (chân 5↔5)."),
        ("Theo Hình 2.45 (Các phương pháp chặn đầu cuối RS-485/RS-422), phương pháp chặn đầu cuối nào dùng thêm tụ điện nối tiếp với điện trở để giảm công suất tiêu thụ dòng một chiều DC?",
         "Chặn nối tiếp RC (AC termination)",
         ["Chặn song song bằng 1 điện trở đơn 120 Ω",
          "Không chặn đầu cuối",
          "Chặn bằng cách nối đất trực tiếp hai dây A và B"],
         "Chặn nối tiếp RC (Hình 2.45) mắc tụ C nối tiếp với điện trở R để ngăn dòng một chiều DC chạy qua điện trở chặn."),
        ("Trong Hình 2.45 (Chặn tin cậy / Fail-safe biasing cho RS-485), vai trò của hai điện trở kéo lên nguồn (+5V) và kéo xuống đất (GND) là gì?",
         "Đảm bảo chênh lệch điện áp xác định ở trạng thái rỗi (bus idle) khi không có trạm nào phát, chống thu nhiễu",
         ["Tăng tốc độ truyền từ 100 kbit/s lên 100 Mbit/s",
          "Cấp nguồn nuôi 24V DC cho toàn bộ cảm biến giống AS-i",
          "Thay thế hoàn toàn chức năng của bộ lặp Repeater"],
         "Chặn tin cậy (Fail-safe biasing) tạo điện áp phân cực nhỏ khi bus rỗi giúp bộ thu luôn nhận đúng trạng thái logic rỗi."),
        ("Theo Hình 2.10 và Hình 2.11 (Cấu trúc mạch vòng tích cực), hai biện pháp kỹ thuật nào được dùng để tăng độ tin cậy khi đứt dây hoặc hỏng một trạm trên mạch vòng?",
         "Sử dụng mạch vòng đúp (dual ring) tự khép vòng khi sự cố và bộ chuyển mạch rẽ nhánh (by-pass switch)",
         ["Dùng thuật toán BEB và điện trở chặn 120 Ω",
          "Chuyển sang chế độ truyền không đồng bộ UART",
          "Tăng điện áp lên ±15V giống chuẩn RS-232"],
         "Hình 2.10 minh họa xử lý sự cố bằng mạch vòng đúp và Hình 2.11 minh họa bộ chuyển mạch by-pass để cô lập trạm hỏng."),
        # Chapter 3: Cables, Fiber Optics, PLC/PC Interfaces
        ("Trong cáp quang (Mục 3.1.3, Hình 3.7), điều kiện vật lý để ánh sáng truyền đi theo hiện tượng phản xạ toàn phần trong lõi sợi quang là gì?",
         "Chiết suất của lõi (n1) phải lớn hơn chiết suất của lớp vỏ bọc (n2) và góc tới lớn hơn hoặc bằng góc giới hạn",
         ["Chiết suất của lõi (n1) phải nhỏ hơn chiết suất lớp vỏ (n2)",
          "Lõi sợi quang phải làm bằng dây đồng xoắn có vỏ bọc kim loại",
          "Tín hiệu ánh sáng phải có tần số thấp hơn 31,25 kHz"],
         "Phản xạ toàn phần xảy ra khi ánh sáng đi từ môi trường chiết suất lớn (lõi n1) sang môi trường chiết suất nhỏ hơn (vỏ n2) với góc tới đạt điều kiện giới hạn."),
        ("Ưu điểm vượt trội nhất của cáp quang so với cáp đồng (đôi dây xoắn và cáp đồng trục) trong môi trường công nghiệp nặng là gì?",
         "Miễn nhiễm hoàn toàn với nhiễu điện từ, cách ly điện tuyệt đối, suy hao rất thấp và băng thông cực lớn",
         ["Giá thành đầu nối rẻ nhất và dễ tự bấm đầu bằng kìm thường",
          "Cho phép đồng tải nguồn nuôi 24V DC cho cơ cấu chấp hành trên cùng sợi quang",
          "Chỉ dùng được cho khoảng cách ngắn dưới 15 m"],
         "Cáp quang truyền tín hiệu ánh sáng nên miễn nhiễm nhiễu điện từ, cách ly điện hoàn toàn và truyền rất xa."),
        ("Trong cấu trúc giao diện mạng (Mục 3.2.1), bộ phận cách ly quang (optocoupler) đặt giữa bộ điều khiển truyền thông và bộ thu phát đường truyền có tác dụng gì?",
         "Cách ly về điện (galvanic isolation) giúp bảo vệ thiết bị điều khiển khỏi chênh lệch điện áp đất và xung nhiễu cao áp",
         ["Chuyển đổi giao thức từ Modbus sang Ethernet",
          "Nén dữ liệu để tăng gấp đôi tốc độ baud",
          "Thay thế bộ nhớ RAM của vi điều khiển"],
         "Cách ly quang tách biệt điện thế giữa mạch logic nội bộ và đường truyền bus công nghiệp."),
        ("Trong các phương án ghép nối PC với mạng công nghiệp (Mục 3.2.3), những chuẩn giao tiếp phần cứng nào thường được sử dụng cho card mạng công nghiệp?",
         "Cổng nối tiếp COM/USB (qua bộ chuyển đổi), khe cắm PCI/ISA hoặc thẻ PCMCIA",
         ["Chỉ có duy nhất cổng âm thanh 3.5 mm",
          "Chỉ kết nối trực tiếp vào nguồn xoay chiều 220V",
          "Chỉ dùng cáp dẹt màu vàng AS-i không cần giao diện"],
         "PC ghép nối mạng công nghiệp qua cổng nối tiếp/USB kèm bộ chuyển đổi hoặc card giao tiếp chuyên dụng PCI/ISA/PCMCIA."),
        # Chapter 4: Detailed Protocol Frames (Figures)
        ("Trong cấu trúc bức điện PROFIBUS (Mục 4.1.5), các byte phân cách khởi đầu SD1=10H, SD2=68H, SD3=A2H, SD4=DCH và SC=E5H lần lượt tương ứng với loại khung nào?",
         "SD1: khung không dữ liệu; SD2: khung dữ liệu độ dài biến đổi (tới 244 byte); SD3: khung dữ liệu cố định 8 byte; SD4: thẻ bài Token; SC: xác nhận ngắn 1 byte",
         ["SD1: thẻ bài Token; SD2: xác nhận ngắn; SD4: khung 1500 byte",
          "Tất cả các mã SD1..SD4 đều có độ dài cố định 8 byte dữ liệu",
          "SD2 dùng cho AS-i, SD4 dùng cho Ethernet"],
         "Theo mục 4.1.5, PROFIBUS phân biệt 5 định dạng bức điện qua byte khởi đầu SD1=10H, SD2=68H, SD3=A2H, SD4=DCH (Token) và SC=E5H."),
        ("Trong cấu trúc khung dữ liệu chuẩn CAN 2.0A (Hình 4.9), thứ tự các trường chính từ đầu đến cuối khung là gì?",
         "SOF (1 bit) -> Arbitration (11 bit ID + RTR) -> Control (6 bit, gồm DLC) -> Data (0-8 byte) -> CRC (15 bit + delimiter) -> ACK (2 bit) -> EOF (7 bit)",
         ["Preamble (7B) -> SFD (1B) -> Dst MAC (6B) -> Data (46-1500B) -> CRC-32",
          "Start ':' -> Address -> Function -> Data -> LRC -> CR LF",
          "SD2 (68H) -> LE -> LEr -> DA -> SA -> FC -> DU -> FCS -> ED (16H)"],
         "Khung dữ liệu CAN 2.0A gồm SOF, trường trọng tài (ID 11 bit + RTR), trường điều khiển (6 bit), dữ liệu (0-8 byte), CRC 15 bit, ACK và EOF."),
        ("Trong khung CAN, bit RTR (Remote Transmission Request) có giá trị logic 1 (mức lặn) dùng để phân biệt loại khung nào?",
         "Khung yêu cầu dữ liệu từ xa (Remote Frame — không mang trường dữ liệu)",
         ["Khung dữ liệu (Data Frame — RTR = 0 mức trội)",
          "Khung báo lỗi (Error Frame)",
          "Khung thẻ bài Token Passing"],
         "Trong CAN, Data Frame có RTR = 0 (trội), còn Remote Frame có RTR = 1 (lặn) nên Data Frame luôn thắng trọng tài nếu trùng Identifier."),
        ("Theo Hình 4.29 (Cấu trúc bức điện AS-i), độ dài của bức điện gọi từ trạm chủ (Master call) và bức điện trả lời từ trạm tớ (Slave response) lần lượt là bao nhiêu bit?",
         "Bức điện gọi từ trạm chủ dài 14 bit; bức điện trả lời từ trạm tớ dài 7 bit (cộng khoảng nghỉ thành 25 thời gian bit)",
         ["Trạm chủ dài 64 byte; trạm tớ dài 64 byte",
          "Trạm chủ dài 8 bit; trạm tớ dài 16 bit",
          "Trạm chủ dài 251 byte; trạm tớ dài 8 byte"],
         "Hình 4.29 trang 208 quy định rõ: Master call = 14 bit, Slave response = 7 bit, tổng 1 giao dịch kèm khoảng nghỉ = 25 thời gian bit (mỗi bit 6 µs)."),
        ("Theo Hình 4.36 (Cấu trúc bức điện Foundation Fieldbus H1), dung lượng dữ liệu sử dụng (Data) tối đa trong một bức điện là bao nhiêu byte?",
         "Tối đa 251 byte",
         ["Tối đa 8 byte", "Tối đa 4 bit", "Tối đa 1500 byte"],
         "Hình 4.36 trang 217 ghi rõ bức điện Foundation Fieldbus mang tối đa 251 byte dữ liệu."),
        ("Trong Foundation Fieldbus (Mục 4.7.6, Hình 4.39), các khối chức năng ứng dụng tiêu chuẩn (Function Blocks) như AI, AO, PID được dùng để làm gì?",
         "Thực hiện trực tiếp các chức năng đo lường, điều khiển vòng kín (PID) phân tán ngay tại các thiết bị trường",
         ["Chỉ dùng để định tuyến gói tin IP trên Internet",
          "Chỉ dùng để mã hóa bit FSK trên cáp đồng trục",
          "Thay thế điện trở chặn 120 Ω"],
         "Foundation Fieldbus cho phép phân tán trực tiếp các khối chức năng điều khiển vòng kín (AI, PID, AO) xuống các thiết bị trường."),
        ("Theo Hình 4.43 (Cấu trúc khung MAC Ethernet IEEE 802.3), trường Preamble và SFD (Start Frame Delimiter) ở đầu khung có độ dài và giá trị byte như thế nào?",
         "Preamble dài 7 byte (55H lặp lại) và SFD dài 1 byte (D5H)",
         ["Preamble dài 1 byte (10H) và SFD dài 7 byte",
          "Preamble dài 4 byte và SFD dài 4 byte",
          "Không có Preamble và SFD trong khung Ethernet 802.3"],
         "Hình 4.43 trang 228: Preamble 7 byte (55H) giúp đồng bộ nhịp, theo sau là SFD 1 byte (D5H) đánh dấu bắt đầu khung MAC."),
        ("Trong chuẩn Fast Ethernet IEEE 802.3u, chuẩn 100BASE-FX sử dụng loại cáp nào và chiều dài tối đa cho phép là bao nhiêu?",
         "Cáp quang đa mode (2 sợi quang), chiều dài tối đa 2000 m (chế độ full-duplex)",
         ["Cáp đôi dây xoắn Cat 3, tối đa 100 m",
          "Cáp đồng trục mỏng RG-58, tối đa 185 m",
          "Cáp dẹt 2 dây màu vàng, tối đa 100 m"],
         "100BASE-FX dùng cáp quang với khoảng cách truyền tới 2000 m ở chế độ song công toàn phần."),
        # Chapter 5: System Integration, IEC 61131-5, OPC (Figures 5.1 - 5.3)
        ("Theo Hình 5.1 (Mô hình giao tiếp mạng theo chuẩn IEC 61131-5), các khối hàm giao tiếp chuẩn giữa các PLC bao gồm những dịch vụ nào?",
         "Đọc/ghi biến từ xa (READ/WRITE), gửi/nhận không xác nhận (USEND/URCV), gửi/nhận có xác nhận (SEND/RCV) và kiểm tra trạng thái (STATUS/USTATUS)",
         ["Chỉ có duy nhất dịch vụ Ping ICMP",
          "Chỉ định nghĩa mã màu vỏ cáp RS-485",
          "Chỉ áp dụng cho mạng AS-i 167 kbit/s"],
         "Chuẩn IEC 61131-5 định nghĩa bộ khối hàm truyền thông chuẩn hóa cho PLC (READ, WRITE, SEND, RCV, USEND, URCV, STATUS...)."),
        ("Theo Hình 5.2 (Kiến trúc sơ lược của OPC), cấu trúc phân cấp 3 đối tượng bên trong một OPC-Server theo thứ tự từ ngoài vào trong là gì?",
         "OPC-Server -> OPC-Group -> OPC-Item",
         ["OPC-Item -> OPC-Group -> OPC-Server",
          "OPC-Client -> PLC -> RS-232",
          "Master -> Token -> Slave"],
         "Hình 5.2 trang 251: OPC-Server quản lý các OPC-Group, và mỗi OPC-Group chứa tập các OPC-Item gắn với dữ liệu thiết bị."),
        ("Theo Hình 5.3 (Các giao diện của OPC), sự khác nhau giữa Custom Interface và Automation Interface trong OPC là gì?",
         "Custom Interface tối ưu hiệu năng cho ngôn ngữ C/C++ (bắt buộc ở OPC-Server), còn Automation Interface (Wrapper) hỗ trợ các ngôn ngữ kịch bản/RAD như Visual Basic, Delphi, SCADA",
         ["Custom Interface chỉ chạy qua RS-232 còn Automation Interface chạy qua CAN",
          "Automation Interface thay thế hoàn toàn hệ điều hành Windows",
          "Hai giao diện này hoàn toàn giống nhau và không liên quan đến COM/DCOM"],
         "OPC cung cấp Custom Interface (hiệu năng cao cho C++) và Automation Interface (dễ lập trình cho VB/SCADA) dựa trên COM/DCOM."),
        ("Khi đánh giá và lựa chọn giải pháp mạng truyền thông công nghiệp (Mục 5.2), sự khác biệt điển hình giữa lĩnh vực tự động hóa chế tạo (rời rạc) và tự động hóa quá trình (liên tục) là gì?",
         "Tự động hóa chế tạo đòi hỏi tốc độ cao, thời gian phản ứng rất nhanh (ms); tự động hóa quá trình ưu tiên khoảng cách lớn, đồng tải nguồn và an toàn chống cháy nổ (như PROFIBUS-PA, FF H1)",
         ["Tự động hóa quá trình luôn cần tốc độ 1000 Mbit/s và không quan tâm chống cháy nổ",
          "Tự động hóa chế tạo chỉ được phép dùng tốc độ 31,25 kbit/s",
          "Hai lĩnh vực có yêu cầu kỹ thuật giống hệt nhau về mọi mặt"],
         "Mục 5.2.2 phân biệt rõ: chế tạo/rời rạc ưu tiên tốc độ & thời gian đáp ứng nhanh; quá trình/hóa chất ưu tiên an toàn cháy nổ & đồng tải nguồn."),
    ]


def get_v3_extra_negation() -> list[tuple[str, str, list[str], str]]:
    """Adversarial Negation questions covering Figures, Frames, Ch.3 & Ch.5."""
    return [
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về sơ đồ giắc cắm RS-232 loại DB-9 (Hình 2.36)?",
         "Chân số 1 là chân phát dữ liệu TxD và chân số 5 là chân báo chuông RI",
         ["Chân số 2 là RxD (nhận dữ liệu) và chân số 3 là TxD (phát dữ liệu)",
          "Chân số 5 là GND (đất tín hiệu chung)",
          "Chân số 7 là RTS và chân số 8 là CTS phục vụ bắt tay điều khiển luồng"],
         "Theo Hình 2.36 (trang 88), chân 1 là DCD và chân 5 là GND (TxD là chân 3, RI là chân 9)."),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về cáp quang (Mục 3.1.3)?",
         "Cáp quang dễ bị nhiễu điện từ mạnh từ các động cơ công suất lớn nên phải bọc thêm lưới đồng chống nhiễu",
         ["Cáp quang truyền tín hiệu bằng ánh sáng dựa trên nguyên lý phản xạ toàn phần (n1 > n2)",
          "Sợi quang đơn mode (Single-mode) có lõi rất nhỏ (~8-10 µm), ít tán sắc và truyền được khoảng cách rất xa",
          "Cáp quang cung cấp khả năng cách ly điện tuyệt đối giữa các thiết bị đầu cuối"],
         "Cáp quang truyền ánh sáng nên MIỄN NHIỄM hoàn toàn với nhiễu điện từ, không cần vỏ bọc đồng chống nhiễu."),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về các thiết bị liên kết mạng (Mục 3.4)?",
         "Bộ lặp (Repeater) hoạt động ở Lớp 3 và có chức năng định tuyến gói tin IP giữa các mạng khác giao thức",
         ["Cầu nối (Bridge) hoạt động ở Lớp 2 dựa trên địa chỉ MAC để lọc và chuyển tiếp khung tin",
          "Bộ định tuyến (Router) hoạt động ở Lớp 3 thực hiện tìm đường chuyển tiếp gói tin giữa các mạng",
          "Gateway hoạt động lên tới Lớp 7 để chuyển đổi giao thức giữa các hệ thống mạng khác chuẩn"],
         "Repeater chỉ hoạt động ở Lớp 1 (Vật lý) để khuếch đại và tái tạo tín hiệu trong cùng chuẩn mạng."),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về cấu trúc khung dữ liệu của hệ thống bus CAN?",
         "Sử dụng mã kiểm lỗi CRC 32 bit giống Ethernet IEEE 802.3",
         ["Trường dữ liệu (Data Field) có độ dài từ 0 đến 8 byte",
          "Trường mã định danh (Identifier) dài 11 bit ở CAN 2.0A và 29 bit ở CAN 2.0B",
          "Kết thúc khung bằng trường EOF gồm 7 bit mức lặn liên tiếp"],
         "CAN sử dụng mã kiểm lỗi CRC 15 bit (không phải CRC 32 bit như Ethernet)."),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về cấu trúc khung MAC Ethernet IEEE 802.3 (Hình 4.43)?",
         "Trường dữ liệu (Data) có thể dài tối đa 8 byte giống như CAN",
         ["Mở đầu khung gồm Preamble 7 byte (55H) và SFD 1 byte (D5H)",
          "Địa chỉ đích và địa chỉ nguồn chuẩn thường dài 6 byte (48 bit MAC)",
          "Sử dụng trường kiểm lỗi FCS dài 4 byte (CRC-32) ở cuối khung"],
         "Trường Data/PAD trong khung MAC Ethernet dài từ 46 đến 1500 byte (8 byte là của CAN)."),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về chuẩn OPC (Mục 5.3.2)?",
         "OPC là một chuẩn cáp truyền dẫn vật lý ở Lớp 1 thay thế cho RS-485",
         ["OPC (OLE for Process Control) được xây dựng trên nền tảng công nghệ COM/DCOM của Microsoft",
          "Cấu trúc đối tượng bên trong OPC-Server phân cấp gồm OPC-Server -> OPC-Group -> OPC-Item",
          "OPC giúp chuẩn hóa giao diện phần mềm giữa thiết bị điều khiển và các ứng dụng SCADA/HMI"],
         "OPC là chuẩn giao diện phần mềm tích hợp hệ thống (tầng ứng dụng), không phải chuẩn cáp vật lý Lớp 1."),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về hệ thống bus Foundation Fieldbus?",
         "Cả hai nhánh H1 và HSE đều chỉ chạy ở tốc độ duy nhất 31,25 kbit/s",
         ["Nhánh H1 sử dụng kỹ thuật truyền dẫn MBP (IEC 1158-2) tốc độ 31,25 kbit/s phù hợp môi trường cháy nổ",
          "Nhánh HSE (High Speed Ethernet) chạy ở tốc độ 100 Mbit/s dựa trên Fast Ethernet",
          "Trạm LAS (Link Active Scheduler) chịu trách nhiệm điều phối lịch trình truy nhập bus trong H1"],
         "Chỉ H1 chạy 31,25 kbit/s, còn HSE (High Speed Ethernet) chạy ở tốc độ 100 Mbit/s."),
        ("Phát biểu nào sau đây KHÔNG ĐÚNG về chế độ truyền Modbus ASCII và Modbus RTU (Mục 4.4.2)?",
         "Modbus ASCII sử dụng mã kiểm lỗi CRC 16 bit còn Modbus RTU sử dụng LRC 8 bit",
         ["Modbus ASCII biểu diễn mỗi byte dữ liệu bằng hai ký tự mã ASCII (7 bit) và bắt đầu bằng dấu ':'",
          "Modbus RTU truyền dòng nhị phân liên tục 8 bit với hiệu suất truyền cao hơn Modbus ASCII",
          "Modbus RTU phân tách các khung bức điện bằng khoảng thời gian im lặng tối thiểu 3,5 ký tự"],
         "Ngược lại: Modbus ASCII dùng LRC 8 bit, còn Modbus RTU dùng CRC 16 bit."),
    ]


def get_v3_extra_multi() -> list[tuple[str, list[tuple[str, str]], list[tuple[str, str]]]]:
    """Verified Multi-Select questions covering Figures, Frames, Ch.3 & Ch.5."""
    return [
        ("Những chân tín hiệu nào sau đây thuộc giắc cắm RS-232 DB-9 chuẩn (Hình 2.36)? (Chọn nhiều đáp án)",
         [("Chân 2 (RxD) và Chân 3 (TxD) dùng để nhận và phát dữ liệu", "Hình 2.36 quy định chân 2=RxD, chân 3=TxD."),
          ("Chân 5 (GND) là đất tín hiệu chung", "Chân 5 là Signal Ground."),
          ("Chân 7 (RTS) và Chân 8 (CTS) dùng để bắt tay điều khiển luồng", "Chân 7=RTS, chân 8=CTS.")],
         [("Chân 10 (+24V DC) cấp nguồn nuôi trực tiếp cho động cơ", "Giắc DB-9 chỉ có 9 chân (1..9) và không cấp nguồn 24V DC.")]),
        ("Những ưu điểm nào sau đây thuộc về cáp quang so với cáp đồng trong mạng công nghiệp (Mục 3.1.3)? (Chọn nhiều đáp án)",
         [("Miễn nhiễm hoàn toàn với nhiễu điện từ trường", "Truyền ánh sáng nên không bị ảnh hưởng nhiễu điện từ."),
          ("Cách ly điện tuyệt đối, an toàn trong môi trường dễ cháy nổ", "Không dẫn điện nên cách ly điện thế hoàn toàn."),
          ("Suy hao rất nhỏ, băng thông rộng, truyền được khoảng cách rất xa", "Đặc tính nổi bật của sợi quang.")],
         [("Cho phép đồng tải trực tiếp nguồn nuôi 24V DC qua lõi thủy tinh", "Sợi quang không dẫn dòng điện nên không thể đồng tải nguồn.")]),
        ("Những trường nào sau đây nằm trong cấu trúc khung dữ liệu chuẩn CAN 2.0A (Hình 4.9)? (Chọn nhiều đáp án)",
         [("Trường trọng tài (Arbitration Field) chứa mã định danh 11 bit và bit RTR", "Có trong khung CAN 2.0A."),
          ("Trường dữ liệu (Data Field) độ dài 0 đến 8 byte", "CAN mang 0-8 byte dữ liệu."),
          ("Trường kiểm lỗi CRC 15 bit và trường xác nhận ACK", "CAN dùng CRC 15 bit và ACK 2 bit.")],
         [("Trường Preamble 7 byte (55H) và SFD 1 byte (D5H)", "Đây là phần mở đầu của khung MAC Ethernet 802.3, không phải CAN.")]),
        ("Những trường nào sau đây có trong cấu trúc khung MAC Ethernet IEEE 802.3 (Hình 4.43)? (Chọn nhiều đáp án)",
         [("Preamble (7 byte) và SFD (1 byte) để đồng bộ và báo bắt đầu khung", "Có ở đầu khung Ethernet 802.3."),
          ("Địa chỉ đích (Destination) và địa chỉ nguồn (Source) dài 6 byte", "Địa chỉ MAC 48 bit."),
          ("Trường dữ liệu/đệm (Data/PAD 46-1500 byte) và FCS (CRC-32, 4 byte)", "Có trong khung MAC Ethernet.")],
         [("Bit trội/bit lặn phân giải trọng tài không phá hủy CSMA/CA", "Đây là cơ chế của CAN, không phải Ethernet 802.3.")]),
        ("Những đối tượng thành phần nào nằm trong kiến trúc phân cấp của một OPC-Server (Hình 5.2)? (Chọn nhiều đáp án)",
         [("OPC-Server (đối tượng gốc quản lý chung)", "Cấp cao nhất trong Hình 5.2."),
          ("OPC-Group (nhóm các dữ liệu cùng chu kỳ cập nhật)", "Cấp trung gian trong Hình 5.2."),
          ("OPC-Item (đại diện cho từng biến dữ liệu cụ thể của thiết bị)", "Cấp lá trong Hình 5.2.")],
         [("LAS (Link Active Scheduler)", "LAS là trạm điều phối bus của Foundation Fieldbus H1, không phải OPC.")]),
        ("Những định dạng bức điện nào tồn tại trong giao thức PROFIBUS (Mục 4.1.5)? (Chọn nhiều đáp án)",
         [("Khung không dữ liệu (SD1 = 10H)", "Định dạng SD1."),
          ("Khung mang dữ liệu có độ dài biến đổi tới 244 byte (SD2 = 68H)", "Định dạng SD2."),
          ("Khung thẻ bài Token (SD4 = DCH) và xác nhận ngắn 1 byte (SC = E5H)", "Định dạng SD4 và SC.")],
         [("Khung 14 bit gọi từ trạm chủ và 7 bit trả lời từ trạm tớ", "Đây là cấu trúc bức điện của AS-i (Hình 4.29), không phải PROFIBUS.")]),
        ("Những phát biểu nào sau đây ĐÚNG về chuẩn Foundation Fieldbus (Mục 4.7)? (Chọn nhiều đáp án)",
         [("Nhánh H1 sử dụng truyền dẫn MBP (IEC 1158-2) tốc độ 31,25 kbit/s, hỗ trợ an toàn cháy nổ", "Đặc trưng của FF H1."),
          ("Nhánh HSE chạy ở tốc độ 100 Mbit/s dựa trên Fast Ethernet", "Đặc trưng của FF HSE."),
          ("Hỗ trợ phân tán các khối chức năng điều khiển (Function Blocks: AI, AO, PID) xuống thiết bị trường", "Đặc trưng nổi bật của FF ở Mục 4.7.6.")],
         [("Sử dụng cáp đồng trục dày 10BASE5 với bộ nối vampire tap cho nhánh H1", "10BASE5 là của Ethernet, không phải FF H1.")]),
        ("Những biện pháp nào giúp tăng độ tin cậy và khắc phục sự cố trong cấu trúc mạch vòng tích cực (Mục 2.3.2, Hình 2.10–2.11)? (Chọn nhiều đáp án)",
         [("Sử dụng mạch vòng đúp (dual ring) để tự động khép vòng khi đứt cáp", "Minh họa ở Hình 2.10."),
          ("Sử dụng bộ chuyển mạch rẽ nhánh (by-pass switch) để tách trạm gặp sự cố khỏi vòng", "Minh họa ở Hình 2.11.")],
         [("Tháo bỏ toàn bộ điện trở chặn đầu cuối 120 Ω", "Điện trở chặn dùng cho cấu trúc đường thẳng bus RS-485, không phải biện pháp sửa lỗi mạch vòng."),
          ("Giảm tốc độ truyền xuống 10 bit/s", "Không phải biện pháp xử lý đứt cáp/hỏng trạm trên mạch vòng.")]),
        ("Những dịch vụ truyền thông chuẩn nào được định nghĩa trong chuẩn IEC 61131-5 cho PLC (Mục 5.3.1, Hình 5.1)? (Chọn nhiều đáp án)",
         [("Truy cập biến đọc/ghi từ xa (READ, WRITE)", "Nhóm hàm READ/WRITE trong IEC 61131-5."),
          ("Gửi/nhận thông báo có xác nhận (SEND, RCV) và không xác nhận (USEND, URCV)", "Nhóm hàm SEND/RCV và USEND/URCV."),
          ("Kiểm tra và báo cáo trạng thái thiết bị (STATUS, USTATUS)", "Nhóm hàm trạng thái trong IEC 61131-5.")],
         [("Thuật toán phân giải xung đột BEB 512 bit", "BEB là thuật toán MAC của Ethernet 802.3, không phải IEC 61131-5.")]),
        ("Những đặc điểm nào sau đây ĐÚNG về chuẩn Fast Ethernet (IEEE 802.3u, Mục 4.8.8)? (Chọn nhiều đáp án)",
         [("Tốc độ truyền dữ liệu đạt 100 Mbit/s", "Fast Ethernet có tốc độ 100 Mbit/s."),
          ("Chuẩn 100BASE-TX dùng 2 đôi dây xoắn Cat 5 (tối đa 100 m) và mã hóa 4B5B + MLT-3", "Thông số chuẩn của 100BASE-TX."),
          ("Chuẩn 100BASE-FX dùng cáp quang đạt chiều dài tới 2000 m ở chế độ full-duplex", "Thông số chuẩn của 100BASE-FX.")],
         [("Sử dụng mã hóa Manchester-II ở tốc độ 31,25 kbit/s", "Đây là thông số của MBP (IEC 1158-2), không phải Fast Ethernet.")]),
    ]


def get_v3_extra_tf() -> list[tuple[str, str, str]]:
    """Balanced True/False questions (8 Đúng + 8 Sai) covering Figures, Frames, Ch.3 & Ch.5."""
    return [
        ("Nhận định sau Đúng hay Sai: Theo Hình 2.36 (giắc RS-232 DB-9), chân số 2 là RxD (nhận dữ liệu), chân số 3 là TxD (phát dữ liệu) và chân số 5 là GND.",
         "Đúng", "Hình 2.36 trang 88 quy định chính xác: chân 2=RxD, chân 3=TxD, chân 5=GND."),
        ("Nhận định sau Đúng hay Sai: Theo Hình 2.36 (giắc RS-232 DB-9), chân số 1 là chân đất tín hiệu GND và chân số 5 là chân DCD.",
         "Sai", "Ngược lại: trên giắc DB-9 chuẩn RS-232, chân 1 là DCD và chân 5 mới là GND."),
        ("Nhận định sau Đúng hay Sai: Trong Hình 2.45, phương pháp chặn đầu cuối nối tiếp RC (mắc tụ điện nối tiếp điện trở chặn) giúp giảm đáng kể dòng tiêu thụ một chiều DC so với chặn song song thuần trở.",
         "Đúng", "Tụ điện C chặn thành phần dòng một chiều DC đi qua điện trở chặn R."),
        ("Nhận định sau Đúng hay Sai: Cáp quang đơn mode (Single-mode) có đường kính lõi lớn hơn nhiều so với cáp quang đa mode (Multi-mode) và chỉ truyền được khoảng cách ngắn.",
         "Sai", "Ngược lại: sợi quang đơn mode có lõi rất nhỏ (~8-10 µm), ít tán sắc nhất và truyền được khoảng cách rất xa."),
        ("Nhận định sau Đúng hay Sai: Trong cấu trúc bức điện PROFIBUS, mã khởi đầu SD4 = DCH dùng cho khung thẻ bài Token và SC = E5H dùng cho bức điện xác nhận ngắn 1 byte.",
         "Đúng", "Theo mục 4.1.5, SD4=DCH là khung Token và SC=E5H là xác nhận ngắn."),
        ("Nhận định sau Đúng hay Sai: Trong chuẩn CAN, khung yêu cầu từ xa (Remote Frame) có bit RTR = 0 (mức trội) nên luôn có độ ưu tiên cao hơn khung dữ liệu (Data Frame) cùng mã định danh.",
         "Sai", "Ngược lại: Data Frame có RTR = 0 (trội), còn Remote Frame có RTR = 1 (lặn) nên Data Frame ưu tiên cao hơn."),
        ("Nhận định sau Đúng hay Sai: Theo Hình 4.29, trong mạng AS-i, bức điện gọi từ trạm chủ dài 14 bit và bức điện trả lời từ trạm tớ dài 7 bit.",
         "Đúng", "Hình 4.29 trang 208 quy định Master call = 14 bit, Slave response = 7 bit."),
        ("Nhận định sau Đúng hay Sai: Trong khung MAC Ethernet IEEE 802.3 (Hình 4.43), tổng chiều dài tối thiểu của một khung MAC (từ Destination Address đến FCS) là 64 byte.",
         "Đúng", "Khung MAC Ethernet tối thiểu 64 byte (512 bit) để đảm bảo phát hiện xung đột CSMA/CD."),
        ("Nhận định sau Đúng hay Sai: Trong khung MAC Ethernet IEEE 802.3, trường dữ liệu có độ dài tối đa là 251 byte giống Foundation Fieldbus.",
         "Sai", "Khung MAC Ethernet mang tối đa 1500 byte dữ liệu (251 byte là của Foundation Fieldbus H1)."),
        ("Nhận định sau Đúng hay Sai: Bộ chuyển mạch (Switch) trong mạng LAN Ethernet 802.3 giúp tách miền xung đột giữa các cổng và cho phép truyền song công toàn phần (full-duplex) loại bỏ xung đột CSMA/CD.",
         "Đúng", "Theo mục 4.8.7, mạng LAN chuyển mạch (Switched Ethernet) tách miền xung đột theo từng cổng và nâng cao mạnh tính năng thời gian thực."),
        ("Nhận định sau Đúng hay Sai: Kiến trúc đối tượng của một OPC-Server (Hình 5.2) gồm 3 cấp phân cấp là OPC-Server -> OPC-Group -> OPC-Item.",
         "Đúng", "Hình 5.2 trang 251 mô tả chính xác 3 cấp đối tượng OPC-Server, OPC-Group và OPC-Item."),
        ("Nhận định sau Đúng hay Sai: Chuẩn IEC 61131-5 chỉ quy định ngôn ngữ lập trình bậc thang (Ladder Diagram) cho PLC chứ không liên quan đến dịch vụ truyền thông mạng.",
         "Sai", "Ngôn ngữ lập trình là IEC 61131-3; còn IEC 61131-5 quy định các dịch vụ và khối hàm truyền thông mạng cho PLC."),
        ("Nhận định sau Đúng hay Sai: Trong Foundation Fieldbus H1, người dùng có thể thực thi trực tiếp các khối chức năng điều khiển vòng kín (như AI, PID, AO) ngay trên các thiết bị trường.",
         "Đúng", "Theo mục 4.7.6 (Hình 4.39), FF H1 hỗ trợ phân tán các khối chức năng ứng dụng ngay tại thiết bị trường."),
        ("Nhận định sau Đúng hay Sai: Trong mạng Ethernet 10BASE2, các trạm nối vào cáp đồng trục dày bằng bộ nối vòi hút (vampire tap) với chiều dài đoạn tối đa 500 m.",
         "Sai", "Cáp đồng trục dày + vampire tap + 500 m là đặc trưng của 10BASE5; còn 10BASE2 dùng cáp đồng trục mỏng RG-58 + đầu nối BNC chữ T (185-200 m)."),
        ("Nhận định sau Đúng hay Sai: Mạng không dây (vô tuyến) trong Chương 3 có ưu điểm linh hoạt cho các thiết bị di động nhưng nhạy cảm hơn với nhiễu và yêu cầu cao về bảo mật so với cáp quang.",
         "Đúng", "Mục 3.1.4 nêu rõ ưu điểm linh hoạt của truyền dẫn vô tuyến kèm hạn chế về nhiễu và an toàn truyền thông."),
        ("Nhận định sau Đúng hay Sai: Trong cấu trúc giao diện mạng (Mục 3.2.1), bộ cách ly quang (optocoupler) có chức năng tăng điện áp đường truyền từ 5V lên 220V xoay chiều.",
         "Sai", "Bộ cách ly quang dùng để cách ly điện thế (galvanic isolation) bảo vệ mạch điều khiển khỏi nhiễu và chênh lệch điện áp đất."),
    ]
