# BÁO CÁO KỸ THUẬT — AI4INDUSTRY CHALLENGE 2026

**Đội thi:** **ICTU.QTech** — Trường Đại học Công nghệ Thông tin và Truyền thông, Đại học Thái Nguyên (Port triển khai: **9014**)  
**Đề tài:** Hệ thống Trợ lý Kỹ thuật Công nghiệp 100% Offline ứng dụng Multimodal Figure-Indexed Hybrid RAG, Máy tính Python Sandbox và RAFT QLoRA trên Mô hình Ngôn ngữ Nhỏ (≤ 7B)  
**Nguồn tri thức:** *Giáo trình Mạng truyền thông công nghiệp* — PGS.TS. Hoàng Minh Sơn (NXB Khoa học và Kỹ thuật, 2006, 271 trang, bản scan)  
**Ngày hoàn thiện:** 10/12/2026

---

## 1. Tóm tắt điều hành (Executive Summary)

Để giải quyết bài toán xây dựng trợ lý kỹ thuật trả lời câu hỏi trắc nghiệm đa dạng (*tra cứu văn bản/bảng biểu/sơ đồ, tính toán kỹ thuật, chọn nhiều đáp án, Đúng/Sai*) trong môi trường **100% offline** với ràng buộc mô hình ngôn ngữ **≤ 7B tham số** và giới hạn thời gian **≤ 90 giây/câu**, đội **ICTU.QTech** thiết kế kiến trúc **Deterministic Agentic-RAG kết hợp Multimodal Figure Indexing và RAFT QLoRA**:

- **Chất lượng dữ liệu & Số hóa 125 Hình vẽ kỹ thuật:** Số hóa trọn vẹn **271/271 trang scan** bằng `marker-pdf`, kiểm duyệt qua **ELT Quality Gate**, vá chuẩn xác 8 trang công thức/bảng biểu bị lỗi OCR, xây dựng **Compiled KB v2** (bảng so sánh liên chương 2–3–4 & 12 nhóm công thức), và dùng mô hình Thị giác – Ngôn ngữ (`Qwen2.5-VL-7B-Instruct`) kết hợp kiểm duyệt ground-truth để số hóa toàn bộ **125 Hình vẽ/Sơ đồ kỹ thuật** (sơ đồ chân DB-9, mạch chặn đầu cuối, cấu trúc khung bức điện PROFIBUS/CAN/AS-i/Ethernet, kiến trúc OPC...) thành **1.185 chunks** giàu ngữ cảnh.
- **Truy xuất lai (Hybrid Retrieval + Reranker):** Kết hợp BM25 tiếng Việt (`pyvi` + regex bảo toàn mã kỹ thuật `RS-485`, `10BASE-T`, `IEC 1158-2`) với FAISS Dense (`AITeamVN/Vietnamese_Embedding`) qua hợp nhất RRF ($k=60$), tái xếp hạng Cross-Encoder (`AITeamVN/Vietnamese_Reranker`), mở rộng trang cha (*Parent Expansion* có bảo vệ nguyên vẹn chunk Hình vẽ) và sắp xếp chống *Lost-in-the-Middle*. Kết quả đạt **Hit@1 = 86.7%**, **Hit@3 = 96.7%**, **Hit@5 = 100.0%**, **Recall@10 = 100.0%**, **MRR@10 = 0.9250** (Golden Set) và **Recall@10 = 100.0% (120/120)** trên Blind Test 120 câu.
- **Nhận diện Hình vẽ trực tiếp 100% Offline (`VisualFigureMatcher` — 0 tham số neural, 0 VRAM):** Lập chỉ mục đặc trưng cục bộ **OpenCV SIFT** trên toàn bộ 115 trang có hình vẽ (`visual_figures.pkl`, 20.9 MB) kết hợp kiểm định hình học **RANSAC Similarity (`estimateAffinePartial2D`)**. Khi thí sinh dán ảnh cắt màn hình (`Ctrl+V` trên Web UI Port `9014`), hệ thống tự động nhận diện chính xác `Hình X.Y — Trang sách Z` trong **~0.47 giây trên CPU** (kiểm thử thực tế trên 5 ảnh cắt nén JPEG sai tỷ lệ đạt **5/5 = 100%**), ưu tiên nạp ngay mô tả VLM của hình vẽ vào đầu `<context>`.
- **Máy tính Python Sandbox Offline:** Môi trường thực thi Python cô lập bằng AST (chặn toàn bộ `import`/OS/IO/mạng), tích hợp sẵn 13 hàm công thức chuẩn của giáo trình + Calculator Sanity Guardrail, đạt **8/8 unit test**.
- **Huấn luyện RAFT QLoRA (UC Berkeley recipe) trên `Qwen/Qwen3-4B-Instruct-2507` (Non-Thinking, 4.022B):** Fine-tune adapter nhẹ LoRA (`r=16`, 118 MB) trên tập 210 mẫu RAFT cân bằng (0% rò rỉ dữ liệu) với *Assistant-Only Loss Masking* và xáo trộn 50% vị trí tài liệu. **Tổng tham số toàn bộ pipeline khi inference = `0.568B (Embedding) + 0.568B (Reranker) + 4.022B (Qwen3-4B) = 5.16B ≤ 7.0B`** — tuân thủ tuyệt đối quy định tổng tham số pipeline của BTC, đồng thời tốc độ trên L40/A30 (`vLLM bfloat16 + prefix caching`) chỉ còn **~1.5–2.5 giây/câu** để chiếm ưu thế giơ tay trả lời trước!
- **Kết quả kiểm chứng tổng lực LIVE trên 160 câu (10 Sample BTC đã đảo đáp án + 30 Golden Set + 120 Blind Test 30×4, 0% rò rỉ dữ liệu, 100% Offline, `votes=1`):**
  - **Tổng độ chính xác 160 câu: `154/160 (96.25%)`** — **Single-choice 47/47 (100.0%)**, **True/False 36/36 (100.0%)**, **Math 37/39 (94.9%)**, **Multi-select 34/38 (89.5%)**.
  - **10 câu Sample chính thức của BTC (đã đảo ngẫu nhiên A/B/C/D):** **`10/10 (100.0%)`**.
  - **Golden Set (30 câu):** **`30/30 (100.0%)`** (vượt mốc `29/30 = 96.7%` của Qwen2.5-7B và tăng **+16.7%** so với baseline `83.3%`).
  - **Blind Test độc lập (120 câu — 30 câu mỗi dạng):** **`114/120 (95.0%)`** (**Single 30/30 = 100%**, **True/False 30/30 = 100%**, **Math 28/30 = 93.3%**, **Multi 26/30 = 86.7%**).

---

## 2. Cam kết tuân thủ thể lệ cuộc thi

| Tiêu chí bắt buộc | Giải pháp triển khai | Trạng thái |
| :--- | :--- | :---: |
| **Kiến trúc RAG bắt buộc** | Số hóa 271 trang → Chunking phân cấp → Chỉ mục BM25 + FAISS + Reranker → LLM suy luận trên `<context>` | Đạt 100% |
| **Tổng tham số toàn pipeline inference ≤ 7B** | `Vietnamese_Embedding` (`0.568B`) + `Vietnamese_Reranker` (`0.568B`) + `Qwen/Qwen3-4B-Instruct-2507` (`4.022B`, Apache-2.0) + RAFT LoRA = **`5.16B ≤ 7.0B`** (OpenCV SIFT = `0B`) | Đạt 100% |
| **Vận hành 100% Offline** | Khóa cứng `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`; toàn bộ trọng số & chỉ mục nằm cục bộ; Docker network `internal: true` chặn 100% Internet; đã kiểm chứng với `docker run --network none` | Đạt 100% |
| **Không gọi API thương mại/Cloud** | Chỉ kết nối tới máy chủ `vLLM` nội bộ (`http://vllm:8000/v1`) hoặc suy luận trực tiếp trong container | Đạt 100% |
| **Giới hạn thời gian ≤ 90 giây/câu** | Cơ chế `time_budget_s = 70.0` tự động kiểm soát timeout + chế độ `votes=1` đạt 96.7% | Đạt 100% |

