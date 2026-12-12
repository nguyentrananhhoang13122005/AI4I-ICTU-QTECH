# 00 — TỔNG QUAN DỰ ÁN & BẢN ĐỒ HỆ THỐNG (AI4INDUSTRY CHALLENGE 2026)

> **Tài liệu này dành cho toàn bộ thành viên trong đội** (cả nhóm CNTT lẫn Điện – Tự động hóa) để nắm trọn bức tranh dự án, hiểu rõ từng bước chúng ta đã làm, lý do kỹ thuật đằng sau mỗi quyết định, và cách hệ thống vận hành 100% offline.

---

## 1. Đề bài & Luật chơi bắt buộc của BTC

- **Nguồn tri thức duy nhất:** Cuốn *Giáo trình Mạng truyền thông công nghiệp* — PGS.TS. Hoàng Minh Sơn (NXB KH&KT, 2006, **271 trang bản scan**, 5 chương + Danh mục thuật ngữ). Thầy Đỗ Mạnh Quang (BTC) xác nhận: **"Tất cả câu hỏi (kể cả bảng biểu/hình vẽ) đều nằm trong sách"**.
- **4 dạng câu hỏi trắc nghiệm:**
  1. Tra cứu văn bản / bảng biểu / sơ đồ (1 đáp án đúng — `single`).
  2. Câu hỏi yêu cầu tính toán công thức / CRC / Parity / chu kỳ bus (`math`).
  3. Câu hỏi chọn nhiều đáp án (`multi`).
  4. Câu hỏi Đúng / Sai (`true_false`) và câu phủ định gài bẫy (`KHÔNG ĐÚNG / NGOẠI TRỪ`).
- **4 quy định sống còn (vi phạm = loại trực tiếp):**
  1. **Bắt buộc có kiến trúc RAG** (số hóa tài liệu → đánh chỉ mục → truy xuất → LLM suy luận).
  2. **LLM ≤ 7B tham số** (mã nguồn mở / open-weight; Slide 6 cho phép dùng bản gốc, lượng tử hóa và **fine-tune LoRA / QLoRA**).
  3. **Vận hành 100% Offline** lúc thi (cấm tuyệt đối gọi API cloud như OpenAI/Gemini/Claude hoặc kết nối Internet).
  4. **Giới hạn thời gian:** Tối đa **90 giây / câu hỏi** (thể thức đấu đối kháng Swiss Stage 4 bảng → Tứ kết → Bán kết → Chung kết).
- **Cơ cấu điểm:** **70%** Độ chính xác tập Private + **15%** Tốc độ & Độ ổn định + **10%** Báo cáo Kỹ thuật & Kiến trúc RAG + **5%** Tuân thủ thể lệ.
- **Mốc thời gian:** **16/12/2026** (nộp Báo cáo Kỹ thuật + mã nguồn/checkpoint kiểm tra hợp lệ) → **18/12/2026** (Thi chính thức) → **19/12/2026** (Trao giải).

---

## 2. Kết quả hiện tại của đội (Đo thực tế 100% Offline)

| Hạng mục | Baseline ban đầu | Phiên bản chốt cuối (`RAFT QLoRA v2 + Compiled KB v2`) | Mức cải thiện |
| :--- | :---: | :---: | :---: |
| **Retrieval Hit@1 / Hit@5 / Recall@10** | 76.7% / 96.7% / 100% | **80.0% / 100.0% / 100.0%** (MRR@10 = **0.8917**) | Hit@5 đạt tuyệt đối **100%** |
| **End-to-End Accuracy (30 câu Golden MCQ, `votes=1`)** | 25/30 (**83.3%**) | **29/30 (96.7%)** | **+13.4%** |
| **Độ chính xác từng dạng câu** | Single 91.7%, Math 87.5%, Multi 50.0%, TF 100% | **Single 100% (12/12), Multi 100% (6/6), TF 100% (4/4), Math 87.5% (7/8)** | 3/4 nhóm đạt **100%** |
| **Tốc độ TB / Max** *(trên 4-bit T4)* | 44.2s / 84.8s (`votes=3`) | **28.7s / 55.2s** (`votes=1`; trên `vLLM` thi thật dự kiến **6–10s**) | Nhanh gần gấp đôi, **< 90s** |
| **Kiểm chứng Docker `--network none`** | Chưa có | **PASS 100%** (`ai4i-rag-harness:2026`: Calculator 8/8, Retrieval 30/30, FastAPI OK) | Đảm bảo **5% Compliance** |

---

## 3. Toàn cảnh kiến trúc hệ thống (1 hình nhìn thấy tất cả)

```mermaid
flowchart LR
    subgraph G1["GIAI ĐOẠN 1: CHUẨN BỊ TRI THỨC (Làm 1 lần trước khi thi)"]
        direction TB
        A1["PDF Scan 271 trang"] --> A2["Số hóa OCR\n(marker-pdf)"]
        A2 --> A3["Quality Gate + Vá lỗi OCR\n8 trang công thức/bảng"]
        A3 --> A4["Chia Chunk Cha-Con\n+ Bảng tổng hợp Compiled KB v2"]
        A4 --> A5["Chỉ mục Offline\nBM25 + FAISS (1.070 đoạn)"]
    end

    subgraph G2["GIAI ĐOẠN 2: SUY LUẬN 100% OFFLINE (Chạy trong phòng thi)"]
        direction TB
        B1["Câu hỏi + A/B/C/D"] --> B2["Router 4 dạng câu\n(0 ms)"]
        B2 --> B3["Tìm kiếm lai BM25 + FAISS\n+ Reranker + Mở rộng trang cha"]
        B3 --> B4["Qwen2.5-7B-Instruct\n+ Adapter RAFT QLoRA v2"]
        B4 <-->|"Nếu là câu Toán"| B5["Máy tính Python Sandbox\n(13 hàm công thức sách)"]
        B4 --> B6["Output Guardrail\n(Kiểm tra JSON + Tự sửa)"]
        B6 --> B7["Đáp án cuối cùng\n(JSON chuẩn + Log)"]
    end

    A5 -.->|"Đóng gói sẵn vào Docker"| B3
```

