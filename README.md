# ICTU.QTech — AI4Industry Challenge 2026 (Port 9014)

**Đội thi:** **ICTU.QTech** — Trường Đại học Công nghệ Thông tin và Truyền thông, Đại học Thái Nguyên  
**Đề tài:** Hệ thống Trợ lý Kỹ thuật Công nghiệp **100% Offline** ứng dụng **Multimodal Figure-Indexed Hybrid RAG**, **Máy tính Python Sandbox Cô lập** và **RAFT QLoRA** trên **Qwen3-4B-Instruct-2507** (**Tổng toàn bộ pipeline inference = `5.16B ≤ 7.0B`**).

---

## 1. Cam kết tuân thủ thể lệ BTC (Kiểm định hợp lệ)

| Thành phần chạy lúc Inference | Mô hình / Công cụ | Số tham số | Trạng thái |
| :--- | :--- | :---: | :---: |
| **Dense Embedding** | `AITeamVN/Vietnamese_Embedding` | `0.568B` | 100% Offline |
| **Cross-Encoder Reranker** | `AITeamVN/Vietnamese_Reranker` | `0.568B` | 100% Offline |
| **LLM + RAFT QLoRA Adapter** | `Qwen/Qwen3-4B-Instruct-2507` (Apache-2.0) + LoRA (`r=16`) | `4.022B` | 100% Offline |
| **Screen-Capture OCR (Meet)** | `Tesseract LSTM (vie+eng)` — tự tách 2 cột & sửa ký hiệu kỹ thuật | `0.002B` | 0 VRAM, ~0.25s CPU |
| **Visual Figure Matcher** | OpenCV SIFT + RANSAC Similarity (`estimateAffinePartial2D`) | `0B` | 0 VRAM, ~0.47s CPU |
| **Python Calculator Sandbox** | AST-restricted sandbox (13 công thức chuẩn giáo trình) | `0B` | Cô lập tuyệt đối |
| **TỔNG TOÀN BỘ PIPELINE** | **Toàn hệ thống từ input → output** | **`5.16B ≤ 7.0B`** | **Đạt 100% thể lệ BTC** |

- **100% Offline Runtime:** Khóa cứng `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, không gọi bất kỳ API thương mại/Cloud nào; đã kiểm chứng chạy `docker run --rm --network none hoang30/ictu-qtech-rag:2026` **PASS 100%**.
- **Preprocess (không tính vào 7B theo quy định BTC):** Số hóa 271/271 trang PDF scan (`marker-pdf`), vá ground-truth 8 trang công thức/bảng, biên soạn Compiled KB v2 và số hóa trọn bộ **125 Hình vẽ kỹ thuật** bằng VLM thành **1.185 chunks**.

---

## 2. Kết quả thực nghiệm LIVE trên 160 câu (100% Offline, `votes=1`, 0% rò rỉ dữ liệu)

| Bộ kiểm thử độc lập | Độ chính xác | Chi tiết theo 4 dạng đề |
| :--- | :---: | :--- |
| **10 câu Sample chính thức BTC** *(đã đảo ngẫu nhiên A/B/C/D)* | **`10/10 (100.0%)`** | Single `5/5`, Multi `2/2`, Math `1/1`, True/False `2/2` |
| **30 câu Golden Set** | **`30/30 (100.0%)`** | Single `12/12`, Multi `6/6`, Math `8/8`, True/False `4/4` |
| **120 câu Blind Test độc lập (30×4)** | **`114/120 (95.0%)`** | **Single `30/30 (100%)`**, **True/False `30/30 (100%)`**, **Math `28/30 (93.3%)`**, Multi `26/30 (86.7%)` |
| **TỔNG CỘNG 160 CÂU LIVE** | **`154/160 (96.25%)`** | **Single `47/47 (100%)`** · **True/False `36/36 (100%)`** · **Math `37/39 (94.9%)`** · **Multi `34/38 (89.5%)`** |

- **Kiểm định chống rò rỉ dữ liệu (`eval/audit_qwen3_4b_forensic.py`):** `0/160` câu trùng hoặc tương đồng cao với 210 mẫu huấn luyện RAFT (`avg_max_jaccard = 0.11–0.22`).
- **Kiểm chứng Screen-Capture OCR (110 ảnh giả lập Google Meet, 6 kiểu slide khó):** **`110/110 (100.0%)`** tách đúng đủ đáp án & khớp router, **`18/18 (100.0%)`** bảo toàn chính xác tuyệt đối chữ số câu Toán (~0.25s CPU, 0 VRAM).
- **Kiểm chứng Visual Figure Matching (OpenCV SIFT):** **`20/20 (100.0%)`** ảnh cắt sơ đồ (~0.47s CPU, 0 VRAM).
- **Tốc độ dự kiến trên NVIDIA L40 / A30 (`vLLM bfloat16 + --enable-prefix-caching`):** **~1.5–2.5 giây/câu** (chiếm ~8 GB VRAM).

---

## 3. Triển khai nhanh cho Ban Tổ Chức (1 lệnh duy nhất)

Toàn bộ chỉ mục (**1.185 chunks** + **Visual SIFT Index 115 trang hình**), trọng số Embedding/Reranker và adapter RAFT LoRA đã được đóng gói sẵn trong 2 Docker image công khai trên Docker Hub:
- `hoang30/ictu-qtech-vllm:2026`
- `hoang30/ictu-qtech-rag:2026`

```bash
docker-compose up -d
```

- **Web UI thi đấu (1 tab duy nhất):** `http://<server-ip>:9014/`
  - Hỗ trợ **dán ảnh chụp màn hình Google Meet `Ctrl+V`** 2 chế độ (`📝 OCR đọc chữ ~0.25s` mặc định & `🔍 Khớp hình vẽ trong sách ~0.47s`), **Quick-Paste** tách tự động câu hỏi + A/B/C/D (`Ctrl+Enter`), **tự ánh xạ Đúng/Sai → A/B**, và khung **📖 Xem trích đoạn giáo trình gốc** để đối chiếu trực tiếp.
