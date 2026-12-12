# 03 — CHUYỂN ĐỔI SANG `QWEN3-4B (5.16B ≤ 7B)`, RAFT QLORA & 9 VÒNG THỰC NGHIỆM

> Đây là phần **đắt giá nhất** trong cả dự án: vừa giúp đội **tránh bị loại oan vì quy định tổng pipeline ≤ 7.0B**, vừa nâng độ chính xác LIVE trên 160 câu lên **`154/160 (96.25%)`** và tăng gấp đôi tốc độ để thắng cuộc đua **giơ tay trước**!

---

## 1. Bước ngoặt sống còn: Tại sao chuyển từ `Qwen2.5-7B` sang `Qwen3-4B-Instruct-2507`?

Khi rà soát kỹ Video giới thiệu thể lệ 48 phút của BTC, cả hai thầy (Nguyễn Lương Hải & Đỗ Mạnh Quang) đều xác nhận:
> **Giới hạn 7B là TỔNG tham số của TẤT CẢ các mô hình dùng lúc inference** (LLM + Embedding + Reranker + OCR ≤ 7.0B).

- Nếu giữ `Qwen2.5-7B-Instruct` (`7.62B`) + `Vietnamese_Embedding` (`0.568B`) + `Vietnamese_Reranker` (`0.568B`) → **Tổng = `8.75B > 7.0B` (NGUY CƠ VI PHẠM THỂ LỆ!)**.
- Đội quyết định chuyển ngay sang **`Qwen/Qwen3-4B-Instruct-2507`** (`4.022B`, bản Non-Thinking chính thức, Apache-2.0) kết hợp huấn luyện **RAFT QLoRA**:
  - **Tổng toàn bộ pipeline suy luận = `4.022 + 0.568 + 0.568 + 0.002 + 0 = 5.16B ≤ 7.0B`** (tuân thủ 100%, dư an toàn `1.84B`!).
  - **Nhanh gấp ~2 lần** trên L40/A30 (~1.5–2.5s/câu, chiếm ~8 GB VRAM) — lợi thế cực lớn để giơ tay trả lời trước.
  - **Độ chính xác thậm chí CAO HƠN `Qwen2.5-7B`** (`30/30` so với `29/30` trên Golden Set, **`154/160 = 96.25%`** tổng hợp)!

---

## 2. Tại sao đã có RAG (Hit@5 = 100%) vẫn cần Fine-tune RAFT QLoRA?

RAG giống như **cho thí sinh mang sách giáo khoa vào phòng thi mở**, nhưng mô hình nhỏ chưa fine-tune vẫn mắc 3 bệnh kinh điển:
1. **Cãi lại sách (Context-Memory Conflict):** Phớt lờ sách để dùng ký ức tiền huấn luyện (VD: logic âm RS-232 `+3V..+15V = logic 0`).
2. **Lười bấm máy tính / sai format JSON:** Tự tính nhẩm sai hoặc xuất giá trị số thay vì chữ cái đáp án.
3. **Bỏ sót ý ở câu chọn nhiều (`multi`):** Chỉ đạt 50% ở lượt chạy đơn (`votes=1`).

**RAFT QLoRA** (chuẩn UC Berkeley 2024, Slide 6 BTC cho phép công khai) **không ép model học thuộc lòng sách**, mà huấn luyện **kỹ năng thi mở**: luôn tin `<context>`, luôn gọi `<python>` cho câu Toán, và duyệt độc lập từng phương án A/B/C/D.

### Thiết kế tập train RAFT sạch & Chống Overfitting (`210` mẫu)
- **0% Data Leakage (đã kiểm toán tự động bằng `eval/audit_qwen3_4b_forensic.py`):** **`0/160`** câu trong 3 tập đánh giá (10 BTC Sample + 30 Golden Set + 120 Blind Test) xuất hiện trong tập train!
- **Cân bằng 4 dạng câu** (gồm 50/50 Đúng/Sai, câu phủ định, câu hình vẽ, câu `math_pass1/pass2` và `multi`).
- **Ngữ cảnh thật có nhiễu (Hard Negatives)** + **xáo trộn 50% vị trí `<doc>`** chống thiên lệch vị trí.
- **Assistant-Only Loss Masking (`labels = -100` trên prompt & `<context>`):** Chỉ tính loss trên phần suy luận & đáp án của Assistant.
- **Cấu hình QLoRA gọn nhẹ:** `r=16, lora_alpha=32, lora_dropout=0.1`, target 7 lớp linear, `epochs=2`, adapter lưu ra chỉ **118 MB** (`models_cache/qwen3_4b_2507_raft_lora/`).