---

## 4. Bản đồ thư mục dự án (Phân biệt Lõi Sản phẩm vs Phòng Thí nghiệm)

Khi nhìn cây thư mục `c:\Users\ADMIN\Desktop\hackathon\`, cả đội cần phân biệt rõ **2 nhóm file**:

### A. Nhóm Lõi Sản phẩm (ĐƯỢC đóng gói vào Docker nộp BTC)
- `src/ingest/` — Code số hóa, kiểm tra chất lượng, làm sạch, vá OCR và chia chunk (`quality_gate.py`, `clean_and_patch.py`, `chunker.py`).
- `src/retrieval/` — Code tách từ tiếng Việt + mã kỹ thuật, xây chỉ mục và truy xuất lai (`tokenizer.py`, `build_index.py`, `update_compiled_index.py`, `retriever.py`).
- `src/harness/` — Bộ não điều phối: phân loại câu hỏi (`router.py`), máy tính Python an toàn (`calculator.py`), luồng giải & kiểm tra đầu ra (`solver.py`).
- `src/api/server.py` & `scripts/predict.py` — Giao diện API FastAPI (`/health`, `/solve`, `/solve_batch`) và script dòng lệnh chạy batch câu hỏi của BTC.
- `data/index/` (`bm25.pkl`, `faiss.index`, `meta.json`), `data/cleaned/parents.json`, `data/compiled/bus_comparison_and_formulas.md` — Tri thức & chỉ mục 1.070 đoạn offline.
- `models_cache/Vietnamese_Embedding/`, `models_cache/Vietnamese_Reranker/`, `models_cache/qwen25_7b_raft_lora_v2/` — Trọng số model offline & adapter RAFT QLoRA v2 (155 MB).
- `Dockerfile`, `.dockerignore`, `docker-compose.yml`, `DEPLOY_OFFLINE.md`, `TECHNICAL_REPORT.md` — Hạ tầng đóng gói & báo cáo nộp BTC.

### B. Nhóm Phòng Thí nghiệm (KHÔNG vào Docker nhờ `.dockerignore`)
- `notebooks/` (`01`→`04`) — Notebook chạy mượn GPU miễn phí trên Google Colab / Kaggle (số hóa PDF, chấm điểm 6 vòng, huấn luyện QLoRA).
- `*.zip` (`ocr_output.zip`, `hackathon_bundle.zip`, `eval_results*.zip`, `qlora_results*.zip`) — File trung gian chuyển dữ liệu qua lại giữa máy cá nhân và Colab/Kaggle.
- `logs/` — Nhật ký chi tiết 6 vòng thử nghiệm dùng để phân tích lỗi và tổng hợp bảng Ablation trong Báo cáo Kỹ thuật.
- `data/train/raft_train.jsonl` & `src/train/` — Tập 206 mẫu huấn luyện RAFT sạch và code train QLoRA.

---

## 5. Lộ trình đọc bộ tài liệu `doc_plan/` cho cả đội

| Tài liệu | Nội dung chính | Ai nên đọc kỹ nhất? |
| :--- | :--- | :--- |
| [01_XU_LY_DU_LIEU_VA_CHIA_CHUNK.md](01_XU_LY_DU_LIEU_VA_CHIA_CHUNK.md) | Cách số hóa 271 trang PDF scan, vá lỗi OCR, Compiled KB v2, chia chunk Cha-Con | **Toàn đội** (đặc biệt thành viên phụ trách dữ liệu & báo cáo) |
| [02_LUONG_HE_THONG_VA_TRUY_XUAT_RAG.md](02_LUONG_HE_THONG_VA_TRUY_XUAT_RAG.md) | Truy vết chi tiết 1 câu hỏi đi qua từng module (Router → Hybrid → Reranker → Python Sandbox → JSON) | **Nhóm kỹ thuật / code** & người thuyết trình kiến trúc |
| [03_HUAN_LUYEN_RAFT_QLORA_VA_THUC_NGHIEM.md](03_HUAN_LUYEN_RAFT_QLORA_VA_THUC_NGHIEM.md) | Vì sao đã có RAG vẫn train RAFT QLoRA & Toàn bộ 6 vòng Ablation (cả thành công lẫn thất bại) | **Toàn đội** (phần ăn điểm nhất khi bảo vệ trước BGK) |
| [04_DONG_GOI_DOCKER_VA_VAN_HANH_OFFLINE.md](04_DONG_GOI_DOCKER_VA_VAN_HANH_OFFLINE.md) | Cách build, test `--network none`, chạy `docker-compose`, xuất file `.tar` nộp BTC | **Người phụ trách triển khai / cài máy ngày 18/12** |
| [05_HOI_DAP_BAO_VE_VA_CHECKLIST_NGAY_THI.md](05_HOI_DAP_BAO_VE_VA_CHECKLIST_NGAY_THI.md) | 10 câu hỏi "xoáy" của Ban Giám khảo + Checklist việc cần làm tới ngày 16/12 & 18/12 | **Toàn đội** (đọc trước buổi nộp bài & thi đấu) |
