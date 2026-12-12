# 01 — QUY TRÌNH XỬ LÝ DỮ LIỆU 271 TRANG & 125 HÌNH VẼ VLM (ELT QUALITY GATE)

> **Nguyên tắc vàng của RAG:** *"Garbage In, Garbage Out"* — nếu đọc PDF scan sai ký hiệu điện học, vỡ bảng thông số hay bỏ sót 125 sơ đồ hình vẽ thì LLM giỏi đến mấy cũng trả lời sai. Tài liệu này giải thích 6 bước tiền xử lý dữ liệu của đội `ICTU.QTech` *(làm 1 lần trước khi thi — **không tính** vào giới hạn 7.0B lúc inference)*.

---

## 1. Thách thức của dữ liệu gốc (`Data-AI4I-Hackathon.pdf`)

1. **100% là bản scan dạng ảnh (271 trang):** Không thể copy/paste text bằng `PyPDF2` hay `pdfplumber`; bắt buộc OCR bằng mô hình thị giác trên GPU.
2. **Độ lệch số trang (`Trang PDF = Trang sách + 15`):** Ví dụ trang 86 trong sách (RS-232) là trang 101 của file PDF.
3. **Bảng thông số & công thức nhạy cảm:** OCR dễ nhầm `120 Ω` → `120 2`, `10^-6` → `10 6`, thiếu biến trong $T_s = \frac{l}{k \cdot c}$.
4. **125 Hình vẽ/Sơ đồ kỹ thuật quan trọng:** Giắc DB-9 (chân 1–9), mạch chặn RC RS-485, khung bức điện AS-i/CAN/Ethernet, đồ thị chiết suất cáp quang, kiến trúc OPC — OCR văn bản thông thường **bỏ sót hoàn toàn** nội dung bên trong hình!
5. **Nhiều chuẩn công nghiệp dễ nhầm lẫn:** `PROFIBUS-DP` vs `PA`, `RS-422` vs `RS-485`, `10BASE2` vs `10BASE5` vs `10BASE-T`.

---

## 2. Sáu bước xử lý dữ liệu (Offline Data & Multimodal Indexing Pipeline)

```mermaid
flowchart TD
    P1["1. PDF Scan 271 trang"] --> P2["2. OCR văn bản Marker-PDF\n(--force_ocr --paginate_output)"]
    P2 --> P3["3. Quality Gate Audit\n(src/ingest/quality_gate.py)"]
    P3 --> P4["4. Làm sạch NFC & Vá 8 trang trọng yếu\n(src/ingest/clean_and_patch.py)"]
    P4 --> P5["5. Compiled KB v2 (8 bảng tổng hợp)\n+ VLM số hóa 125 Hình vẽ (Qwen2.5-VL-7B)"]
    P5 --> P6["6. Chia Chunk Cha-Con + Tiền tố 3 cấp\n+ Chỉ mục OpenCV SIFT 115 trang hình"]
    P6 --> P7["Kết quả: 276 trang cha / 1.185 đoạn con sạch\n+ visual_figures.pkl (20.9 MB)"]
```

### Bước 1: Số hóa văn bản PDF bằng `marker-pdf` (`notebooks/01_digitize_pdf_colab.ipynb`)
- Chạy `marker_single Data-AI4I-Hackathon.pdf --force_ocr --paginate_output` trên GPU T4, giữ nguyên cấu trúc bảng Markdown và chèn dấu phân trang `{page_id}---`.
- **Kết quả:** Trích xuất đủ **271/271 trang**, **546.134 ký tự**, **948 dòng bảng Markdown**, không bỏ sót trang nào.

### Bước 2: Kiểm duyệt tự động bằng Quality Gate (`src/ingest/quality_gate.py`)
- Quét tự động 271 trang sau OCR để xác minh sự hiện diện của **23/23 bảng biểu chính**, **37/37 thuật ngữ kỹ thuật cốt lõi** (PROFIBUS, CAN, Modbus, INTERBUS, AS-i, Foundation Fieldbus, RS-232/422/485, MBP, OPC, IEC 61131-5...), xuất `data/ocr_raw/quality_report.json`.

### Bước 3: Làm sạch Unicode NFC & Vá Ground-Truth 8 trang trọng yếu (`src/ingest/clean_and_patch.py`)
- Chuẩn hóa **Unicode NFC** (tránh lỗi tách dấu NFD làm BM25 tìm trượt từ khóa tiếng Việt).
- Xóa rác đầu/chân trang, sửa lỗi chính tả OCR lặp lại.
- Đối chiếu trực tiếp ảnh gốc PDF và vá ground-truth **8 trang công thức/bảng lỗi ký hiệu** (`PDF tr.34, 83, 84, 102, 105, 106, 245, 262`) → `data/cleaned/pages_clean.json` (**534.572 ký tự sạch**).