- **Health check:** `GET http://<server-ip>:9014/health`
- **API:** `POST /solve`, `POST /solve_batch`, `POST /ocr_question`, `POST /match_figure`

---

## 4. Cấu trúc mã nguồn & Tài liệu dành cho Đồng đội

```text
├── docker-compose.yml              # File triển khai 1 chạm cho BTC (Port 9014)
├── Dockerfile                      # Image RAG Harness + Web UI + Index + Embedding/Reranker
├── Dockerfile.vllm                 # Image vLLM + adapter RAFT QLoRA (Qwen3-4B-Instruct-2507)
├── TECHNICAL_REPORT.md             # Báo cáo kỹ thuật chi tiết (nguồn xuất bản Word/PDF)
├── doc_plan/                       # Cẩm nang 6 phần cho đồng đội & Dàn ý 12 Slide thuyết trình
│   ├── 00_README_TONG_QUAN.md
│   ├── 01_XU_LY_DU_LIEU_VA_CHIA_CHUNK.md
│   ├── 02_LUONG_HE_THONG_VA_TRUY_XUAT_RAG.md
│   ├── 03_HUAN_LUYEN_RAFT_QLORA_VA_THUC_NGHIEM.md
│   ├── 04_DONG_GOI_DOCKER_VA_VAN_HANH_OFFLINE.md
│   ├── 05_HOI_DAP_BAO_VE_VA_CHECKLIST_NGAY_THI.md
│   └── SLIDE_OUTLINE_ICTU_QTECH.md # Kịch bản chi tiết 12 slide (xuất slide.pdf)
├── src/
│   ├── api/server.py               # FastAPI + Web UI Port 9014 (100% Offline)
│   ├── harness/                    # router.py, calculator.py (AST Sandbox), solver.py
│   ├── retrieval/                  # tokenizer.py, retriever.py, visual_matcher.py, screen_ocr.py
│   ├── ingest/                     # quality_gate.py, clean_and_patch.py, chunker.py, figures
│   └── train/                      # generate_raft_data.py, train_qlora.py
├── data/
│   ├── compiled/                   # Compiled KB v2 & 125 Hình vẽ số hóa (figures_catalog.md)
│   └── figures/figure_manifest.json
├── eval/                           # Bộ 160 câu kiểm thử & 5 lớp stress-test tự động
└── notebooks/                      # Notebook Kaggle tái lập VLM & RAFT QLoRA
```

---

## 5. Tài liệu bắt buộc đọc cho thành viên `ICTU.QTech` trước ngày thi 18/12
1. **Dựng Slide & Báo cáo Word (nộp 14/12):** Đọc `TECHNICAL_REPORT.md` và `doc_plan/SLIDE_OUTLINE_ICTU_QTECH.md`.
2. **Hiểu toàn bộ hệ thống & trả lời BGK:** Đọc lần lượt `doc_plan/00_README_TONG_QUAN.md` → `05_HOI_DAP_BAO_VE_VA_CHECKLIST_NGAY_THI.md`.
3. **Chiến thuật thi đấu 5 câu / trận (18/12):** AI trả lời trong ~2 giây → 1 bạn gõ/dán nhanh (`Ctrl+Enter`), 1 bạn mở khung **📖 Trích đoạn giáo trình gốc** & kết quả Python đối chiếu 5–10 giây rồi giơ tay chốt đáp án trước đối thủ!
