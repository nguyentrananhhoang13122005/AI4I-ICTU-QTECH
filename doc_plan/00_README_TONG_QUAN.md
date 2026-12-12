# 00 — TỔNG QUAN DỰ ÁN & BẢN ĐỒ HỆ THỐNG (AI4INDUSTRY CHALLENGE 2026)

> **Tài liệu này dành cho toàn bộ thành viên đội `ICTU.QTech`** (Trường ĐH CNTT&TT — ĐH Thái Nguyên, cả nhóm CNTT lẫn Điện – Tự động hóa) để nắm trọn bức tranh dự án bản chốt cuối (`12/12/2026`), hiểu rõ mọi quyết định kỹ thuật, số liệu thực nghiệm và quy trình vận hành 100% offline.

---

## 1. Đề bài & Luật chơi bắt buộc của BTC (đã đối chiếu Video giới thiệu 48 phút & Zalo BTC)

- **Nguồn tri thức duy nhất:** Cuốn *Giáo trình Mạng truyền thông công nghiệp* — PGS.TS. Hoàng Minh Sơn (NXB KH&KT, 2006, **271 trang bản scan**, 5 chương + Danh mục thuật ngữ). Thầy Đỗ Mạnh Quang (BTC) xác nhận: *"Tất cả câu hỏi (kể cả bảng biểu/hình vẽ) đều nằm trong sách"*.
- **4 dạng câu hỏi trắc nghiệm:**
  1. Tra cứu văn bản / bảng biểu / sơ đồ (1 đáp án đúng — `single`).
  2. Câu hỏi yêu cầu tính toán công thức / CRC / Parity / chu kỳ bus (`math`).
  3. Câu hỏi chọn nhiều đáp án (`multi`).
  4. Câu hỏi Đúng / Sai (`true_false`) và câu phủ định gài bẫy (`KHÔNG ĐÚNG / NGOẠI TRỪ`).
- **5 quy định sống còn (vi phạm = loại trực tiếp):**
  1. **Bắt buộc có kiến trúc RAG** (số hóa tài liệu → đánh chỉ mục → truy xuất → LLM suy luận).
  2. **TỔNG toàn bộ pipeline suy luận ≤ 7.0B tham số:** Cả hai thầy (Nguyễn Lương Hải & Đỗ Mạnh Quang) xác nhận giới hạn 7B là **tổng tất cả các mô hình dùng lúc inference** (Embedding + Reranker + LLM + OCR ≤ 7.0B). Tiền xử lý dữ liệu trước khi thi (OCR PDF, VLM số hóa hình vẽ, xây chỉ mục) **không tính** vào 7B.
  3. **Vận hành 100% Offline** lúc thi (cấm tuyệt đối gọi API cloud hoặc kết nối Internet).
  4. **Giới hạn thời gian & Thể thức giơ tay:** Tối đa **90 giây / câu hỏi** (tính cả thời gian nhập đề từ màn hình Google Meet). Thi đối kháng **5 câu/trận** (Swiss/Vòng tròn 4 bảng → Top 2 → Loại trực tiếp); **đội giơ tay nhanh hơn được trả lời trước** (đúng ăn điểm, sai nhường quyền cho đối thủ). Mỗi đội chỉ mở duy nhất 1 tab Web UI trên Port BTC cấp (**Port `9014`**).
  5. **Hạ tầng Server BTC:** GPU NVIDIA **L40 (48 GB)** hoặc **A30 (24 GB)** (hỗ trợ `bfloat16` nguyên bản).
- **Cơ cấu điểm:** **70%** Độ chính xác + **15%** Tốc độ & Độ ổn định + **10%** Báo cáo Kỹ thuật & Kiến trúc RAG + **5%** Tuân thủ thể lệ.
- **Mốc thời gian:** **14/12/2026** (nộp Form BTC: `docker-compose.yml`, `slide.pdf`, link GitHub, Báo cáo kỹ thuật) → **18/12/2026** (Thi đối kháng chính thức) → **19/12/2026** (Trao giải).

---

## 2. Kiểm toán Tổng Tham số Pipeline (`5.16B ≤ 7.0B`)

| Thành phần suy luận (Runtime) | Mô hình / Công cụ | Số tham số | Thiết bị chạy |
| :--- | :--- | :---: | :---: |
| **Screen-Capture OCR (Meet)** | `Tesseract LSTM (vie+eng)` | `0.002B` (~2M) | CPU (~0.25s, 0 VRAM) |
| **Visual Figure Matching** | `OpenCV SIFT + RANSAC` | `0.000B` | CPU (~0.47s, 0 VRAM) |
| **Dense Embedding** | `AITeamVN/Vietnamese_Embedding` | `0.568B` | GPU / CPU |
| **Cross-Encoder Reranker** | `AITeamVN/Vietnamese_Reranker` | `0.568B` | GPU / CPU |
| **LLM + RAFT QLoRA Adapter** | `Qwen/Qwen3-4B-Instruct-2507` (Non-Thinking) + LoRA `r=16` | `4.022B` | GPU (`vLLM bfloat16`) |
| **Python Calculator Sandbox** | AST Sandbox (13 hàm công thức sách) | `0.000B` | CPU (<5 ms) |
| **TỔNG TOÀN BỘ PIPELINE** | **100% Open-Weight & Offline** | **`5.160B ≤ 7.0B`** | **Dư an toàn `1.84B`** |