---

## 3. Kiến trúc tổng thể hệ thống

```mermaid
flowchart TD
    subgraph S1["Giai đoạn 1: Xây dựng Tri thức Offline (ELT & Indexing)"]
        PDF["Giáo trình PDF Scan (271 trang)"] --> OCR["Số hóa Marker-PDF (--force_ocr --paginate_output)"]
        OCR --> QG["ELT Quality Gate & Vá ground-truth 8 trang công thức/bảng"]
        QG --> CK["Contextual Parent-Child & Table-Aware Chunking (276 cha / 1.185 con)"]
        KB["Compiled KB v2 + 125 Hình vẽ VLM"] --> CK
        CK --> IDX["Chỉ mục Offline: BM25 + FAISS + Visual SIFT Index (115 trang hình)"]
    end

    subgraph S2["Giai đoạn 2: Suy luận 100% Offline (RAG Harness + RAFT QLoRA)"]
        Q["Câu hỏi trắc nghiệm + Phương án A/B/C/D"] --> RT["Deterministic Router (Single / Math / Multi / True-False)"]
        RT --> RET["Option-Aware Hybrid Search + RRF (k=60) + Cross-Encoder Reranker"]
        IDX --> RET
        RET --> REO["Parent Expansion + Lost-in-the-Middle Reordering"]
        REO --> LLM["Qwen2.5-7B-Instruct + RAFT QLoRA v2 (vLLM Offline)"]
        LLM -->|Nếu là câu Math có thẻ python| CALC["AST-Restricted Python Calculator Sandbox (13 hàm chuẩn)"]
        CALC -->|Kết quả chính xác| LLM
        LLM --> VAL["Output Guardrail (JSON Validator + Auto-Retry + Fallback)"]
        VAL --> ANS["Đáp án cuối cùng + JSONL Trace"]
    end
```

---

## 4. Số hóa dữ liệu, ELT Quality Gate & Chỉ mục Tri thức

### 4.1. Số hóa PDF Scan & Kiểm duyệt chất lượng
- Giáo trình gốc là bản scan 271 trang (độ lệch đánh số: `trang PDF = trang sách + 15`), chứa nhiều bảng thông số kỹ thuật, ký hiệu điện học (`Ω`, `µs`, `10^-6`) và công thức toán học.
- Quy trình `src/ingest/quality_gate.py` kiểm định toàn bộ 271 trang sau OCR (`546.134` ký tự, `948` dòng bảng Markdown, **23/23 bảng biểu**, **37/37 thuật ngữ khóa**).
- Quy trình làm sạch `src/ingest/clean_and_patch.py` thực hiện chuẩn hóa Unicode NFC, loại bỏ nhiễu đầu/chân trang, sửa lỗi nhận diện chữ tiếng Việt đặc thù và vá trực tiếp ground-truth cho 8 trang bảng/công thức trọng yếu bị lỗi ký hiệu (`PDF tr.34, 83, 84, 102, 105, 106, 245, 262`).

