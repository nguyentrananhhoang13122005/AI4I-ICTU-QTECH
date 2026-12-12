# DÀN Ý CHI TIẾT BỘ SLIDE THUYẾT TRÌNH (`slide.pdf`) — ĐỘI ICTU.QTECH

> **Mục tiêu:** 12 slide cô đọng, hiện đại, dễ trình bày trong 5–7 phút và tạo ấn tượng mạnh với Ban Giám khảo (ăn trọn **10% Báo cáo Kỹ thuật**, **5% Tuân thủ** và 2 giải phụ **RAG sáng tạo nhất** / **RAG hiệu năng tốt nhất**). Cả đội chỉ cần đổ nội dung từng slide vào PowerPoint / Canva rồi xuất ra **`slide.pdf`**!

---

### Slide 1 — Trang bìa
- **Tiêu đề lớn:** **ICTU.QTech — Trợ lý Kỹ thuật Công nghiệp 100% Offline**
- **Phụ đề:** Multimodal Figure-Indexed Hybrid RAG + Python Calculator Sandbox + RAFT QLoRA + Screen-Capture OCR *(Tổng toàn bộ pipeline suy luận = **5.16B ≤ 7.0B**)*
- **Thông tin đội:** Trường ĐH Công nghệ Thông tin và Truyền thông — ĐH Thái Nguyên | Port triển khai: **`9014`** | Docker Hub: **`hoang30`** | GitHub: `AI4I-ICTU-QTECH` | AI4Industry Challenge 2026.

### Slide 2 — Bối cảnh bài toán & 5 Thách thức kỹ thuật thực chiến
- **Bài toán:** Trả lời 4 dạng câu trắc nghiệm (`Single`, `Math`, `Multi-select`, `True/False`) từ **271 trang PDF scan** (*Giáo trình Mạng truyền thông công nghiệp* — PGS.TS. Hoàng Minh Sơn), **100% Offline**, **TỔNG toàn bộ pipeline suy luận ≤ 7.0B**, **≤ 90 giây/câu** (tính cả thời gian nhập câu hỏi từ Google Meet, đội **giơ tay trước** được trả lời trước!).
- **5 thách thức thực tế:**
  1. **Giới hạn tổng tham số ≤ 7.0B:** Nếu dùng LLM 7B + Embedding + Reranker → tổng `~8.75B` (vi phạm quy định tổng pipeline!).
  2. **125 Hình vẽ/Sơ đồ & bảng biểu scan:** OCR văn bản bỏ sót chân giắc DB-9, mạch chặn RC, khung bit AS-i/CAN, đồ thị.
  3. **Nhiều chuẩn dễ nhầm & Context-Memory Conflict:** LLM hay dùng ký ức cũ đè lên giáo trình (VD: logic âm RS-232 `+3V..+15V = logic 0`) hoặc nhầm `PROFIBUS-DP/PA`, `RS-422/485`.
  4. **Câu Toán & Chọn nhiều đáp án (`multi`):** LLM nhỏ hay tính nhẩm sai công thức/CRC và bỏ sót ý ở câu chọn nhiều.
  5. **Áp lực tốc độ giơ tay trên Google Meet:** Câu hỏi chiếu trên Meet không copy-paste được, gõ tay tốn 25–35 giây.