---

## 3. Nhật ký toàn bộ 9 vòng thực nghiệm (Ablation Study khoa học & minh bạch)

| Vòng | Giả thuyết / Cấu hình thử nghiệm | Golden (30) | Blind (120) | BTC Sample (10) | **Tổng / Ghi chú** | Quyết định |
| :---: | :--- | :---: | :---: | :---: | :--- | :--- |
| **1a** | `Qwen2.5-7B` gốc (`votes=1`) | 25/30 (83.3%) | — | — | Mốc nền ban đầu | Baseline |
| **1b** | `Qwen2.5-7B` gốc + `votes=3` | 27/30 (90.0%) | — | — | Multi tăng +33%, chậm gấp đôi | Tham chiếu |
| **2–3** | Thêm `per_option_boost` | 23/30 (76.7%) | — | — | Phương án nhiễu đẩy trang đúng ra ngoài | **LOẠI BỎ** |
| **4** | Zero-shot Option-Wise Binary | 23/30 (76.7%) | — | — | Quá khắt khe khi tách lẻ từng ý | **LOẠI BỎ** |
| **5** | `Qwen3-4B` bản **Thinking Mode** | 25/30 (83.3%) | — | — | Chuỗi `<think>` dài → vượt trần **90s** | **LOẠI BỎ** |
| **6** | `Qwen2.5-7B` + RAFT v2 + 125 Hình vẽ | 29/30 (96.7%) | 114/120 (95.0%) | — | Tổng `8.75B > 7.0B` → **rủi ro vi phạm luật 7B** | **CHUYỂN SANG 4B** |
| **7** | `Qwen3-4B-Instruct-2507` (Non-Thinking) + RAFT QLoRA | **30/30 (100%)** | 112/120 (93.3%) | **10/10 (100%)** | Tổng **`5.16B ≤ 7.0B`**; vượt 7B trên Golden! | **NỀN TẢNG CHÍNH** |
| **8** | Thử `repetition_penalty=1.08` + Page Diversity Cap | — | Math tụt `22/30` | — | Phá cú pháp sinh code `<python>` câu Toán | **ROLLBACK NGAY** |
| **9** | **Bản chốt cuối:** Vòng 7 + `_match_numeric_option()` fallback (`0` rủi ro) | **30/30 (100.0%)** | **114/120 (95.0%)** | **10/10 (100.0%)** | **TỔNG LIVE 160 CÂU: `154/160 (96.25%)`** | **CHỐT ĐI THI!** |

---

## 4. Phân tích chi tiết kết quả LIVE 160 câu (Bản chốt cuối Vòng 9)

| Dạng câu hỏi | BTC Sample (10) | Golden Set (30) | Blind Test (120) | **TỔNG 160 CÂU** |
| :--- | :---: | :---: | :---: | :---: |
| **Single-choice** *(gồm Hình vẽ & Phủ định)* | 5/5 (100%) | 12/12 (100%) | 30/30 (100%) | **47/47 (100.0%)** |
| **True / False** | 2/2 (100%) | 4/4 (100%) | 30/30 (100%) | **36/36 (100.0%)** |
| **Math** *(Python Sandbox + Numeric Fallback)* | 1/1 (100%) | 8/8 (100%) | 28/30 (93.3%) | **37/39 (94.9%)** |
| **Multi-select** | 2/2 (100%) | 6/6 (100%) | 26/30 (86.7%) | **34/38 (89.5%)** |
| **TỔNG CỘNG** | **10/10 (100.0%)** | **30/30 (100.0%)** | **114/120 (95.0%)** | **154/160 (96.25%)** |
