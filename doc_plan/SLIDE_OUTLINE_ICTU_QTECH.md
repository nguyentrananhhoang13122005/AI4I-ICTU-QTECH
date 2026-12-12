# DÀN Ý CHI TIẾT BỘ SLIDE THUYẾT TRÌNH (`slide.pdf`) — ĐỘI ICTU.QTECH

> **Mục tiêu:** 12 slide cô đọng, hiện đại, dễ trình bày trong 5–7 phút và tạo ấn tượng mạnh với Ban Giám khảo (đặc biệt ăn điểm **10% Báo cáo Kỹ thuật** và 2 giải phụ **RAG sáng tạo nhất** / **RAG hiệu năng tốt nhất**). Cả đội chỉ cần đổ nội dung từng slide vào PowerPoint / Canva rồi xuất ra **`slide.pdf`**!

---

### Slide 1 — Trang bìa
- **Tiêu đề lớn:** **ICTU.QTech — Trợ lý Kỹ thuật Công nghiệp 100% Offline**
- **Phụ đề:** Multimodal Figure-Indexed Hybrid RAG + Python Calculator Sandbox + RAFT QLoRA (LLM ≤ 7B)
- **Thông tin đội:** Trường ĐH Công nghệ Thông tin và Truyền thông — ĐH Thái Nguyên | Port triển khai: `9014` | Đại diện: Lưu Thế Hà *(điền đủ danh sách 3–5 thành viên + Giảng viên cố vấn)* | AI4Industry Challenge 2026.

### Slide 2 — Bối cảnh bài toán & 4 Thách thức kỹ thuật
- **Bài toán:** Trả lời 4 dạng câu trắc nghiệm (`Single`, `Math`, `Multi-select`, `True/False`) từ **271 trang PDF scan** (*Giáo trình Mạng truyền thông công nghiệp* — Hoàng Minh Sơn), **100% Offline**, **LLM ≤ 7B**, **≤ 90 giây/câu**.
- **4 thách thức thực tế:**
  1. Bản scan ảnh nhiều bảng biểu, ký hiệu điện học (`Ω`, `10^-6`) và **125 Hình vẽ/Sơ đồ kỹ thuật** (giắc DB-9, khung bức điện, đồ thị).
  2. Nhiều chuẩn dễ nhầm (`PROFIBUS-DP` vs `PA`, `RS-422` vs `RS-485`, `10BASE-T` vs `10BASE2`).
  3. LLM ≤ 7B hay tính nhẩm sai công thức/CRC và bị ký ức cũ đè lên sách (*Context-Memory Conflict*, VD: logic âm RS-232 `+3V..+15V = logic 0`).
  4. Câu chọn nhiều đáp án (`multi`) hay bỏ sót ý.

