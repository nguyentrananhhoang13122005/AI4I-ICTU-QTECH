# Hướng dẫn Triển khai & Kiểm chứng 100% Offline — Đội `ICTU.QTech` (Port `9014`)

## 1. Thành phần đóng gói tự khép kín trên Docker Hub (`hoang30`)
Toàn bộ trọng số, chỉ mục và mã nguồn lõi đều được đóng gói sẵn trong **2 Docker image công khai** (tổng pipeline inference = **`5.16B ≤ 7.0B`**, 0% kết nối Internet lúc chạy):
- **`hoang30/ictu-qtech-vllm:2026` (`Dockerfile.vllm`):**
  - `vLLM` (`bfloat16`, `--enable-prefix-caching`) + `Qwen/Qwen3-4B-Instruct-2507` (`4.022B`, Non-Thinking, Apache-2.0) + adapter **RAFT QLoRA (`qwen3_4b_2507_raft_lora`, 118 MB)** đóng gói sẵn.
- **`hoang30/ictu-qtech-rag:2026` (`Dockerfile`):**
  - Mã nguồn lõi (`src/`): Hybrid Retriever (BM25 + FAISS + Reranker), Router 4 dạng, AST Python Calculator Sandbox (13 hàm công thức), **OpenCV SIFT Visual Matcher (`0B`)**, **Tesseract Screen-Capture OCR (`vie+eng`, `0.002B`)**, FastAPI + Web UI Port **`9014`**.
  - Tri thức & Chỉ mục Offline (`data/`): **1.185 chunks** (271 trang giáo trình + Compiled KB v2 + 125 Hình vẽ VLM) + `visual_figures.pkl` (115 trang hình, 20.9 MB).
  - Trọng số Offline (`models_cache/`): `AITeamVN/Vietnamese_Embedding` (`0.568B`) & `AITeamVN/Vietnamese_Reranker` (`0.568B`).

## 2. Triển khai 1 chạm trên Server GPU BTC (L40 48GB / A30 24GB)
```bash
docker compose pull
docker compose up -d
curl http://127.0.0.1:9014/health
# {"status":"ok","offline":true,...}
```
- Truy cập Web UI thi đấu (1 tab trình duyệt duy nhất): **`http://<IP_SERVER>:9014/`**
- Mạng nội bộ `offline_net` đặt `internal: true`, khóa cứng `HF_HUB_OFFLINE=1` và `TRANSFORMERS_OFFLINE=1`.

## 3. Kiểm chứng 100% Offline không mạng (`--network none`)
```bash
docker run --rm --network none hoang30/ictu-qtech-rag:2026 python eval/test_calculator.py
docker run --rm --network none hoang30/ictu-qtech-rag:2026 python eval/eval_retrieval.py --no_reranker --device cpu
docker run --rm --network none hoang30/ictu-qtech-rag:2026 python eval/test_webui_e2e.py
```
Kết quả kiểm chứng thực tế trên image `hoang30/ictu-qtech-rag:2026`:
- Calculator Sandbox: **`8/8 PASS`**
- Hybrid Retrieval: **`Hit@1 = 86.7% | Hit@5 = 100.0% | MRR@10 = 0.9250`**
- OpenCV SIFT Visual Matching: **`20/20 (100.0%)`** (~0.47s CPU)
- Screen-Capture OCR (Google Meet): **`110/110 (100.0%)`** tách đáp án & router, **`18/18 (100.0%)`** chữ số câu Toán (~0.25s CPU)
- Web UI E2E: **`7/7 PASS`**