### Slide 3 — Kiến trúc tổng thể hệ thống (Tổng pipeline = `5.16B ≤ 7.0B`)
- Chèn sơ đồ Mermaid từ Mục 3 [TECHNICAL_REPORT.md](file:///c:/Users/ADMIN/Desktop/hackathon/TECHNICAL_REPORT.md) + bảng kiểm toán tham số:
  - **Giai đoạn 1 (Offline Preprocessing — không tính vào 7B):** PDF 271 trang → `marker-pdf` → Quality Gate & vá 8 trang → Compiled KB v2 + **125 Hình vẽ VLM (`Qwen2.5-VL-7B`)** → **1.185 chunks** (BM25 + FAISS) + Chỉ mục SIFT 115 trang hình.
  - **Giai đoạn 2 (Offline Runtime — Tổng `5.16B ≤ 7.0B`):**
    - `Tesseract OCR (vie+eng)`: **`0.002B`** (CPU, 0 VRAM, ~0.25s — dán ảnh chụp Meet `Ctrl+V`)
    - `OpenCV SIFT Visual Matcher`: **`0.000B`** (CPU, 0 VRAM, ~0.47s — khớp hình vẽ cắt màn hình)
    - `Vietnamese_Embedding` + `Vietnamese_Reranker`: **`0.568B + 0.568B`**
    - `Qwen3-4B-Instruct-2507 (Non-Thinking) + RAFT QLoRA (r=16)`: **`4.022B`** (`vLLM bfloat16`)
    - `AST Python Calculator Sandbox`: **`0.000B`** (13 hàm công thức chuẩn)
    - **Tổng cộng: `5.16B ≤ 7.0B` (dư an toàn `1.84B`)!**

### Slide 4 — Đột phá Dữ liệu #1: ELT Quality Gate & Compiled KB v2
- **Số hóa & Kiểm duyệt:** `marker-pdf` trích xuất **271/271 trang** (546k ký tự, 948 dòng bảng, 23/23 bảng biểu, 37/37 thuật ngữ khóa) → chuẩn hóa Unicode NFC + vá ground-truth 8 trang công thức/bảng lỗi OCR.
- **Contextual Parent–Child & Table-Aware Chunking:** Bảo toàn nguyên vẹn bảng Markdown, gắn tiền tố 3 cấp `[Chương > Mục > Chuẩn | Trang]`.
- **Compiled KB v2:** 8 bảng tổng hợp liên chương (8 chuẩn bus Ch.4, 12 nhóm công thức, 6 mã hóa bit Mục 2.7, 5 truy nhập bus, 4 thiết bị mạng Ch.3, điểm dễ nhầm lẫn).

### Slide 5 — Đột phá Dữ liệu #2: Số hóa 125 Hình vẽ VLM & Nhận diện ảnh `Ctrl+V`
- **Số hóa 125 Hình vẽ:** Dùng `Qwen2.5-VL-7B-Instruct` (tiền xử lý) trích xuất mô tả kỹ thuật có cấu trúc trên 115 trang chứa hình → Quality Audit → bảo vệ chunk `figure` không bị Parent Expansion ghi đè → nâng chỉ mục lên **1.185 chunks**.
  - **Hiệu quả Retrieval đo trực tiếp (chưa cần Reranker):** **Hit@1** `76.7% → 86.7% (+10.0%)`, **Hit@5** `96.7% → 100.0%`, **MRR@10** `0.8617 → 0.9250`!
- **Nhận diện ảnh cắt trực tiếp (`Ctrl+V` chế độ Khớp hình):** **OpenCV SIFT + RANSAC Similarity** (`0B`, 0 VRAM, 20.9 MB) nhận diện hình vẽ cắt ra từ màn hình về đúng `Hình X.Y — Trang sách Z` trong **0.47s CPU** — kiểm chứng **`20/20 (100.0%)`**.

### Slide 6 — Đột phá Tốc độ Thực chiến: Screen-Capture OCR 100% Offline (`110/110 = 100%`)
- **Giải bài toán Google Meet không copy-paste được:** Khi BTC chiếu câu hỏi, thành viên chỉ cần `Win+Shift+S` → `Ctrl+V` vào Web UI → **Tesseract LSTM (`vie+eng`, `0.002B`, 0 VRAM)** tự động đảo màu Dark Mode, phóng to nội suy bicubic, làm sạch ký hiệu kỹ thuật (`µs`, `ε`, `l=`), tách chuẩn **slide 2 cột ngang** (`A. ... B. ...`) và sửa biến thể đầu mục (`©)`, `€)`, `Cc.`).
- **Kiểm chứng Stress-Test trên 110 ảnh giả lập Google Meet** (50 câu đợt 1 + 60 câu mới hoàn toàn, 6 kiểu slide khó: trắng, xám JPEG, Dark Mode, 720p mờ, 2 cột ngang, ảnh nghiêng 1.1°):
  - **Tách đúng đủ đáp án (4/4 hoặc 2/2):** **`110/110 (100.0%)`**
  - **Router nhận đúng dạng câu hỏi:** **`110/110 (100.0%)`**
  - **Bảo toàn chính xác chữ số câu Toán:** **`18/18 (100.0%)`** *(0 sai chữ số)*
  - **Tốc độ xử lý:** **~0.25 giây/ảnh** (tiết kiệm 25–30s gõ tay để **giơ tay sớm nhất**!).

### Slide 7 — Truy xuất Lai, AST Python Calculator & RAFT QLoRA (`Qwen3-4B`)
- **Option-Aware Hybrid Search:** BM25 (`pyvi` + regex giữ mã `RS-485`, `10BASE-T`, `IEC 1158-2`) + FAISS (`Vietnamese_Embedding`) + RRF ($k=60$) + `Vietnamese_Reranker` + *Lost-in-the-Middle Reordering*.
- **AST-Restricted Python Calculator Sandbox (`0B`):** Chặn `import`, `while`, OS/file/mạng; tích hợp **13 hàm công thức giáo trình** (`calc_ts`, `calc_csmacd_min_bits`, `calc_crc`, `calc_nyquist`, `calc_shannon`, `calc_asi_cycle_ms`, `calc_mtbf`...) + Fallback đối chiếu kết quả số `_match_numeric_option()`.
- **RAFT QLoRA trên `Qwen3-4B-Instruct-2507` (Non-Thinking):** 210 mẫu sạch (0% rò rỉ), cân bằng 50/50 Đúng/Sai, xáo trộn 50% `<doc>`, **Assistant-Only Loss Masking** (`labels = -100`), `r=16, alpha=32, dropout=0.1` → adapter gọn **118 MB**, giúp mô hình 4B **vượt cả 7B**!

### Slide 8 — Thực nghiệm Ablation 9 vòng (Khoa học & Minh bạch)
- Tóm tắt hành trình tiến hóa từ Baseline `83.3%` → `Qwen2.5-7B + RAFT` (`95.3%`, nhưng tổng `8.75B` vi phạm luật 7B!) → **`Qwen3-4B-Instruct-2507 + RAFT QLoRA` (`96.25%`, tổng `5.16B ≤ 7.0B`)**.
- Chỉ rõ các thử nghiệm thất bại và quyết định loại bỏ có kiểm chứng (`per_option_boost` tụt 76.7%, Zero-shot Option-Wise tụt 76.7%, `Qwen3-4B` Thinking mode vượt 90s, `repetition_penalty=1.08` làm tụt Math từ 26/30 xuống 22/30 → rollback ngay).

### Slide 9 — Kiểm chứng Tổng lực LIVE trên 160 câu (100% Offline, 0% Rò rỉ)
- **Kết quả đo thực tế trên GPU (`votes=1`, đã kiểm toán rò rỉ `0/160` bằng `audit_qwen3_4b_forensic.py`):**
  - **10 câu Sample chính thức của BTC (đã đảo A/B/C/D):** **`10/10 (100.0%)`**
  - **30 câu Golden Set:** **`30/30 (100.0%)`** *(vượt cả `Qwen2.5-7B` `29/30`!)*
  - **120 câu Blind Test độc lập (30 câu × 4 dạng):** **`114/120 (95.0%)`**
  - **TỔNG 160 CÂU LIVE 100% OFFLINE:** **`154/160 (96.25%)`**
    - **Single-choice:** **47/47 (100.0%)** *(gồm toàn bộ câu Hình vẽ & Phủ định)*
    - **True / False:** **36/36 (100.0%)**
    - **Math (Python Sandbox + Numeric Fallback):** **37/39 (94.9%)**
    - **Multi-select:** **34/38 (89.5%)**
  - **Tốc độ dự kiến trên Server BTC (L40 48GB / A30 24GB):** **~1.5–2.5 giây/câu** (`vLLM bfloat16 + prefix caching`, chiếm ~8 GB VRAM).

### Slide 10 — Triển khai 100% Offline trên Server GPU BTC (`Port 9014`)
- **Kiến trúc 2 Container tự khép kín (`docker compose up -d` 1 lệnh duy nhất):**
  1. `hoang30/ictu-qtech-vllm:2026`: `vLLM` + `Qwen3-4B-Instruct-2507` (`bfloat16`, `--enable-prefix-caching`) + adapter `qwen3_4b_2507_raft_lora` đóng gói sẵn trong image.
  2. `hoang30/ictu-qtech-rag:2026`: Chỉ mục **1.185 chunks** + `Vietnamese_Embedding` + `Vietnamese_Reranker` + `OpenCV SIFT` + `Tesseract OCR` + `AST Python Sandbox` + Web UI Port **`9014`** (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`).
- **Kiểm chứng `--network none`:** Pass 100% Calculator (8/8), Retrieval (30/30 Hit@5=100%), Visual SIFT (20/20), Screen OCR (110/110), Web UI E2E (7/7).

### Slide 11 — Demo Giao diện Web UI `ICTU.QTech` (Port 9014)
- Chèn ảnh chụp màn hình Web UI `GET /`:
  - **Dán ảnh `Ctrl+V` 2 chế độ:** `📝 OCR đọc chữ câu hỏi Meet` (~0.25s, tự điền Quick-Paste để kiểm tra nhanh 1–2s rồi `Ctrl+Enter`) & `🔍 Khớp hình vẽ trong sách` (SIFT ~0.47s).
  - Tự ẩn ô C/D khi ở chế độ Đúng/Sai, tự ánh xạ `Đúng/Sai → A/B`.
  - Hiển thị to rõ **Đáp án chốt**, **Thời gian (s)**, **Trang sách truy xuất**, **Kết quả Python Calculator**, **Suy luận `<thinking>`** và khung mở rộng **📖 Xem trích đoạn giáo trình gốc**.

### Slide 12 — Tổng kết & Cam kết tuân thủ
- **5 điểm khác biệt của ICTU.QTech:**
  1. **Tuân thủ tuyệt đối `5.16B ≤ 7.0B`** (tính gộp toàn bộ LLM + Embedding + Reranker + OCR + SIFT) & **100% Offline**.
  2. **Đa phương thức từ sách gốc:** 125 Hình vẽ VLM (`Hit@1 = 86.7%`) + Nhận diện ảnh cắt SIFT (`20/20 = 100%`).
  3. **Tốc độ giơ tay vô đối:** Screen-Capture OCR (`110/110 = 100%`, 0.25s) + `Qwen3-4B` Non-Thinking (`~2s` trên L40/A30).
  4. **Độ chính xác dẫn đầu đã kiểm chứng LIVE:** **`154/160 (96.25%)`**, **`10/10` BTC Sample**, **`30/30` Golden Set**.
  5. **Sẵn sàng triển khai 1 chạm:** Public Docker Hub `hoang30/ictu-qtech-{vllm,rag}:2026` + GitHub `AI4I-ICTU-QTECH`, Port `9014`.
- **Lời cảm ơn & Q&A.**
