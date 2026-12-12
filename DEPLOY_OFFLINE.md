# Hướng dẫn Triển khai & Kiểm chứng 100% Offline (AI4Industry Challenge 2026)

## 1. Thành phần đóng gói sạch trong Docker Image (`ai4i-rag-harness:2026`)
Nhờ file `.dockerignore`, toàn bộ file nháp/notebook/log thử nghiệm đều bị loại bỏ. Image sản phẩm chỉ chứa đúng các thành phần cần thiết:
- **Mã nguồn lõi (`src/`, `scripts/predict.py`):** Hybrid Retriever (BM25 + FAISS + Cross-Encoder Reranker), Router 4 dạng câu hỏi, Python Calculator Sandbox (13 hàm công thức chuẩn), FastAPI Server & CLI suy luận.
- **Tri thức & Chỉ mục Offline (`data/index/`, `data/cleaned/parents.json`, `data/compiled/`):** 1.070 đoạn con + 276 trang cha (271 trang giáo trình đã chuẩn hóa + Compiled KB v2).
- **Trọng số Offline (`models_cache/`):**
  - `AITeamVN/Vietnamese_Embedding` (đã cache cục bộ)
  - `AITeamVN/Vietnamese_Reranker` (đã cache cục bộ)
  - `qwen25_7b_raft_lora_v2` (Adapter RAFT QLoRA v2 cho `Qwen/Qwen2.5-7B-Instruct`, đạt **29/30 = 96.7%** trên Golden Set)

## 2. Build Docker Image
```bash
docker build -t ai4i-rag-harness:2026 .
```

## 3. Kiểm chứng 100% Offline không mạng (`--network none`)
```bash
# Kiểm tra Calculator Sandbox (8/8 unit tests) + Retrieval Hybrid Offline (Hit@5 = 100%)
docker run --rm --network none ai4i-rag-harness:2026 python eval/test_calculator.py
docker run --rm --network none ai4i-rag-harness:2026 python eval/eval_retrieval.py --no_reranker
```

## 4. Triển khai thi đấu trên máy GPU của BTC (`docker-compose.yml` — mạng `internal: true`, 0% Internet)
1. Đặt trọng số gốc `Qwen/Qwen2.5-7B-Instruct` tại `./models_cache/Qwen2.5-7B-Instruct` (tải trước ở giai đoạn chuẩn bị).
2. Khởi chạy toàn bộ hệ thống (`vLLM` + `RAFT LoRA v2` + `RAG Harness API`):
   ```bash
   docker compose up -d
   ```
3. Kiểm tra sức khỏe dịch vụ:
   ```bash
   curl http://127.0.0.1:8080/health
   # {"status":"ok","offline":true}
   ```
4. Chạy suy luận hàng loạt trên tập câu hỏi của BTC (JSON/JSONL):
   ```bash
   docker exec -i ai4i-rag-harness python scripts/predict.py \
       --input /app/eval/golden_set.json \
       --output /tmp/predictions.json \
       --api_url http://127.0.0.1:8080/solve
   ```

## 5. Xuất file `.tar` để nộp BTC (nếu BTC yêu cầu nộp Docker image offline)
```bash
docker save -o ai4i-rag-harness-2026.tar ai4i-rag-harness:2026
# Trên máy thi BTC:
docker load -i ai4i-rag-harness-2026.tar
```
