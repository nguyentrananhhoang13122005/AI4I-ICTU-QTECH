FROM python:3.10-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    HF_HUB_OFFLINE=1 \
    TRANSFORMERS_OFFLINE=1 \
    DATA_DIR=/app/data \
    MODELS_DIR=/app/models_cache \
    SELF_CONSISTENCY_VOTES=1 \
    USE_RERANKER=1 \
    LLM_BACKEND=openai \
    LOCAL_LLM_BASE_URL=http://ictu-qtech-vllm:8000/v1 \
    LOCAL_LLM_MODEL=qwen3-4b-raft

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# 100% Offline Vietnamese + English Screen-Capture OCR (~2M params = 0.002B, 0 VRAM, ~0.4s CPU)
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr tesseract-ocr-vie tesseract-ocr-eng \
    && pip install --no-cache-dir pytesseract>=0.3.10 \
    && rm -rf /var/lib/apt/lists/*

# Copy ONLY clean production code, pre-built offline indices, and offline weights
COPY src/ /app/src/
COPY scripts/ /app/scripts/
COPY eval/golden_set.json /app/eval/golden_set.json
COPY eval/test_calculator.py /app/eval/test_calculator.py
COPY eval/eval_retrieval.py /app/eval/eval_retrieval.py
COPY eval/eval_end2end.py /app/eval/eval_end2end.py
COPY data/index/ /app/data/index/
COPY data/cleaned/parents.json /app/data/cleaned/parents.json
COPY data/compiled/ /app/data/compiled/
COPY models_cache/Vietnamese_Embedding/ /app/models_cache/Vietnamese_Embedding/
COPY models_cache/Vietnamese_Reranker/ /app/models_cache/Vietnamese_Reranker/
COPY models_cache/qwen3_4b_2507_raft_lora/ /app/models_cache/qwen3_4b_2507_raft_lora/

EXPOSE 8080

CMD ["uvicorn", "src.api.server:app", "--host", "0.0.0.0", "--port", "8080"]