### Bước 4: Biên soạn Compiled KB v2 (`data/compiled/bus_comparison_and_formulas.md`)
- 100% trích xuất từ giáo trình (không thêm kiến thức ngoài sách), gồm **8 bảng tổng hợp liên chương**:
  1. So sánh 8 hệ thống bus Chương 4 (PROFIBUS, CAN, DeviceNet, Modbus, INTERBUS, AS-i, Foundation Fieldbus, Ethernet).
  2. So sánh kỹ thuật truyền dẫn RS-232 / RS-422 / RS-485 / MBP (IEC 1158-2).
  3. 4 phương pháp chặn đầu cuối (Termination) RS-485/422.
  4. 12 nhóm công thức tính toán định lượng kèm đơn vị & trang gốc.
  5. 6 phương pháp mã hóa bit (Mục 2.7: NRZ, RZ, Manchester-II, AFP, FSK, APM).
  6. 5 phương pháp truy nhập bus (Mục 2.5: Master/Slave, TDMA, Token Passing, CSMA/CD, CSMA/CA).
  7. 4 thiết bị liên kết mạng (Mục 3.4: Repeater, Bridge/Switch, Router, Gateway).
  8. Các điểm dễ nhầm lẫn Chương 2 (logic âm RS-232 `+3V..+15V = logic 0`, tỉ lệ lỗi bit xấu nhất $p = 0{,}5$).

### Bước 5: Đột phá Đa phương thức — Số hóa toàn bộ 125 Hình vẽ bằng VLM (`data/compiled/figures_catalog.md`)
- Dùng `Qwen2.5-VL-7B-Instruct` *(chỉ chạy lúc tiền xử lý offline, **KHÔNG có trong runtime**)* đọc và mô tả kỹ thuật có cấu trúc toàn bộ **125 Hình vẽ/Sơ đồ trên 115 trang chứa hình** (tên hình, các khối/chân tín hiệu, mũi tên luồng dữ liệu, thông số số học trong hình).
- Kiểm duyệt & vá ground-truth cho các hình trọng điểm (`Hình 2.36` DB-9, `Hình 2.45` Termination, `Hình 3.7` cáp quang, `Hình 5.2` OPC...), sau đó **bảo vệ các chunk loại `figure` không bị Parent Expansion ghi đè** khi định dạng `<context>`.
- **Đồng thời xây chỉ mục khớp hình ảnh trực tiếp (`data/index/visual_figures.pkl`, 20.9 MB):** Trích xuất đặc trưng **OpenCV SIFT** (`0B` tham số neural, 0 VRAM) cho toàn bộ 115 trang chứa hình, cho phép thí sinh `Ctrl+V` ảnh cắt màn hình lên Web UI để tìm đúng `Hình X.Y — Trang sách Z` trong **0.47s CPU** (đã kiểm chứng **`20/20 = 100.0%`** trên ảnh cắt JPEG!).

### Bước 6: Chia Chunk Cha–Con, Bảo toàn Bảng & Tiền tố 3 cấp (`src/ingest/chunker.py`)
- **276 Parent (`parents.json`) / 1.185 Child (`chunks.jsonl`)** gồm văn bản sạch + Compiled KB v2 + 125 Hình vẽ VLM.
- **Table-Aware:** Không bao giờ cắt ngang giữa chừng bảng Markdown.
- **Contextual Prefix 3 cấp** vào đầu mọi chunk: `[Chương 4: Các hệ thống bus tiêu biểu > 4.1 PROFIBUS | Chuẩn: PROFIBUS-PA | Trang sách: 157 (PDF 172)]`.

---

## 3. Hiệu quả đo được trực tiếp trên Retrieval (chưa cần Reranker)

| Phiên bản Chỉ mục | Số chunks | Hit@1 | Hit@3 | Hit@5 | MRR@10 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Raw OCR + Chunk cơ bản | 1.058 | 76.7% | 93.3% | 96.7% | 0.8617 |
| + Compiled KB v2 (8 bảng tổng hợp) | 1.070 | 80.0% | 96.7% | **100.0%** | 0.8917 |
| **+ 125 Hình vẽ VLM (Bản chốt cuối)** | **1.185** | **86.7% (+10.0%)** | **96.7%** | **100.0%** | **0.9250** |
