# 03 — TẠI SAO ĐÃ CÓ RAG VẪN TRAIN RAFT QLORA & TOÀN BỘ 6 VÒNG THỰC NGHIỆM

> Đây là phần **đắt giá nhất** trong cả dự án (quyết định bước nhảy từ **83.3% → 96.7%** và là câu hỏi Ban Giám khảo chắc chắn sẽ hỏi). Cả đội đọc kỹ để nắm chắc lý do khoa học!

---

## 1. Câu hỏi cốt lõi: Đã có RAG (tìm đúng 100% trang sách) thì TẠI SAO vẫn cần Fine-tune RAFT QLoRA?

Hãy hình dung bằng phép so sánh cực kỳ dễ hiểu: **Hệ thống RAG giống như cho thí sinh mang sách giáo khoa vào phòng thi mở.**

- **Phần Retrieval (tìm trang sách)** của đội đã đạt **Hit@5 = 100%, Recall@10 = 100%** — tức là thí sinh **luôn mở đúng trang sách chứa đáp án**.
- Tuy nhiên, khi dùng **model 7B gốc (`Qwen2.5-7B-Instruct` chưa fine-tune)**, thí sinh vẫn mắc **3 căn bệnh kinh điển của LLM nhỏ (< 10B)** *(đã được chứng minh trong các bài báo ACL 2025 FaithfulRAG & NeurIPS 2025 ParamMute)*:
  1. **Bệnh "cãi lại sách" (Context-Memory Conflict):** Trang 86 sách ghi rõ *"RS-232: +3V đến +15V là logic 0"*, nhưng vì ký ức tiền huấn luyện của model mặc định *"điện áp dương = logic 1"* nên model phớt lờ sách và chọn sai (câu Q28).
  2. **Bệnh "lười bấm máy tính / sai format":** Thỉnh thoảng model tự tính nhẩm sai (`100.000.000 / 500.000 = 100 m` thay vì `200 m`) hoặc xuất `{"answer": ["100 m"]}` thay vì chữ cái `{"answer": ["B"]}` (câu Q12).
  3. **Bệnh "bỏ sót ý" ở câu chọn nhiều đáp án (`multi`):** Khi nhìn 6–8 đoạn văn trộn lẫn, model 7B gốc chỉ đạt **50% (3/6)** ở lượt chạy đơn (`votes=1`).

**Giải pháp — RAFT (Retrieval-Augmented Fine-Tuning, chuẩn UC Berkeley 2024):**
- Slide 6 thể lệ BTC cho phép công khai: **"Được dùng mô hình open-weight và fine-tune (LoRA / QLoRA...)"**.
- **RAFT KHÔNG dùng để ép model "học thuộc lòng" cuốn sách** (vì học thuộc rất dễ bịa số liệu). Thay vào đó, **RAFT huấn luyện kỹ năng làm bài thi mở**:
  - Đọc kỹ các thẻ `<doc>` trong `<context>`, lọc bỏ đoạn nhiễu và **tuyệt đối ưu tiên nội dung trong sách hơn ký ức cũ**.
  - Gặp câu tính toán là **100% viết đúng `<python>result = ...</python>`** ở lượt 1 và đối chiếu ra chữ cái JSON ở lượt 2.
  - Gặp câu nhiều đáp án là **kiểm tra độc lập từng ý A/B/C/D** không bỏ sót.

---

## 2. Cách chúng ta thiết kế tập train RAFT (0% rò rỉ dữ liệu & Chống Overfitting)

### A. Bộ dữ liệu huấn luyện sạch (`src/train/generate_raft_data.py` → `data/train/raft_train.jsonl`)
- **Tổng số mẫu:** **206 mẫu RAFT sạch 100% kiểm chứng** (tạo từ 145 câu hỏi gốc phủ đều 5 chương giáo trình), phân bổ:
  - **61 mẫu `math_pass1`**: Luyện đọc công thức từ `<context>` → viết đúng `<python>result = ...</python>` (9 nhóm công thức với thông số biến thiên khác hoàn toàn tập test).
  - **61 mẫu `math_pass2`**: Luyện đọc `<calculator_result>` → xuất đúng chữ cái JSON.
  - **49 mẫu `single`**: 37 câu tra cứu/phân biệt chuẩn + 12 câu phủ định bẫy (`KHÔNG ĐÚNG`).
  - **23 mẫu `true_false`**: Cân bằng **50/50** (**11 Đúng / 12 Sai**) để triệt tiêu thiên lệch nhãn.
  - **12 mẫu `multi`**: Chọn nhiều đáp án (2–3 ý đúng) kèm `<thinking>` phân tích đủ 4 phương án A/B/C/D.
- **Cam kết 0% Data Leakage:** Script có hàm `assert` kiểm tra tự động loại trừ 100% câu hỏi và bộ tham số toán của **30 câu Golden Set (`eval/golden_set.json`)**. Tập 30 câu hoàn toàn là đề mới đối với mô hình lúc đánh giá!