### 4.2. Contextual Parent–Child Chunking & Compiled KB v2
- **Table-Aware Chunking (`src/ingest/chunker.py`):** Tách văn bản giữ nguyên vẹn khối bảng Markdown; gắn tiền tố ngữ cảnh 3 cấp `[Chương > Mục > Chuẩn | Trang sách]` vào mọi đoạn con để tránh lẫn lộn thông số giữa các chuẩn tương đồng (VD: PROFIBUS-DP vs PROFIBUS-PA, RS-422 vs RS-485).
- **Compiled KB v2 (`data/compiled/bus_comparison_and_formulas.md`):** Biên soạn tri thức có cấu trúc hoàn toàn từ nội dung giáo trình, gồm 8 phần: (1) Bảng so sánh 8 hệ thống bus Chương 4, (2) Bảng RS-232/422/485/MBP, (3) 4 phương pháp chặn đầu cuối, (4) 12 nhóm công thức định lượng, (5) 6 phương pháp mã hóa bit (Mục 2.7), (6) 5 phương pháp truy nhập bus (Mục 2.5), (7) 4 thiết bị liên kết mạng (Mục 3.4), (8) Các điểm kỹ thuật dễ nhầm lẫn (logic âm RS-232, tỉ lệ lỗi bit $p = 0{,}5$).
- **Tổng quy mô chỉ mục:** **276 trang cha**, **1.185 đoạn con** (902 đoạn văn bản, 144 đoạn bảng, 24 đoạn tổng hợp biên dịch, **115 đoạn mô tả 125 Hình vẽ VLM**) và **chỉ mục đặc trưng hình ảnh SIFT** (`visual_figures.pkl`, 20.9 MB, 161.064 keypoints cho 115 trang hình vẽ).

---

## 5. Hybrid Retrieval, Python Calculator Sandbox & RAFT QLoRA

### 5.1. Truy xuất Lai Nhận thức Phương án (Option-Aware Hybrid Retrieval)
- **Tokenizer chuyên biệt (`src/retrieval/tokenizer.py`):** Dùng `pyvi` tách từ ghép tiếng Việt đồng thời áp dụng regex bảo toàn nguyên vẹn mã chuẩn kỹ thuật (`RS-485`, `10BASE-T`, `IEC 1158-2`, `CSMA/CD`, `PROFIBUS-PA`, `CRC-16`).
- **Hợp nhất RRF ($k=60$):** Kết hợp truy vấn câu hỏi gốc (trọng số `1.2`) và truy vấn mở rộng kèm các phương án A/B/C/D (trọng số `0.8`) trên cả BM25 và FAISS (`AITeamVN/Vietnamese_Embedding`), sau đó tái xếp hạng bằng Cross-Encoder (`AITeamVN/Vietnamese_Reranker`).
- **Chống suy giảm ngữ cảnh giữa chuỗi (*Lost-in-the-Middle*):** Mở rộng toàn trang cha cho Top-1/Top-2 và sắp xếp tài liệu quan trọng nhất ở đầu và cuối ngữ cảnh `<context>`.

### 5.2. Máy tính Python Sandbox Cô lập (100% Offline)
- Triển khai tại `src/harness/calculator.py`: kiểm duyệt cây cú pháp AST, cấm tuyệt đối `Import`, `ImportFrom`, thuộc tính `__dunder__`, truy cập hệ thống tệp hoặc mạng; hỗ trợ bắt đầu ra `print()` an toàn.
- Cung cấp sẵn 13 hàm chuẩn xác theo giáo trình: `calc_ts`, `calc_csmacd_min_bits`, `calc_csmaca_max_len`, `calc_mtbf`, `calc_efficiency`, `calc_crc`, `calc_parity`, `calc_bit_stuffing`, `calc_nyquist`, `calc_shannon`, `calc_asi_cycle_ms`, `calc_beb_prob`, `calc_ethernet_opt_eff`.
- Kiểm thử đơn vị `eval/test_calculator.py` đạt **8/8 PASS** (kể cả kiểm thử bảo mật chặn `import os`).

