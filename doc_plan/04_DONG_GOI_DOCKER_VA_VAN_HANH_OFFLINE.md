# 04 — ĐÓNG GÓI DOCKER HUB (`hoang30`), PORT `9014` & VẬN HÀNH 100% OFFLINE

> Tài liệu này hướng dẫn **đóng gói 2 Docker image công khai trên Docker Hub (`hoang30`)**, quy trình BTC kéo về chạy trên Server GPU (**L40 48GB / A30 24GB**) với Port **`9014`**, và **cách thao tác Web UI siêu tốc trong ngày thi 18/12**.

---

## 1. Cấu trúc 2 Docker Image tự khép kín (`docker-compose.yml`)

```mermaid
flowchart LR
    USER["Đội thi / BGK (1 Tab trình duyệt duy nhất)"] -->|"HTTP :9014\nWeb UI + /health + /solve\n+ /ocr_question + /match_figure"| C2

    subgraph NET["Docker Network: offline_net (internal: true — CHẶN 100% INTERNET)"]
        C2["Container 2: hoang30/ictu-qtech-rag:2026\n(1.185 chunks + Embed 0.568B + Rerank 0.568B\n+ Tesseract OCR 0.002B + SIFT 0B + AST Calc 0B)"] <-->|"HTTP nội bộ\nhttp://vllm:8000/v1"| C1["Container 1: hoang30/ictu-qtech-vllm:2026\n(vLLM bfloat16 + Qwen3-4B-Instruct-2507\n+ Adapter qwen3_4b_2507_raft_lora 118 MB)"]
    end
```

### Image 1: `hoang30/ictu-qtech-vllm:2026` (`Dockerfile.vllm`)
- Đóng gói sẵn trọng số gốc `Qwen/Qwen3-4B-Instruct-2507` (`4.022B`, Non-Thinking, Apache-2.0) + adapter **RAFT QLoRA (`qwen3_4b_2507_raft_lora`, 118 MB)** ngay bên trong image.
- Cấu hình tối ưu cho GPU **L40 (48 GB) / A30 (24 GB)** của BTC:
  - `--dtype bfloat16` (nguyên bản không hao hụt nén 4-bit)
  - `--enable-prefix-caching` (tái sử dụng KV-cache system prompt, giảm latency mạnh)
  - `--enable-lora --lora-modules qwen3-4b-raft=/models/raft_lora`
  - `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`.

### Image 2: `hoang30/ictu-qtech-rag:2026` (`Dockerfile`)
- Chỉ chứa lõi sản phẩm sạch (nhờ `.dockerignore` loại bỏ `*.zip`, `notebooks/`, `logs/`):
  - `/app/src/` — Toàn bộ RAG, Router, AST Calculator Sandbox, Visual SIFT Matcher, Screen-Capture OCR, FastAPI Web UI Port **`9014`**.
  - `/app/data/index/` — Chỉ mục **1.185 chunks** (`bm25.pkl`, `faiss.index`, `meta.json`) + **Chỉ mục hình vẽ SIFT (`visual_figures.pkl`, 20.9 MB)** + `parents.json` + Compiled KB v2 + `figures_catalog.md`.
  - `/app/models_cache/Vietnamese_Embedding/` (`0.568B`) & `/app/models_cache/Vietnamese_Reranker/` (`0.568B`) + `sentencepiece`.
  - `tesseract-ocr` + `tesseract-ocr-vie` + `tesseract-ocr-eng` (`0.002B`, CPU, 0 VRAM).
  - Khóa cứng `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `SELF_CONSISTENCY_VOTES=1`.

---

## 2. Kết quả kiểm chứng 100% Offline với `--network none`

Toàn bộ image `hoang30/ictu-qtech-rag:2026` (`sha256:9dc0d5e5...`) đã được chạy kiểm thử trực tiếp trong container **cắt mạng hoàn toàn (`--network none`)**:
- **AST Python Calculator:** `8/8 PASS` (kể cả chặn `import`, chặn `while` vòng lặp vô hạn).
- **Hybrid Retrieval + Cross-Encoder Reranker (`sentencepiece`):** `30/30` (Hit@1 **86.7%**, Hit@5 **100.0%**, MRR@10 **0.9250**).
- **OpenCV SIFT Visual Figure Matching:** **`20/20 (100.0%)`** ảnh cắt sơ đồ (~0.47s CPU).
- **Screen-Capture OCR (Tesseract `vie+eng`):** **`110/110 (100.0%)`** tách đáp án & router qua 6 kiểu slide Google Meet khó, **`18/18 (100.0%)`** chữ số toán học (~0.25s CPU).
- **FastAPI Web UI E2E (`eval/test_webui_e2e.py`):** **`7/7 PASS`**, JS `node --check` 0 lỗi cú pháp.

---

## 3. Lệnh triển khai cho BTC (1 lệnh duy nhất)

Trên máy chủ GPU của BTC (sau khi tải file `docker-compose.yml` từ Form nộp bài / GitHub `AI4I-ICTU-QTECH`):
```bash
docker compose pull
docker compose up -d
curl http://127.0.0.1:9014/health
```
- Mở trình duyệt truy cập **`http://<IP_SERVER_BTC>:9014`** (hoặc `http://127.0.0.1:9014`).
- Khi `GET /health` trả về `{"status": "ok", "offline": true, ...}` là hệ thống sẵn sàng thi đấu!

---

## 4. Quy trình thao tác Web UI Port `9014` trong ngày thi 18/12 (Siêu tốc để giơ tay trước!)

1. **Chuẩn bị trước trận:** Mở đúng **1 tab trình duyệt** vào Web UI Port `9014` (theo quy định BTC share 1 tab), đảm bảo chế độ dán ảnh đang chọn mặc định **`📝 OCR đọc chữ câu hỏi Meet`**.
2. **Khi BTC chiếu câu hỏi lên Google Meet:**
   - **Bước A (1–2 giây):** Bấm **`Win + Shift + S`**, khoanh vùng câu hỏi + các phương án A/B/C/D (không cần khoanh thanh tiêu đề thừa nếu tiện).
   - **Bước B (0.25 giây):** Click vào Web UI và nhấn **`Ctrl + V`** → Hệ thống OCR offline tự đọc và điền sẵn vào ô **Quick-Paste** (tự tách 2 cột ngang, tự sửa `C.`, `µs`, Dark Mode...).
   - **Bước C (1–2 giây):** Liếc nhanh 1 lượt xem các con số/số mũ đã chuẩn chưa (sửa tay ngay nếu ảnh quá mờ) → nhấn **`Ctrl + Enter`**!
   - **Bước D (~2 giây trên L40/A30):** Web UI hiển thị to rõ **Đáp án chốt** + **Trang sách** + **Kết quả Python** + **📖 Xem trích đoạn giáo trình gốc** → **Giơ tay trả lời ngay lập tức!**
3. **Nếu câu hỏi có kèm hình vẽ/sơ đồ không ghi tên hình:**
   - Chuyển công tắc dán ảnh sang **`🔍 Khớp hình vẽ trong sách`** → chụp mỗi phần hình vẽ (`Win + Shift + S`) → `Ctrl + V` → hệ thống nhận diện `Hình X.Y — Trang sách Z` trong **0.47s** và tự chèn vào câu hỏi!