### B. Các kỹ thuật chống Overfitting theo đúng bài báo RAFT
1. **Dùng ngữ cảnh thật có nhiễu (Hard Negatives):** Mọi mẫu train đều lấy `<doc>` thật từ `HybridRetriever` offline (gồm cả đoạn đúng lẫn đoạn nhiễu), khớp 100% định dạng lúc thi.
2. **Xáo trộn 50% vị trí thẻ `<doc>`:** Ngăn model bị lệ thuộc vị trí (*position bias*, chỉ đọc `<doc id="1">`).
3. **Assistant-Only Loss Masking (`src/train/train_qlora.py`):** Gán `labels = -100` cho toàn bộ phần system prompt + `<context>` + câu hỏi, **CHỈ tính loss trên phần trả lời của Assistant**. Model không học vẹt sách mà chỉ học cách suy luận.
4. **Cấu hình QLoRA chuẩn nhẹ để bảo toàn trí thông minh gốc:**
   - Base model: `Qwen/Qwen2.5-7B-Instruct` (4-bit NF4, `float16` compute).
   - LoRA: `r = 16`, `lora_alpha = 32`, `lora_dropout = 0.1`, target đủ 7 lớp linear (`q/k/v/o/gate/up/down_proj`) → chỉ huấn luyện **`0.5273%`** tổng tham số (`40.37M / 7.65B`), lưu ra adapter gọn nhẹ chỉ **155 MB**!
   - `epochs = 2`, `lr = 1.5e-4`, cosine schedule, `warmup_steps = 3`, `effective batch size = 16`.

---

## 3. Nhật ký toàn bộ 6 vòng thực nghiệm (Ablation Study)

Chúng ta không chỉnh mò mà **thử nghiệm khoa học từng giả thuyết trên cùng bộ 30 câu Golden Set (100% Offline)**:

| Vòng | Giả thuyết / Cấu hình thử nghiệm | Single (12) | Math (8) | Multi (6) | TF (4) | **Tổng Accuracy** | **Latency TB / Max** | Kết luận |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **1a** | Base `Qwen2.5-7B` (`votes=1`) | 91.7% | 87.5% | 50.0% | 100% | 25/30 (**83.3%**) | 20.96s / 42.61s | Mốc nền ban đầu |
| **1b** | Base `Qwen2.5-7B` + Self-Consistency (`votes=3`) | 91.7% | 87.5% | 83.3% | 100% | 27/30 (**90.0%**) | 44.24s / 84.81s | Bỏ phiếu tăng Multi (+33.3%) nhưng chậm gấp đôi |
| **2–3** | Thêm `per_option_boost` (tìm riêng từng phương án nhét chung vào Top-k) | 91.7% | 75.0% | 33.3% | 100% | 23/30 (**76.7%**) | 49.23s / 82.86s | **LOẠI BỎ:** Đáp án nhiễu (`"50 bit"`, `"10BASE2"`) đẩy trang bảng công thức ra khỏi Top-k |
| **4** | Zero-shot Option-Wise Binary Verification (chẻ `multi` thành 4 câu Đúng/Sai độc lập) | 91.7% | 87.5% | 16.7% | 100% | 23/30 (**76.7%**) | 31.96s / 92.13s | **LOẠI BỎ:** Không có LoRA classification head, model 7B zero-shot quá khắt khe khi tách lẻ từng ý |
| **5** | Thử đổi sang `Qwen/Qwen3-4B` (Reasoning Model 2025, Thinking Mode) | 91.7% | 75.0% | 66.7% | 100% | 25/30 (**83.3%**) | 123.8s / 379.2s | **LOẠI BỎ làm chính:** Chuỗi `<think>` tiếng Anh quá dài → vượt trần **90s** & cắt ngang câu toán Q13/Q17 |
| **6a** | `Qwen2.5-7B` + **RAFT QLoRA v1** (`votes=1`) | 91.7% | **100%** | 83.3% | 75.0% | 27/30 (**90.0%**) | 26.19s / 50.38s | **BƯỚC NGOẶT:** Toán đạt 100%, `votes=1` ngang bằng `votes=3` nhưng lộ thiên lệch TF |
| **6b** | `Qwen2.5-7B` + **RAFT QLoRA v2** *(cân bằng TF 50/50 + Compiled KB v2)* (`votes=1`) | **100%** (12/12) | **87.5%** (7/8) | **100%** (6/6) | **100%** (4/4) | **29/30 (96.7%)** | **28.68s / 55.16s** | **CHỐT ĐI THI:** Tăng **+13.4%** so với baseline, tái lập ổn định **3 lần liên tiếp**, siêu nhanh `< 90s`! |

> **Thông điệp cho cả team:** Việc dám thử cả 3 hướng không thành công (Vòng 2–3, Vòng 4, Vòng 5) rồi chứng minh bằng số liệu tại sao loại bỏ để chọn Vòng 6b (**96.7%**) là **điểm cộng cực lớn** khi Ban Giám khảo đọc Báo cáo Kỹ thuật!