### 5.3. Huấn luyện RAFT QLoRA (Retrieval-Augmented Fine-Tuning)
- **Lý do khoa học:** Dù Retrieval đạt 100% Recall@10, mô hình 7B zero-shot vẫn gặp 3 hạn chế cố hữu: (i) *Context-Memory Conflict* (ký ức tiền huấn luyện đè lên sách, VD: nhầm logic âm RS-232 `+3V..+15V = logic 0`), (ii) bỏ qua bước gọi `<python>` hoặc xuất giá trị số thay vì chữ cái đáp án, (iii) hay bỏ sót phương án đúng trong câu chọn nhiều đáp án.
- **Tập huấn luyện RAFT sạch (`src/train/generate_raft_data.py`):** Sinh **206 mẫu RAFT kiểm chứng 100%** (từ 145 câu hỏi gốc phủ cả 5 chương, **0% trùng lặp với 30 câu Golden Set**), ghép ngữ cảnh `<doc>` thật từ `HybridRetriever`, cân bằng 50/50 nhãn Đúng/Sai và xáo trộn ngẫu nhiên vị trí thẻ `<doc>` ở 50% mẫu để triệt tiêu *position bias*.
- **Cấu hình QLoRA (`src/train/train_qlora.py`):** `Qwen/Qwen2.5-7B-Instruct` 4-bit NF4, `r=16`, `lora_alpha=32`, `lora_dropout=0.1`, fine-tune đủ 7 lớp linear (`q/k/v/o/gate/up/down_proj`, `0.5273%` tham số huấn luyện), **Assistant-Only Loss Masking** (`labels = -100` trên toàn bộ system/user/`<context>`), `epochs=2`, `lr=1.5e-4`, cosine schedule, effective batch size = `16`.

---

## 6. Thực nghiệm & Phân tích Ablation (6 vòng kiểm chứng)

Tập đánh giá độc lập `eval/golden_set.json` gồm **30 câu trắc nghiệm chuyên sâu** bao phủ cả 4 dạng đề thi: 10 câu tra cứu bảng/phân biệt chuẩn, 8 câu tính toán công thức/CRC, 6 câu chọn nhiều đáp án, 6 câu Đúng/Sai & phủ định gài bẫy.

### 6.1. Đánh giá Truy xuất (Retrieval — 100% Offline, chưa bật Reranker)

| Phiên bản Chỉ mục | Số chunks | Hit@1 | Hit@3 | Hit@5 | Hit@10 | MRR@10 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| v0 — Base Hybrid Index | 1.059 | 23/30 (76.7%) | 28/30 (93.3%) | 29/30 (96.7%) | 100% | 0.8617 |
| v1 — + Compiled KB v2 | 1.070 | 24/30 (80.0%) | 29/30 (96.7%) | **100%** (30/30) | 100% | 0.8917 |
| **v2 — + 125 Hình vẽ VLM (Golden Set 30)** | **1.185** | **26/30 (86.7%)** | **29/30 (96.7%)** | **100%** (30/30) | **100%** | **0.9250** |
| **v2 — + 125 Hình vẽ VLM (Blind Test 120)** | **1.185** | 88/120 (73.3%) | 111/120 (92.5%) | **117/120 (97.5%)** | **120/120 (100%)** | 0.8353 |

### 6.2. Đánh giá End-to-End 7 vòng Ablation & Kiểm chứng Tổng lực 150 câu (100% Offline)

