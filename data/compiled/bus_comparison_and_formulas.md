# Tài liệu Tổng hợp Biên dịch (Compiled Knowledge Base)
*Nguồn duy nhất: Giáo trình Mạng truyền thông công nghiệp – Hoàng Minh Sơn (NXB KH&KT, 2006, in lần 3).*

---

## 1. Bảng so sánh 8 Hệ thống Bus tiêu biểu (Chương 4)

| Hệ thống Bus | Lớp OSI thực hiện | Kỹ thuật truyền dẫn / Cáp | Cấu trúc mạng (Topology) | Truy nhập bus / Giao tiếp | Tốc độ truyền tối đa | Chiều dài tối đa | Số trạm tối đa | Mã hóa bit | Bảo toàn dữ liệu / Đặc trưng |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **PROFIBUS-FMS** | Lớp 1, 2 (FDL), 7 (FMS+LLI) | RS-485, RS-485IS, Cáp quang; cáp STP loại A | Đường thẳng (trunk/drop hoặc daisy-chain từ 1.5 Mbit/s), sao/vòng (quang) | Token-Passing (Multi-Master) | 9,6 kbit/s – 12 Mbit/s | 1200m (≤93,75k), 1000m (187,5k), 400m (500k), 200m (1,5M), 100m (3–12M) | 32/đoạn, tối đa 126 (dùng tối đa 9 bộ lặp = 10 đoạn) | NRZ | HD = 4, UART 11 bit (parity chẵn), trở chặn tin cậy 390Ω–220Ω–390Ω, SD1=10H, SD2=68H, SD3=A2H, SD4=DCH, ED=16H, địa chỉ 0–126 (127 broadcast) |
| **PROFIBUS-DP** | Lớp 1, 2 (FDL) + DDLM / Giao diện sử dụng | RS-485, RS-485IS, Cáp quang; cáp STP loại A | Đường thẳng (trunk/drop hoặc daisy-chain) | Master/Slave (tuần hoàn CSRD) + Token-Passing (Multi-Master) | 9,6 kbit/s – 12 Mbit/s | 100m – 1200m/đoạn (Bảng 4.1) | 32/đoạn, tối đa 126 (9 bộ lặp) | NRZ | HD = 4; mỗi slave tối đa 246 byte in / 246 byte out; DP-V0 (tuần hoàn, GSD), DP-V1 (không tuần hoàn, PROFIsafe, EDD/FDT), DP-V2 (DXB tớ-tớ, đẳng thời isochronous) |
| **PROFIBUS-PA** | Lớp 1 (MBP), 2 (FDL) + Giao diện sử dụng | MBP (IEC 1158-2 cũ), đôi dây xoắn STP, đồng tải nguồn, an toàn cháy nổ EEx ia/ib | Đường thẳng (trunk/drop), sao, cây | Master/Slave (ghép DP qua DP/PA-Link hoặc Coupler) | Cố định 31,25 kbit/s | 1900m/đoạn, tối đa 9500m (4 bộ lặp = 5 đoạn) | 32/đoạn (thực tế 8–10 ở vùng nguy hiểm), tối đa 126 | Manchester | Trở đầu cuối RC (100Ω và 2µF), đồng tải nguồn, mô hình FISCO (≥10mA/trạm) |
| **CAN** | Lớp 1 (phần trên), Lớp 2 (MAC + LLC) | Đôi dây xoắn + RS-485 (ISO 11898), cáp quang | Đường thẳng (trunk/drop, nhánh < 0,3m) | CSMA/CA (phân xử theo từng bit mã căn cứ; bit 0 trội lấn át bit 1 lặn; ID càng nhỏ ưu tiên càng cao) | 1 Mbit/s (40m) đến 50 kbit/s (1000m) | 40m (1 Mbit/s), 1000m (50 kbit/s) | ~64 trạm (đường thẳng đôi dây xoắn) | NRZ + Nhồi bit (sau 5 bit giống nhau) | Khung dữ liệu 0–8 byte; CAN 2.0A (ID 11 bit), CAN 2.0B (ID 29 bit); CRC 15 bit ($G=x^{15}+x^{14}+x^{10}+x^8+x^7+x^4+x^3+1$); tỉ lệ lỗi còn lại $< 4,7\times 10^{-11}$ |
| **DeviceNet** | Trên nền CAN (lớp 1, 2) + Lớp 7 (mô hình đối tượng) | Trên nền CAN (đôi dây xoắn) | Đường trục/đường nhánh (nhánh < 6m) | Producer/Consumer, Peer-to-Peer, Master/Slave (Polling, Strobing, Cyclic, Change of State) | 125 kbit/s, 250 kbit/s, 500 kbit/s | 500m (125k), 250m (250k), 100m (500k) | Tối đa 64 trạm (MAC-ID 0..63) | NRZ + Nhồi bit (CAN) | Chỉ dùng khung chuẩn CAN 11 bit (4 nhóm thông báo); địa chỉ `MAC-ID:Class:Instance:Attribute/Service` |
| **Modbus (chuẩn)** | Lớp 7 (ứng dụng) | RS-232C (điểm-điểm) hoặc RS-485 (nhiều điểm) | Điểm-điểm hoặc bus | Master/Slave (hỏi/đáp, địa chỉ 0–247, 0 là broadcast, mã hàm 1–127) | Tùy cổng nối tiếp | Tùy RS-232/RS-485 | Tối đa 247 trạm tớ | Theo RS-232/485 | Chế độ **ASCII** (ký tự 7 bit, bắt đầu `:`, kết thúc CRLF, khoảng trống max 1s, kiểm lỗi **LRC 8 bit**); chế độ **RTU** (ký tự 8 bit, dòng liên tục, khoảng trống đầu/cuối ≥ 3,5 ký tự, max giữa khung 1,5 ký tự, **CRC 16 bit**) |
| **Modbus Plus** | Lớp 1, 2 (LLC+MAC+HDLC), 7 | Đôi dây xoắn + RS-485 | Bus | Token-Passing (Peer-to-Peer ở lớp dưới, vẫn Master/Slave ở mức thông báo) | 1 Mbit/s | 500m không bộ lặp | Theo mạng | Theo RS-485 | Đóng gói trong khung HDLC có CRC 2 byte |
| **INTERBUS** | Lớp 1, 2 (BLL + PDL), 7 (PMS + LLI + ALI) | Đôi dây xoắn + RS-485 (5 dây), cáp quang, hồng ngoại | Mạch vòng tích cực (2 cấp: vòng chính + vòng phụ; đi/về trong 1 cáp) | TDMA + Master/Slave, cơ chế **khung tổng hợp (summation frame / thanh ghi dịch chuyển)** | 500 kbit/s | 400m giữa 2 trạm, tổng toàn mạng tới 13 km (bus cục bộ max 10m, lắp đặt max 50m) | Tối đa 256 trạm | NRZ (INTERBUS-Loop dùng Manchester đồng tải nguồn) | Full-duplex; khung tuần hoàn bắt đầu bằng từ Loopback 16 bit, dữ liệu 0–512 byte, FCS 32 bit (16 bit CRC + 16 bit CNTR); tự định địa chỉ vật lý; lỗi rỗi > 20ms |
| **AS-i** | Gói gọn hoàn toàn trong **Lớp 1 (vật lý)** | Cáp 2 dây đồng tải nguồn (cáp tròn hoặc cáp dẹt AS-i, lõi 1,5mm, 24VDC ≥ 2A) | Tùy ý: đường thẳng (daisy-chain, trunk/drop), cây; **không cần trở đầu cuối** | Master/Slave (Polling tuần tự) | Cố định 167 kbit/s (thời gian bit = 6 µs) | 100m (chưa dùng bộ lặp/mở rộng) | 1 Master + tối đa **31 Slave** (mỗi slave tối đa 4 thiết bị → **124 kênh vào số + 124 kênh ra số**) | **APM** (Alternate Pulse Modulation = kết hợp Manchester + AFP) | Lời gọi chủ 14 bit, trả lời tớ 7 bit, thời gian nghỉ 3–8 bit; chu kỳ bus tối đa ≤ 5ms (31 slave: `33 × 25 × 6µs = 4,95ms`); kiểm lỗi lớp 1 bằng parity (HD = 2) + lấy mẫu 16 lần/bit |
| **Foundation Fieldbus H1** | Lớp 1 (IEC 1158-2), 2 (DLL), 7 (FMS + FAS) | Cáp điện loại A/B/C/D (Loại A: STP #18 AWG 1900m; B: 1200m; C: 400m; D: 200m), cáp quang | Đường trục/nhánh (spur 1–120m), daisy-chain, sao, điểm-điểm | Kết hợp Master/Slave + Token Passing + TDMA qua bộ **LAS** (Link Active Scheduler): giao tiếp lập lịch (Compel Data CD, Publisher/Subscriber) & không lập lịch (Pass Token PT) | 31,25 kbit/s (H1) | 1900m/đoạn (cáp A), tối đa 9500m (4 bộ lặp) | Tối đa 32/đoạn, tối đa 240 toàn mạng (4 bộ lặp) | Manchester lưỡng cực (bit 1 sườn xuống, bit 0 sườn lên; đồng tải nguồn 9–32VDC, tín hiệu 0,75–1V) | Dữ liệu tối đa 251 byte/bức điện; 3 kiểu VCR (Client/Server, Report Distribution, Publisher/Subscriber); 3 loại khối ứng dụng: Resource, Function (AI/AO/DI/DO/PID...), Transducer |
| **Ethernet (IEEE 802.3)** | Lớp 1 (Vật lý) + Lớp 2a (MAC) | 10BASE5 (đồng trục dày 500m, 100 trạm, vampire tap), 10BASE2 (đồng trục mỏng 200m, 30 trạm, BNC chữ T), **10BASE-T** (đôi dây xoắn 100m, 1024 trạm, cấu trúc sao qua Hub/Switch), 10BASE-F (quang 2000m, 1024 trạm) | Logic: bus; Vật lý: đường thẳng (đồng trục) hoặc **hình sao (10BASE-T)** | CSMA/CD + thuật toán **BEB** (Binary Exponential Backoff, khe thời gian 512 bit = 51,2µs, max 1023 khe, báo lỗi sau 16 xung đột) | 10 Mbit/s (802.3), 100 Mbit/s (Fast Ethernet 802.3u: 100BASE-T4/TX 100m, FX 2000m) | Xem cột cáp; tổng tối đa 2,5 km và tối đa 4 bộ lặp (10 Mbit/s) | 30 / 100 / 1024 tùy chuẩn cáp | Manchester (802.3: bit 0 sườn lên, bit 1 sườn xuống, ±0,85V); 100BASE-TX dùng 4B5B | Khung MAC: Preamble 7B (55H) + SFD 1B (D5H) + Dst 6B + Src 6B + Len/Type 2B + Data/PAD 46–1500B + FCS CRC-32 4B (khung tối thiểu 64 byte) |

---

## 2. Bảng so sánh Chuẩn truyền dẫn Vật lý (Mục 2.8)

| Thông số | RS-232 (EIA/TIA-232F) | RS-422 (EIA/TIA-422B) | RS-485 (EIA/TIA-485A) | MBP (IEC 1158-2) |
| :--- | :--- | :--- | :--- | :--- |
| **Phương thức truyền** | Không đối xứng (so với đất) | Chênh lệch đối xứng (A–B) | Chênh lệch đối xứng (A–B) | Chênh lệch đối xứng, đồng tải nguồn |
| **Liên kết / Chế độ** | Điểm–điểm, full-duplex (tối thiểu 3 dây) | Điểm–điểm / điểm–nhiều điểm (1 phát, 10 thu); 2 dây half / 4 dây full | Nhiều điểm (bus); 2 dây half-duplex / 4 dây full-duplex | Đường thẳng, cây, sao, hỗn hợp; đồng bộ |
| **Mức logic** | Logic 0: +3V đến +15V; Logic 1: -15V đến -3V | Dương = logic 0, Âm = logic 1; ngưỡng thu ±200mV | Phát ±1,5V..±5V; Thu ±0,2V..±5V (độ nhạy ±200mV) | 0,75–1V (Manchester) |
| **Điện áp chế độ chung $V_{CM}$** | Không áp dụng | -7V đến +7V | **-7V đến +12V** | — |
| **Trở kháng đầu vào** | 3–7 kΩ | ≥ 4 kΩ | ≥ 12 kΩ | Rất lớn |
| **Số trạm / đoạn** | 1 phát – 1 thu | 1 phát – 10 thu | 32 tải đơn vị (UL) (hoặc 64/128 với 1/2, 1/4 UL) | Tối đa 32/đoạn (thực tế 9/9/22/32 theo Kiểu I–IV Bảng 2.6) |
| **Chiều dài tối đa** | 30–50m (ở 19,2 kBd) | 1200 m | 1200 m (không bộ lặp) | 400m – 1900m (Bảng 2.7, dự trữ FDE 9 mA) |
| **Tốc độ tối đa** | 19,2 kBd chuẩn (tới 115,2–460 kBd) | ~10 Mbit/s | 10–12 Mbit/s | 31,25 kbit/s |
| **Trở đầu cuối** | Không | 100 Ω | 100–120 Ω (chỉ đặt ở **2 đầu dây**, không đặt ở mỗi trạm) | 100 Ω (RC: 100Ω + 2µF) |

**4 phương pháp chặn đầu cuối RS-485/422 (Hình 2.45):**
- *Không chặn:* Tốc độ Thấp, Chất lượng Kém, Tốn hao nguồn Thấp.
- *Chặn song song:* Tốc độ Cao, Chất lượng Tốt, Tốn hao nguồn Cao.
- *Chặn RC:* Tốc độ Trung bình, Chất lượng Hạn chế, Tốn hao nguồn Thấp.
- *Chặn tin cậy (fail-safe biasing):* Tốc độ Cao, Chất lượng Tốt, Tốn hao nguồn Cao (tạo thiên áp khi bus rỗi/sự cố).

---

## 3. Danh mục 12 Nhóm Công thức Tính toán Trọng tâm trong Giáo trình

1. **Lượng thông tin & Đơn vị (tr.12–13):**
   - Phân biệt $M$ trạng thái cần $\log_2(M)$ bit (16 màu = 4 bit, 256 ký tự = 8 bit).
   - Quy ước trong sách: `1 kbit = 1024 bit`, `1 Mbit = 1024 kbit`, `1 Gbit = 1024 Mbit`.
2. **Tốc độ truyền bit & Chu kỳ bit (tr.18):**
   - $v = f \cdot n$ (bit/s), với $f$ là tần số nhịp (Baud), $n$ là số bit/nhịp.
   - Thời gian bit / Chu kỳ bit: $T_B = 1/v$ (khi $n=1$ thì $T_B = 1/f$).
3. **Thời gian lan truyền tín hiệu (tr.19):**
   - $T_s = \frac{l}{k \cdot c}$, với $c = 300{.}000{.}000\text{ m/s}$, $k = \frac{1}{\sqrt{\varepsilon}}$.
   - Với cáp Polyethylen ($\varepsilon = 2{,}3 \Rightarrow k \approx 0{,}67$) hoặc cáp quang: $T_s\text{ (giây)} = \frac{l\text{ (mét)}}{200{.}000{.}000}$.
4. **Điều kiện ràng buộc CSMA/CD (tr.64 & tr.229):**
   - $\frac{n}{v} > 2 T_s \iff l \cdot v < 100{.}000{.}000 \cdot n$ (với $l$ tính bằng mét, $v$ tính bằng bit/s, $n$ là chiều dài bức điện tính bằng bit, $k = 0{,}67$).
5. **Điều kiện ràng buộc CSMA/CA (tr.65–66):**
   - $T_B = \frac{1}{v} > 2 T_s \iff l \cdot v < 100{.}000{.}000$ (không phụ thuộc chiều dài bức điện $n$).
6. **Thời gian trung bình giữa hai lần lỗi $T_{MTBF}$ (tr.68):**
   - $T_{MTBF} = \frac{n}{v \cdot R}$ (giây), với $n$ là chiều dài bức điện (bit), $v$ là tốc độ truyền (bit/s), $R$ là tỉ lệ lỗi còn lại.
7. **Khoảng cách Hamming (tr.68–69):**
   - Phát hiện chắc chắn $k$ bit lỗi $\Rightarrow HD = k + 1$. (Parity 1 chiều: $HD = 2$; Parity 2 chiều: $HD = 4$; Bus trường thông dụng: $HD = 4$, độ tin cậy rất cao: $HD = 6$).
8. **Hiệu suất truyền dữ liệu $E$ (tr.69–70):**
   - $E = \frac{m \cdot (1 - p)^n}{n}$, với $m$ là số bit dữ liệu, $n$ là tổng chiều dài bức điện, $p$ là tỉ lệ bit lỗi.
9. **Parity, CRC & Bit Stuffing (tr.70–76):**
   - *Parity chẵn:* $p = 0$ nếu tổng số bit 1 là chẵn; *Parity lẻ:* $p = 0$ nếu tổng số bit 1 là lẻ.
   - *CRC:* Thêm $r$ bit 0 vào dãy nguồn $I$ (với $r$ là bậc đa thức phát $G$) được $P$; chia đa thức nhị phân (XOR không nhớ) $P : G$ lấy phần dư $R$ ($r$ bit); truyền đi $D = P + R$.
   - *Bit stuffing:* Sau $n$ bit 1 liên tiếp (HDLC: $n=5$; CAN: 5 bit giống nhau) chèn thêm 1 bit đảo (bit 0).
10. **Định lý Nyquist, Shannon & Cáp quang (tr.102–108):**
    - *Nyquist (không nhiễu):* $C_{\max} = 2 H \log_2 X$ (bit/s), nhị phân $X = 2 \Rightarrow 2H$.
    - *Shannon (có nhiễu):* $C_{\max} = H \log_2(1 + S/N)$ (bit/s).
    - *Cáp quang:* Phản xạ toàn phần khi $\alpha \ge \arctan(n_1/n_2)$; góc tiếp nhận $\sin\varphi = \sqrt{n_1^2 - n_2^2}$.
11. **Chu kỳ bus AS-i (tr.210–211):**
    - Mỗi giao dịch gồm 25 thời gian bit (14 bit chủ + nghỉ + 7 bit tớ + nghỉ), mỗi bit = $6\,\mu\text{s}$. Với 31 trạm tớ + 2 bức điện tham số = 33 bức điện: $T_{\text{chu kỳ}} = (33 + e) \times 25 \times 6\,\mu\text{s}$ (khi $e=0$ lỗi: $4{,}95\text{ ms}$; $e=1$ lỗi: $5{,}1\text{ ms}$; $e=10$ lỗi: $6{,}45\text{ ms}$).
12. **Ethernet BEB & Hiệu suất tối ưu (tr.229–231):**
    - *BEB:* Sau lần xung đột thứ $i$, chọn ngẫu nhiên số khe thời gian trong $[0, 2^i - 1]$ (sau lần 10 giữ tối đa $1023$, sau 16 lần báo lỗi). Xác suất 2 trạm xung đột tới lần $i$ ($i > 2$): $p(i) = p(i-1) / 2^{i-1}$ (với $p(2) = 0{,}5$).
    - *Hiệu suất tối ưu Ethernet:* $\eta = \frac{1}{1 + 2 e v l / (c n)}$.

---

## 5. Bảng tổng hợp 6 phương pháp Mã hóa bit (Mục 2.7 tr.76–80 & Mục 4.6.5 tr.208–210)

| Phương pháp mã hóa | Nguyên lý mã hóa | Đồng bộ nhịp (Clock) | Triệt tiêu dòng một chiều (DC) & Đồng tải nguồn nuôi | Đặc tính nhiễu / Tốc độ / Ứng dụng |
| :--- | :--- | :--- | :--- | :--- |
| **NRZ (Non-Return to Zero)** | Mức điện áp giữ nguyên suốt chu kỳ bit (không về 0) | Kém (mất đồng bộ khi chuỗi dài bit 0 hoặc 1 giống nhau) | **KHÔNG** triệt tiêu dòng một chiều → **không** đồng tải nguồn | Đơn giản, dải tần thấp nhất; dùng với UART/RS-232/RS-485/CAN (kèm nhồi bit) |
| **RZ (Return to Zero)** | Mức tín hiệu trở về 0 ở nửa sau chu kỳ bit | Tốt hơn NRZ nhưng vẫn mất đồng bộ với chuỗi bit 0 dài | **KHÔNG** triệt tiêu dòng một chiều | Dải tần gấp đôi NRZ |
| **Mã Manchester / Manchester-II** | Mã hóa bằng sườn chuyển mức ở **giữa chu kỳ bit** (IEEE 802.3: bit 0 sườn lên, bit 1 sườn xuống) | **Tốt** (tự mang thông tin nhịp trong mỗi bit) | **CÓ** triệt tiêu dòng một chiều → **cho phép đồng tải nguồn nuôi** | Bền vững với nhiễu, dải tần gấp đôi NRZ; dùng trong **Ethernet 802.3**, **MBP (IEC 1158-2)**, **PROFIBUS-PA**, **FF H1** |
| **AFP (Alternate Frequency / Phase / Biphase)** | Xung hình sin đổi pha ở ranh giới bit | Không mang thông tin đồng bộ nhịp trực tiếp | **CÓ** triệt tiêu dòng một chiều → **cho phép đồng tải nguồn nuôi** | Tần số thấp, giảm nhiễu xạ, bền với nhiễu ngoài |
| **FSK (Frequency Shift Keying — Mục 2.7.5 tr.80)** | Điều chế dịch tần số tín hiệu mang hình sin (2 tần số ứng với logic 0 và 1) | **Có thể** đồng bộ nhịp (tần số bằng/bội số nhịp bus) | **CÓ** triệt tiêu dòng một chiều nhờ tính chất điều hòa hình sin → **cho phép đồng tải nguồn nuôi** | Bền với nhiễu, nhưng tần số cao nên chỉ dùng cho tốc độ truyền tương đối thấp (VD: HART) |
| **APM (Alternating Pulse Modulation — AS-i, tr.208–210)** | Kết hợp mã Manchester + biến đổi xung hình sin đổi dấu xen kẽ | **Tốt** | **CÓ** triệt tiêu dòng một chiều → **cho phép đồng tải nguồn nuôi 24–30V DC** | Giảm nhiễu xạ mạnh trên cáp dẹt 2 dây không bọc chống nhiễu của **AS-i** |

---

## 6. Bảng tổng hợp 5 phương pháp Truy nhập bus (Mục 2.5 tr.54–66)

| Phương pháp | Phân loại (Tiền định vs Ngẫu nhiên) | Kiểm soát (Tập trung vs Phân tán) | Đặc điểm & Hệ thống áp dụng tiêu biểu |
| :--- | :--- | :--- | :--- |
| **Chủ/tớ (Master/Slave)** | **Tiền định** | Tập trung (1 trạm chủ) | Đơn giản, không xung đột; dùng trong Modbus, AS-i, PROFIBUS-DP (giữa Master-Slave) |
| **TDMA** | **Tiền định** | Tập trung hoặc đồng bộ | Phân chia khe thời gian cố định cho từng trạm; dùng trong hệ thống thời gian thực cứng |
| **Token Passing (Chuyển thẻ bài)** | **Tiền định** | Phân tán (Multi-Master) | Quyền truy nhập chuyển vòng qua thẻ bài; dùng giữa các Master trong PROFIBUS, Modbus Plus |
| **CSMA/CD** | **Ngẫu nhiên** (không tiền định) | Phân tán | Nghe trước khi phát + phát hiện xung đột khi phát; dùng trong Ethernet IEEE 802.3 |
| **CSMA/CA** | **Ngẫu nhiên** (phân giải ưu tiên không phá hủy) | Phân tán | Trọng tài theo từng bit ưu tiên (bit trội 0 thắng bit lặn 1); dùng trong CAN, DeviceNet |

---

## 7. Bảng tổng hợp 4 Thiết bị liên kết mạng (Mục 3.4 tr.126–131)

| Thiết bị | Lớp OSI hoạt động | Chức năng chính |
| :--- | :--- | :--- |
| **Bộ lặp (Repeater)** | Lớp 1 (Vật lý) | Khuếch đại, tái tạo tín hiệu điện/quang để mở rộng chiều dài đoạn mạng cùng chuẩn |
| **Cầu nối (Bridge) / Switch** | Lớp 2 (Liên kết dữ liệu) | Lọc và chuyển tiếp khung tin theo địa chỉ MAC, tách miền xung đột |
| **Bộ định tuyến (Router)** | Lớp 3 (Mạng) | Định tuyến, tìm đường và chuyển tiếp gói tin giữa các mạng theo địa chỉ mạng (IP) |
| **Cổng chuyển đổi (Gateway)** | Lên tới Lớp 7 (Ứng dụng) | Chuyển đổi giao thức giữa hai hệ thống mạng hoàn toàn khác chuẩn kiến trúc |

---

## 8. Tổng hợp các điểm kỹ thuật dễ nhầm lẫn (Chương 2: Bảo toàn dữ liệu & Logic tín hiệu)

- **Tỉ lệ lỗi bit $p$ và trường hợp xấu nhất (Mục 2.6.1 tr.67–68):** Với kênh truyền nhị phân đối xứng, **trường hợp xấu nhất xảy ra khi $p = 0{,}5$** (xác suất nhận đúng bằng nhận sai 50/50, không còn thông tin hữu ích nào). Ngược lại, nếu $p = 1$ thì mọi bit chỉ bị đảo ngược hoàn toàn nên bên thu vẫn khôi phục lại 100% dữ liệu gốc bằng cách đảo bit!
- **Logic âm của chuẩn RS-232 (Mục 2.8.2 tr.86, Hình 2.35):**
  - Điện áp từ **+3V đến +15V** ứng với **giá trị logic 0** (SPACE).
  - Điện áp từ **-15V đến -3V** ứng với **giá trị logic 1** (MARK).
  - Vùng từ **-3V đến +3V** là vùng không xác định (vùng quá độ).
  - RS-232 chỉ hỗ trợ truyền **điểm-điểm (1 phát – 1 thu)**, không đối xứng so với đất, full-duplex tối thiểu 3 dây (TxD, RxD, GND).
