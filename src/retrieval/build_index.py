import argparse
import json
import os
import pickle
import time
from pathlib import Path
import numpy as np
import faiss
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

from src.retrieval.tokenizer import normalize_nfc, tokenize_for_bm25

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.getenv("DATA_DIR", str(PROJECT_ROOT / "data")))
MODELS_DIR = Path(os.getenv("MODELS_DIR", str(PROJECT_ROOT / "models_cache")))

DEFAULT_CHUNKS = str(DATA_DIR / "cleaned" / "chunks.jsonl")
DEFAULT_INDEX_DIR = str(DATA_DIR / "index")
DEFAULT_MODEL = str(MODELS_DIR / "Vietnamese_Embedding")
CACHE_DIR = str(MODELS_DIR)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--chunks", default=DEFAULT_CHUNKS)
    parser.add_argument("--index_dir", default=DEFAULT_INDEX_DIR)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--batch_size", type=int, default=32)
    args = parser.parse_args()

    os.makedirs(args.index_dir, exist_ok=True)
    os.makedirs(CACHE_DIR, exist_ok=True)

    chunks = []
    with open(args.chunks, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                chunks.append(json.loads(line))
    print(f"Loaded {len(chunks)} child chunks from {args.chunks}")

    # 1. Build BM25 index
    t0 = time.time()
    tokenized_corpus = [tokenize_for_bm25(c["text"]) for c in chunks]
    bm25 = BM25Okapi(tokenized_corpus)
    with open(os.path.join(args.index_dir, "bm25.pkl"), "wb") as f:
        pickle.dump(bm25, f)
    print(f"[BM25] Built in {time.time() - t0:.2f}s")

    # 2. Build Dense FAISS index (normalized cosine similarity via IndexFlatIP)
    t1 = time.time()
    print(f"[Dense] Loading embedding model: {args.model} (cache: {CACHE_DIR})")
    embedder = SentenceTransformer(args.model, cache_folder=CACHE_DIR)
    texts = [normalize_nfc(c["text"]) for c in chunks]
    embeddings = embedder.encode(
        texts,
        batch_size=args.batch_size,
        normalize_embeddings=True,
        show_progress_bar=True,
        convert_to_numpy=True,
    ).astype("float32")

    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(embeddings)
    faiss.write_index(index, os.path.join(args.index_dir, "faiss.index"))
    print(f"[Dense] Built FAISS IndexFlatIP (n={index.ntotal}, dim={dim}) in {time.time() - t1:.2f}s")

    # 3. Save metadata
    meta = {
        "embedding_model": args.model,
        "num_chunks": len(chunks),
        "dim": dim,
        "chunks": chunks,
    }
    with open(os.path.join(args.index_dir, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False)
    print(f"[DONE] Saved Hybrid Index to {args.index_dir}")


if __name__ == "__main__":
    main()