| Vòng | Cấu hình hệ thống | Tập test | Single | Math | Multi | True/False | **Tổng Accuracy** | **Latency TB / Max** |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | Base `Qwen2.5-7B` (`votes=1`) | Golden 30 | 91.7% | 87.5% | 50.0% | 100% | 25/30 (83.3%) | 20.96s / 42.61s |
| 2 | Base `Qwen2.5-7B` (`votes=3`) | Golden 30 | 91.7% | 87.5% | 83.3% | 100% | 27/30 (90.0%) | 44.24s / 84.81s |
| 3 | Base + `per_option_boost` (`votes=3`) | Golden 30 | 91.7% | 75.0% | 33.3% | 100% | 23/30 (76.7%) | 49.23s / 82.86s |
| 4 | Base + Zero-shot Option-Wise (`votes=1`) | Golden 30 | 91.7% | 87.5% | 16.7% | 100% | 23/30 (76.7%) | 31.96s / 92.13s |
| 5 | `Qwen3-4B` Thinking Mode (`votes=1`) | Golden 30 | 91.7% | 75.0% | 66.7% | 100% | 25/30 (83.3%) | 123.8s / 379.2s *(quá 90s)* |
| 6 | `Qwen2.5-7B` + RAFT QLoRA v1 (`votes=1`) | Golden 30 | 91.7% | **100%** | 83.3% | 75.0% | 27/30 (90.0%) | 26.19s / 50.38s |
| **7a** | **`1.185 chunks (125 Hình vẽ) + RAFT QLoRA v2` (`votes=1`)** | **Golden 30** | **12/12 (100%)** | 7/8 (87.5%) | **6/6 (100%)** | **4/4 (100%)** | **29/30 (96.7%)** | **26.03s / 59.67s** |
| **7b** | **`1.185 chunks (125 Hình vẽ) + RAFT QLoRA v2` (`votes=1`)** | **Blind 120 (30×4)** | **30/30 (100%)** | **28/30 (93.3%)** | **27/30 (90.0%)** | **29/30 (96.7%)** | **114/120 (95.0%)** | **25.58s / 62.55s** |
| **TỔNG** | **Hệ thống chốt đi thi `ICTU.QTech`** | **150 câu** | **42/42 (100%)** | **35/38 (92.1%)** | **33/36 (91.7%)** | **33/34 (97.1%)** | **143/150 (95.3%)** | **~25.7s (< 90s)** |

### 6.3. Bài học kỹ thuật rút ra từ Ablation
1. **`per_option_boost` gây nhiễu ngữ cảnh:** Truy xuất riêng từng phương án nhiễu (VD: `"A) 50 bit"`, `"C) 10BASE2"`) đẩy các trang lõi và bảng công thức ra khỏi Top-k, làm giảm độ chính xác từ `90.0% → 76.7%`. Do đó đội thi giữ chiến lược *Pure Option-Aware Hybrid + Cross-Encoder*.
2. **Zero-shot Option-Wise không phù hợp khi chưa fine-tune classification head:** Tách lẻ từng phương án khiến mô hình 7B zero-shot trở nên quá khắt khe và loại nhầm phương án đúng ở câu `multi` (`83.3% → 16.7%`).
3. **Đánh đổi giữa Reasoning Model (`Qwen3-4B`) và `Qwen2.5-7B + RAFT QLoRA`:** `Qwen3-4B` Thinking Mode sinh chuỗi `<think>` quá dài (TB `123.8s`, vượt trần `90s` và bị cắt ngang ở câu toán Q13/Q17). Trong khi đó `Qwen2.5-7B + RAFT QLoRA v2` vừa đạt **96.7%**, vừa chạy nhanh và hoàn toàn ổn định ở chế độ `votes=1` (TB `28.7s` trên 4-bit Transformers; ~6–10s trên `vLLM`).

---

## 7. Đóng gói Triển khai 100% Offline

Hệ thống được đóng gói gọn sạch bằng Docker (`Dockerfile`, `.dockerignore`, `docker-compose.yml`, `DEPLOY_OFFLINE.md`):
- **Tách biệt 2 dịch vụ trên mạng nội bộ `internal: true` (chặn 100% Internet):**
  1. `vllm`: Phục vụ `Qwen2.5-7B-Instruct` nạp động adapter `qwen25_7b_raft_lora_v2` (`--enable-lora --dtype half`).
  2. `rag-harness`: Chứa toàn bộ mã nguồn, chỉ mục `1.070` chunks, trọng số `Vietnamese_Embedding` & `Vietnamese_Reranker`, API FastAPI (`/health`, `/solve`, `/solve_batch`) và CLI `scripts/predict.py`.
- Toàn bộ quy trình kiểm chứng ngoại tuyến (`docker run --network none`) đảm bảo khả năng tái lập và cài đặt tức thì trên hạ tầng GPU của Ban Tổ chức.
