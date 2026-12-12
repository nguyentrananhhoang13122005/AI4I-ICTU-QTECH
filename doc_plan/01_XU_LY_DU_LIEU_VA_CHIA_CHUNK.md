# 01 — QUY TRÌNH XỬ LÝ DỮ LIỆU 271 TRANG (ELT QUALITY GATE & COMPILED KB)

> **Nguyên tắc vàng của RAG:** *"Garbage In, Garbage Out"* — nếu đọc PDF scan sai ký hiệu điện học hay làm vỡ bảng thông số thì LLM giỏi đến mấy cũng trả lời sai. Tài liệu này giải thích từng bước xử lý dữ liệu của đội, **tại sao phải làm vậy** và **giá trị thực tế mang lại**.

---

## 1. Thách thức của dữ liệu gốc (`Data-AI4I-Hackathon.pdf`)

File giáo trình BTC cung cấp có **4 cái bẫy dữ liệu rất khó chịu**:
1. **100% là bản scan dạng ảnh (271 trang):** Không thể copy/paste text bằng `PyPDF2` hay `pdfplumber` thông thường; bắt buộc phải chạy OCR bằng mô hình thị giác trên GPU.
2. **Độ lệch số trang (`Trang PDF = Trang sách + 15`):** Ví dụ trang 86 trong sách (RS-232) thực chất là trang 101 của file PDF. Nếu không quy đổi chuẩn, việc đối chiếu trang sách và kiểm lỗi sẽ rất rối.
3. **Nhiều bảng thông số và công thức toán học nhạy cảm:** Chỉ cần OCR đọc nhầm `120 Ω` thành `120 2`, hay `10^-6` thành `10 6`, hay thiếu biến `l` trong công thức $T_s = \frac{l}{k \cdot c}$ là toàn bộ câu hỏi tính toán và tra bảng sẽ sai sạch!
4. **Nhiều chuẩn công nghiệp có tên và thông số dễ nhầm lẫn nhau:** VD: `PROFIBUS-DP` (12 Mbit/s, RS-485) vs `PROFIBUS-PA` (31,25 kbit/s, MBP); `RS-422` (1 phát – 10 thu) vs `RS-485` (32 tải); `10BASE2` vs `10BASE5` vs `10BASE-T`. Nếu chia đoạn ngây thơ theo số ký tự, 1 đoạn text đứng trơ trọi sẽ mất ngữ cảnh không biết đang nói về chuẩn nào!

---

## 2. Năm bước xử lý dữ liệu (Data Pipeline)

```mermaid
flowchart TD
    P1["1. PDF Scan 271 trang"] --> P2["2. Số hóa Marker-PDF\n(--force_ocr --paginate_output)"]
    P2 --> P3["3. Quality Gate Audit\n(src/ingest/quality_gate.py)"]
    P3 --> P4["4. Làm sạch & Vá 8 trang trọng yếu\n(src/ingest/clean_and_patch.py)"]
    P4 --> P5["5. Bổ sung Compiled KB v2\n(data/compiled/bus_comparison_and_formulas.md)"]
    P5 --> P6["6. Chia Chunk Cha-Con + Tiền tố 3 cấp\n(src/ingest/chunker.py)"]
    P6 --> P7["Kết quả: 276 trang cha / 1.070 đoạn con sạch"]
```

### Bước 1: Số hóa PDF bằng `marker-pdf` (`notebooks/01_digitize_pdf_colab.ipynb`)
- **Chúng ta đã làm gì:** Chạy `marker_single Data-AI4I-Hackathon.pdf --force_ocr --paginate_output` trên Google Colab T4 GPU.
- **Tại sao chọn `marker-pdf` (và bỏ `MinerU 3.x`):** Ban đầu thử `MinerU 3.x` nhưng bản CLI mới khóa local parse-server (`Local parse-server is disabled`). `marker-pdf` chạy 100% cục bộ trên T4, giữ nguyên cấu trúc bảng Markdown và chèn dấu phân trang `{page_id}---` chính xác cho từng trang.
- **Mang lại gì:** Trích xuất đủ **271/271 trang**, **546.134 ký tự**, **948 dòng bảng Markdown**, không bỏ sót trang nào.

### Bước 2: Kiểm duyệt tự động bằng Quality Gate (`src/ingest/quality_gate.py`)
- **Chúng ta đã làm gì:** Viết script tự động quét toàn bộ 271 trang sau OCR để kiểm tra: số trang trống/ít chữ, sự hiện diện của **23/23 bảng biểu chính**, **37/37 thuật ngữ kỹ thuật cốt lõi** (PROFIBUS, CAN, Modbus, INTERBUS, AS-i, Foundation Fieldbus, RS-232/422/485, MBP, OPC, IEC 61131-5...), và xuất báo cáo `data/ocr_raw/quality_report.json`.
- **Tại sao phải làm:** Không bao giờ tin mù kết quả OCR. Quality Gate giúp phát hiện chính xác các trang bị lỗi công thức/ký hiệu để sửa có trọng tâm thay vì mò thủ công 271 trang.