---

## 3. Kết quả thực nghiệm chốt cuối (Đo LIVE trên GPU, 100% Offline, 0% Rò rỉ)

| Hạng mục kiểm chứng | Baseline ban đầu (`Qwen2.5-7B` zero-shot) | Bản chốt cuối (`Qwen3-4B-2507 + RAFT + 125 Figures`) | Ghi chú |
| :--- | :---: | :---: | :--- |
| **Retrieval Hit@1 / Hit@5 / MRR@10** | 76.7% / 96.7% / 0.8617 | **86.7% / 100.0% / 0.9250** | Hit@1 tăng **+10.0%**, Hit@5 tuyệt đối **100%** |
| **10 câu Sample chính thức BTC (đảo A/B/C/D)** | — | **10/10 (100.0%)** | Đúng tuyệt đối 4/4 dạng câu |
| **30 câu Golden Set (`votes=1`)** | 25/30 (83.3%) | **30/30 (100.0%)** | Vượt cả `Qwen2.5-7B + RAFT` (`29/30`) |
| **120 câu Blind Test độc lập (30 × 4 dạng)** | — | **114/120 (95.0%)** | Single 100%, TF 100%, Math 93.3%, Multi 86.7% |
| **TỔNG 160 CÂU LIVE (0% rò rỉ)** | — | **154/160 (96.25%)** | Single 47/47, TF 36/36, Math 37/39, Multi 34/38 |
| **Screen-Capture OCR (110 ảnh Meet)** | Chưa có | **110/110 (100.0%)** tách đáp án & router | Math digits **18/18 (100%)**, ~0.25s/ảnh |
| **Visual Figure Matching (OpenCV SIFT)** | Chưa có | **20/20 (100.0%)** ảnh cắt sơ đồ | ~0.47s CPU, 0 VRAM |
| **Tốc độ dự kiến trên L40 / A30 (`vLLM`)** | ~10–15s | **~1.5–2.5 giây/câu** | Lợi thế lớn để **giơ tay trước** |
| **Kiểm chứng Docker `--network none`** | Chưa có | **PASS 100%** (`hoang30/ictu-qtech-{vllm,rag}:2026`) | Sẵn sàng `docker compose up -d` |

---

## 4. Toàn cảnh kiến trúc hệ thống

```mermaid
flowchart LR
    subgraph G1["GIAI ĐOẠN 1: CHUẨN BỊ TRI THỨC (Tiền xử lý — Không tính vào 7B)"]
        direction TB
        A1["PDF Scan 271 trang"] --> A2["OCR văn bản (marker-pdf)\n+ VLM số hóa 125 Hình vẽ"]
        A2 --> A3["Quality Gate + Vá 8 trang\n+ Compiled KB v2 (8 bảng)"]
        A3 --> A4["Chỉ mục Offline 1.185 chunks\n(BM25 + FAISS) & SIFT 115 trang"]
    end

    subgraph G2["GIAI ĐOẠN 2: SUY LUẬN 100% OFFLINE (Tổng 5.16B <= 7.0B | Port 9014)"]
        direction TB
        B0["Ảnh chụp Meet (Ctrl+V)\nhoặc Quick-Paste"] --> B1["Tesseract OCR (0.002B, 0.25s)\nhoặc OpenCV SIFT (0B, 0.47s)"]
        B1 --> B2["Router 4 dạng câu (0 ms)"]
        B2 --> B3["Hybrid BM25 + FAISS (0.568B)\n+ Reranker (0.568B) + Parent Exp."]
        B3 --> B4["Qwen3-4B-Instruct-2507 (4.022B)\n+ RAFT QLoRA (vLLM bfloat16)"]
        B4 <-->|"Câu Toán"| B5["AST Python Calculator (0B)\n+ Numeric Fallback"]
        B4 --> B6["Output Guardrail + Web UI\n(Đáp án + Trích đoạn sách)"]
    end

    A4 -.->|"Đóng gói sẵn trong Docker"| B3
```

---

## 5. Bản đồ thư mục dự án (Phân biệt Lõi Sản phẩm vs Phòng Thí nghiệm)