### Slide 3 — Kiến trúc tổng thể hệ thống (Chèn sơ đồ Mermaid)
- Chèn hình ảnh sơ đồ từ Mục 3 của [TECHNICAL_REPORT.md](file:///c:/Users/ADMIN/Desktop/hackathon/TECHNICAL_REPORT.md) (render PNG sắc nét từ `mermaid.live`):
  - **Giai đoạn 1 (Offline Data & Indexing):** PDF 271 trang → `marker-pdf` → Quality Gate & vá 8 trang → Compiled KB v2 + **125 Hình vẽ VLM** → **1.185 chunks** (BM25 + FAISS).
  - **Giai đoạn 2 (Offline Runtime):** Router 4 nhánh → Option-Aware Hybrid + Cross-Encoder Reranker → `Qwen2.5-7B + RAFT QLoRA v2` (`vLLM bfloat16`) ↔ **AST Python Calculator Sandbox** → Output Guardrail.

### Slide 4 — Đột phá Dữ liệu #1: ELT Quality Gate & Compiled KB v2
- **Số hóa & Kiểm duyệt:** `marker-pdf` trích xuất **271/271 trang** (546k ký tự, 948 dòng bảng, 23/23 bảng biểu, 37/37 thuật ngữ khóa) → chuẩn hóa Unicode NFC + vá ground-truth 8 trang công thức/bảng lỗi OCR.
- **Contextual Parent–Child & Table-Aware Chunking:** Bảo toàn nguyên vẹn bảng Markdown, gắn tiền tố 3 cấp `[Chương > Mục > Chuẩn | Trang]`.
- **Compiled KB v2:** 8 bảng tổng hợp liên chương (8 chuẩn bus Ch.4, 12 nhóm công thức, 6 mã hóa bit Mục 2.7, 5 truy nhập bus, 4 thiết bị mạng Ch.3, điểm dễ nhầm lẫn).

### Slide 5 — Đột phá Dữ liệu #2: Số hóa toàn bộ 125 Hình vẽ bằng VLM
- **Vấn đề:** OCR văn bản bỏ sót chi tiết bên trong 125 sơ đồ/hình vẽ (chân 1–9 DB-9, mạch chặn RC, khung bit AS-i/CAN/Ethernet, kiến trúc OPC).
- **Giải pháp:** Dùng `Qwen2.5-VL-7B-Instruct` trích xuất mô tả kỹ thuật có cấu trúc trên 115 trang chứa hình → Quality Audit & vá ground-truth → bảo vệ chunk `figure` không bị Parent Expansion ghi đè.
- **Nhận diện ảnh cắt trực tiếp (`Ctrl+V` trên Web UI):** Tích hợp **OpenCV SIFT + RANSAC Similarity** (0 tham số neural, 0 VRAM, 20.9 MB) nhận diện ảnh cắt màn hình không cần chú thích ra đúng `Hình X.Y — Trang sách Z` trong **0.47 giây CPU** (test 5/5 = **100%**).
- **Hiệu quả đo được trực tiếp (chưa cần Reranker):**
  - **Hit@1:** `76.7%` → `80.0%` → **`86.7% (+10.0%)`**
  - **Hit@5:** `96.7%` → **`100.0%`** | **MRR@10:** `0.8617` → **`0.9250`**!

### Slide 6 — Truy xuất Lai & Máy tính Python Sandbox Cô lập
- **Option-Aware Hybrid Search:** BM25 (`pyvi` tách từ tiếng Việt + regex giữ nguyên mã `RS-485`, `10BASE-T`, `IEC 1158-2`) + FAISS (`Vietnamese_Embedding`) + RRF ($k=60$) + Cross-Encoder (`Vietnamese_Reranker`) + *Lost-in-the-Middle Reordering*.
- **AST-Restricted Python Calculator Sandbox (100% Offline):**
  - Chặn tuyệt đối `import`, OS, file I/O, mạng; hỗ trợ `print()` an toàn + `bad_zero` Sanity Guardrail.
  - Tích hợp **13 hàm công thức chuẩn** của giáo trình (`calc_ts`, `calc_csmacd_min_bits`, `calc_crc`, `calc_nyquist`, `calc_shannon`, `calc_asi_cycle_ms`, `calc_mtbf`...) → **8/8 unit test PASS**, đưa độ chính xác Toán trên 38 câu lên **92.1%**.

### Slide 7 — Huấn luyện RAFT QLoRA (Retrieval-Augmented Fine-Tuning)
- **Vì sao đã có RAG vẫn train RAFT?** RAG giúp "mở đúng trang sách" (`Hit@5 = 100%`), còn **RAFT QLoRA** dạy thí sinh 7B kỹ năng thi mở: ưu tiên `<context>` hơn ký ức cũ, luôn gọi `<python>`, duyệt đủ A/B/C/D.
- **Kỹ thuật chống Overfitting (theo chuẩn UC Berkeley RAFT):**
  - 0% rò rỉ dữ liệu với tập kiểm thử, cân bằng 50/50 Đúng/Sai, xáo trộn 50% vị trí `<doc>`.
  - **Assistant-Only Loss Masking** (`labels = -100` trên `<context>`), `r=16, alpha=32, dropout=0.1, epochs=2` (chỉ huấn luyện `0.52%` tham số, adapter gọn **155 MB**).
- **Tác động:** Single-pass (`votes=1`) tăng vọt **83.3% → 96.7% (+13.4%)** trên Golden Set, không cần `votes=3` (nhanh gấp đôi!).

### Slide 8 — Thực nghiệm Ablation 7 vòng (Khoa học & Minh bạch)
- Chèn bảng tóm tắt gọn từ Mục 6.2 [TECHNICAL_REPORT.md](file:///c:/Users/ADMIN/Desktop/hackathon/TECHNICAL_REPORT.md):
  - Chỉ rõ 3 giả thuyết thử nghiệm thất bại và bài học loại bỏ (`per_option_boost` tụt 76.7%, Zero-shot Option-Wise tụt 76.7%, `Qwen3-4B` Thinking quá 90s).
  - Khẳng định tổ hợp thắng cuộc: **`1.185 chunks (125 Hình vẽ) + RAFT QLoRA v2` (`votes=1`)**.

### Slide 9 — Kiểm chứng Tổng lực LIVE trên 160 câu (10 BTC Sample + 30 Golden + 120 Blind Test)
- **Nhấn mạnh con số "ăn tiền" nhất cả bài trình bày (`Qwen3-4B-Instruct-2507 + RAFT QLoRA`, Tổng toàn bộ pipeline = `5.16B ≤ 7.0B`):**
  - **10 câu Sample chính thức của BTC (đã đảo A/B/C/D):** **`10/10 (100.0%)`**
  - **Golden Set (30 câu):** **`30/30 (100.0%)`** *(vượt cả Qwen2.5-7B `29/30`!)*
  - **Blind Test độc lập (120 câu — 30 câu mỗi dạng, 0% rò rỉ):** **`114/120 (95.0%)`**
  - **TỔNG 160 CÂU LIVE 100% OFFLINE:** **`154/160 (96.25%)`**
    - **Single-choice:** **47/47 (100.0%)** *(gồm toàn bộ câu Hình vẽ & Phủ định)*
    - **True / False:** **36/36 (100.0%)**
    - **Math (Python Sandbox + Numeric Fallback):** **37/39 (94.9%)**
    - **Multi-select:** **34/38 (89.5%)**
  - **Ưu thế Giơ tay trước:** Chỉ tốn ~8 GB VRAM → **~1.5–2.5 giây/câu** trên L40/A30 (`vLLM bfloat16 + prefix caching`)!

### Slide 10 — Triển khai 100% Offline trên Server GPU BTC (`Port 9014`)
- **Kiến trúc 2 Container tự khép kín (`docker-compose up -d` 1 lệnh duy nhất):**
  1. `ictu-qtech-vllm`: `vLLM` + `Qwen2.5-7B-Instruct` (`bfloat16` trên **L40/A30**) + adapter `RAFT LoRA v2` đóng gói sẵn trong image.
  2. `ictu-qtech-rag`: Chỉ mục **1.185 chunks** + Embedding/Reranker offline + Python Sandbox + Web UI Port `9014` (`HF_HUB_OFFLINE=1`).
- **Kiểm chứng `--network none`:** Đã chạy pass 100% Calculator (8/8), Retrieval (30/30 Hit@5=100%), FastAPI Web UI không cần Internet.

### Slide 11 — Demo Giao diện Web UI `ICTU.QTech` (Port 9014)
- Chèn 1–2 ảnh chụp màn hình Web UI `GET /` (có ô **Quick-Paste 1 phát** `Ctrl+Enter`, khung **📷 Dán ảnh hình vẽ `Ctrl+V`**, tự ánh xạ `Đúng/Sai → A/B`, hiển thị to rõ **Đáp án chốt**, **Nhận diện Hình X.Y**, **Thời gian (s)**, **Trang sách truy xuất**, **Kết quả Python Calculator** và **Suy luận `<thinking>`**!).

### Slide 12 — Tổng kết & Cam kết tuân thủ
- **5 điểm khác biệt của ICTU.QTech:** (1) Số hóa 125 Hình vẽ bằng VLM (`Hit@1 = 86.7%`), (2) **Nhận diện ảnh cắt `Ctrl+V` 100% Offline** bằng OpenCV SIFT (0 VRAM, 0.47s, 5/5 PASS), (3) AST Python Calculator 13 hàm chuẩn, (4) RAFT QLoRA chuẩn chống overfit (**143/150 = 95.3%**), (5) Docker Hub tự khép kín 100% Offline tối ưu `bfloat16` cho L40/A30.
- **Lời cảm ơn & Q&A.**