### Bước 3: Làm sạch Unicode & Vá Ground-Truth 8 trang trọng yếu (`src/ingest/clean_and_patch.py`)
- **Chúng ta đã làm gì:**
  1. Chuẩn hóa **Unicode NFC** cho toàn bộ văn bản tiếng Việt *(tránh lỗi chữ `ô`, `ệ`, `ư` bị tách dấu NFD làm BM25 tìm không ra từ khóa)*.
  2. Xóa rác đầu/chân trang, sửa các lỗi chính tả OCR tiếng Việt lặp lại (`Báng → Bảng`, `glải → giải`, `glao → giao`, `tín hiệu`...).
  3. **Đối chiếu trực tiếp ảnh gốc PDF và vá ground-truth 8 trang công thức/bảng bị lỗi ký hiệu** (`PDF tr.34, 83, 84, 102, 105, 106, 245, 262`): sửa `T_s = l/(k*c)`, sửa ký hiệu `Ω` bị nhận nhầm thành `2`/`12`/`n` trong bảng RS-232/422/485, sửa `10^-6` bị nhận nhầm thành `10 6`.
- **Kết quả:** Tạo ra `data/cleaned/pages_clean.json` và `data/cleaned/book_clean.md` (**534.572 ký tự sạch**).

### Bước 4: Biên soạn Tri thức Tổng hợp — Compiled KB v2 (`data/compiled/bus_comparison_and_formulas.md`)
- **Chúng ta đã làm gì:** Biên soạn 1 tài liệu tổng hợp có cấu trúc **100% trích xuất từ nội dung giáo trình** (không thêm kiến thức ngoài sách), gồm **8 phần cốt lõi**:
  1. Bảng so sánh toàn diện **8 hệ thống bus Chương 4** (PROFIBUS, CAN, DeviceNet, Modbus, INTERBUS, AS-i, Foundation Fieldbus, Ethernet).
  2. Bảng so sánh kỹ thuật truyền dẫn **RS-232 / RS-422 / RS-485 / MBP (IEC 1158-2)**.
  3. **4 phương pháp chặn đầu cuối** (Termination) cho RS-485/422.
  4. **12 nhóm công thức tính toán định lượng** toàn giáo trình (kèm đơn vị và số trang gốc).
  5. Bảng so sánh **6 phương pháp mã hóa bit** (Mục 2.7: NRZ, RZ, Manchester-II, AFP, FSK, APM — cột đồng bộ nhịp & triệt tiêu dòng một chiều).
  6. Bảng so sánh **5 phương pháp truy nhập bus** (Mục 2.5: Master/Slave, TDMA, Token Passing, CSMA/CD, CSMA/CA).
  7. Bảng so sánh **4 thiết bị liên kết mạng** (Mục 3.4: Repeater, Bridge/Switch, Router, Gateway theo lớp OSI).
  8. Các điểm kỹ thuật dễ nhầm lẫn Chương 2 (logic âm RS-232 `+3V..+15V = logic 0`, tỉ lệ lỗi bit xấu nhất $p = 0{,}5$).
- **Tại sao bước này CỰC KỲ ĐÁNG GIÁ:** Nhiều câu hỏi trắc nghiệm (đặc biệt dạng *chọn nhiều đáp án* hay *so sánh*) hỏi rải rác qua 4–5 trang cách xa nhau (VD: Q20 hỏi cùng lúc NRZ trang 78, Manchester trang 79, FSK trang 80, APM trang 209). Khi có Compiled KB v2, chỉ cần 1 chunk tổng hợp đã gom đủ thông tin đối chiếu chuẩn xác!
- **Hiệu quả đo được thực tế:** Sau khi bổ sung Phần 5–8 vào Compiled KB v2:
  - **Retrieval Hit@1:** `76.7%` → **`80.0%`**
  - **Retrieval Hit@3:** `93.3%` → **`96.7%`**
  - **Retrieval Hit@5:** `96.7%` → **`100.0% (30/30)`**
  - **MRR@10:** `0.8617` → **`0.8917`**

### Bước 5: Chia Chunk Phân cấp Cha–Con & Bảo toàn Bảng (`src/ingest/chunker.py`)
- **Chúng ta đã làm gì:**
  1. **Parent–Child Chunking:** Mỗi trang sách đầy đủ là 1 **Parent (`parents.json`, 276 trang cha)**; mỗi trang được cắt nhỏ thành các **Child (`chunks.jsonl`, 1.070 đoạn con, TB 718 ký tự)** để tìm kiếm thật chính xác. Khi tìm thấy đoạn con Top-1/Top-2, hệ thống bung toàn bộ trang cha ra cho LLM đọc đầy đủ ngữ cảnh xung quanh.
  2. **Table-Aware:** Không bao giờ cắt ngang giữa chừng 1 bảng Markdown — mỗi bảng được giữ nguyên cấu trúc hàng/cột kèm dòng tiêu đề (header).
  3. **Contextual Prefix 3 cấp:** Gắn tự động tiêu đề vào đầu MỌI đoạn con, ví dụ:
     `[Chương 4: Các hệ thống bus tiêu biểu > 4.1 PROFIBUS | Chuẩn: PROFIBUS-PA | Trang sách: 157 (PDF 172)]`
- **Mang lại gì:** Triệt tiêu hoàn toàn lỗi nhầm lẫn giữa các chuẩn giống nhau khi đoạn văn không lặp lại tên chuẩn ở giữa trang, giúp cả BM25 lẫn Dense Embedding bắt đúng chuẩn ngay lập tức!