### A. Nhóm Lõi Sản phẩm (Đã đóng gói vào Docker Hub `hoang30` & đẩy lên GitHub `AI4I-ICTU-QTECH`)
- `src/ingest/` — Số hóa, kiểm tra chất lượng, làm sạch, vá OCR, số hóa hình vẽ và chia chunk (`quality_gate.py`, `clean_and_patch.py`, `chunker.py`, `build_figures_kb.py`).
- `src/retrieval/` — Tách từ tiếng Việt + mã kỹ thuật (`tokenizer.py`), xây & truy xuất chỉ mục lai (`build_index.py`, `retriever.py`), khớp ảnh hình vẽ (`visual_matcher.py`), và **OCR ảnh chụp Google Meet (`screen_ocr.py`)**.
- `src/harness/` — Bộ não điều phối: phân loại 4 dạng (`router.py`), máy tính Python AST an toàn (`calculator.py`), luồng giải + `_match_numeric_option()` (`solver.py`).
- `src/api/server.py` — FastAPI + Web UI chuyên chiến Port **`9014`** (`/`, `/health`, `/solve`, `/solve_batch`, `/ocr_question`, `/match_figure`).
- `data/index/` (`bm25.pkl`, `faiss.index`, `meta.json`, `visual_figures.pkl`), `data/cleaned/parents.json`, `data/compiled/bus_comparison_and_formulas.md`, `data/compiled/figures_catalog.md` — Toàn bộ tri thức **1.185 chunks** & **125 hình vẽ** offline.
- `models_cache/Vietnamese_Embedding/`, `models_cache/Vietnamese_Reranker/`, `models_cache/qwen3_4b_2507_raft_lora/` (118 MB) — Trọng số & adapter offline.
- `Dockerfile`, `Dockerfile.vllm`, `docker-compose.yml`, `README.md`, `DEPLOY_OFFLINE.md`, `TECHNICAL_REPORT.md` — Hạ tầng nộp BTC.

### B. Nhóm Phòng Thí nghiệm (Chạy trên Kaggle/Colab, KHÔNG đóng gói vào Docker nhờ `.dockerignore`)
- `notebooks/` — Notebook chạy GPU miễn phí (số hóa PDF, VLM 125 hình vẽ, train RAFT QLoRA `Qwen3-4B`, chấm điểm 160 câu).
- `eval/` — Bộ test kiểm chứng (`btc_sample_10_shuffled.json`, `golden_set.json`, `blind_set_120.json`, `audit_qwen3_4b_forensic.py`, `test_webui_e2e.py`).
- `src/train/` & `data/train/raft_train_qwen3.jsonl` — Mã nguồn & 210 mẫu huấn luyện RAFT sạch (0% rò rỉ).

---

## 6. Lộ trình đọc bộ tài liệu `doc_plan/` cho cả đội

| Tài liệu | Nội dung chính | Ai nên đọc kỹ nhất? |
| :--- | :--- | :--- |
| [01_XU_LY_DU_LIEU_VA_CHIA_CHUNK.md](01_XU_LY_DU_LIEU_VA_CHIA_CHUNK.md) | Số hóa 271 trang PDF, vá 8 trang OCR, Compiled KB v2, **125 Hình vẽ VLM**, 1.185 chunks & chỉ mục SIFT | **Toàn đội** (đặc biệt phụ trách dữ liệu & báo cáo) |
| [02_LUONG_HE_THONG_VA_TRUY_XUAT_RAG.md](02_LUONG_HE_THONG_VA_TRUY_XUAT_RAG.md) | Truy vết 1 câu hỏi từ **chụp màn hình Meet `Ctrl+V` (OCR 0.25s)** → Router → Hybrid → Reranker → Python Sandbox → JSON | **Nhóm kỹ thuật / code** & người thuyết trình kiến trúc |
| [03_HUAN_LUYEN_RAFT_QLORA_VA_THUC_NGHIEM.md](03_HUAN_LUYEN_RAFT_QLORA_VA_THUC_NGHIEM.md) | Chuyển đổi sang **`Qwen3-4B-2507` (`5.16B ≤ 7B`)**, huấn luyện RAFT QLoRA, toàn bộ 9 vòng Ablation & **154/160 (96.25%)** | **Toàn đội** (phần ăn điểm nhất khi bảo vệ trước BGK) |
| [04_DONG_GOI_DOCKER_VA_VAN_HANH_OFFLINE.md](04_DONG_GOI_DOCKER_VA_VAN_HANH_OFFLINE.md) | Docker Hub **`hoang30`**, `docker-compose.yml` Port **`9014`**, test `--network none`, hướng dẫn vận hành Web UI ngày thi | **Người phụ trách triển khai & thao tác Web UI ngày 18/12** |
| [05_HOI_DAP_BAO_VE_VA_CHECKLIST_NGAY_THI.md](05_HOI_DAP_BAO_VE_VA_CHECKLIST_NGAY_THI.md) | 12 câu hỏi "xoáy" của BGK (gồm tổng 7B, OCR Meet, chống overfit) + Checklist nộp Form **14/12** & đấu đối kháng **18/12** | **Toàn đội** (đọc thuộc trước khi thi!) |
| [SLIDE_OUTLINE_ICTU_QTECH.md](SLIDE_OUTLINE_ICTU_QTECH.md) | Dàn ý chi tiết **12 slide** sẵn sàng đổ vào PowerPoint/Canva xuất `slide.pdf` | **Người thiết kế Slide & Thuyết trình** |
