"""
Fast Incremental Index Updater (100% Offline):
Reuses existing FAISS embeddings for unchanged textbook chunks (c_0001..c_1046)
and only encodes the Compiled KB chunks (chunk_type == 'compiled'), then rebuilds BM25 + meta.json.
"""

import json
import os
import pickle
import time
from pathlib import Path

import faiss
import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

from src.retrieval.tokenizer import normalize_nfc, tokenize_for_bm25

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CHUNKS_PATH = PROJECT_ROOT / "data" / "cleaned" / "chunks.jsonl"
INDEX_DIR = PROJECT_ROOT / "data" / "index"
MODEL_DIR = PROJECT_ROOT / "models_cache" / "Vietnamese_Embedding"


def main():
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"

    with open(CHUNKS_PATH, encoding="utf-8") as f:
        new_chunks = [json.loads(line) for line in f if line.strip()]

    with open(INDEX_DIR / "meta.json", encoding="utf-8") as f:
        old_meta = json.load(f)
    old_chunks = old_meta["chunks"]
    old_index = faiss.read_index(str(INDEX_DIR / "faiss.index"))

    # Reuse longest identical prefix of old chunks (text + table + compiled), only encode new/changed tail chunks
    reuse_n = 0
    for old_c, new_c in zip(old_chunks, new_chunks):
        if old_c["text"] == new_c["text"]:
            reuse_n += 1
        else:
            break

    print(f"[FAISS] Reusing {reuse_n} unchanged vectors; encoding {len(new_chunks) - reuse_n} new chunks...")
    t0 = time.time()
    kept_vecs = np.vstack([old_index.reconstruct(i) for i in range(reuse_n)]).astype("float32")

    embedder = SentenceTransformer(str(MODEL_DIR))
    new_texts = [normalize_nfc(c["text"]) for c in new_chunks[reuse_n:]]
    if new_texts:
        new_vecs = embedder.encode(
            new_texts,
            batch_size=16,
            normalize_embeddings=True,
            convert_to_numpy=True,
        ).astype("float32")
        all_vecs = np.vstack([kept_vecs, new_vecs]).astype("float32")
    else:
        all_vecs = kept_vecs
    new_index = faiss.IndexFlatIP(all_vecs.shape[1])
    new_index.add(all_vecs)
    faiss.write_index(new_index, str(INDEX_DIR / "faiss.index"))
    print(f"[FAISS] Updated index (n={new_index.ntotal}, dim={all_vecs.shape[1]}) in {time.time() - t0:.2f}s")

    # Rebuild BM25 on all 1,070 chunks
    t1 = time.time()
    tokenized = [tokenize_for_bm25(c["text"]) for c in new_chunks]
    bm25 = BM25Okapi(tokenized)
    with open(INDEX_DIR / "bm25.pkl", "wb") as f:
        pickle.dump(bm25, f)
    print(f"[BM25] Rebuilt in {time.time() - t1:.2f}s")

    with open(INDEX_DIR / "meta.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "embedding_model": "AITeamVN/Vietnamese_Embedding",
                "num_chunks": len(new_chunks),
                "dim": int(all_vecs.shape[1]),
                "chunks": new_chunks,
            },
            f,
            ensure_ascii=False,
        )
    print(f"[DONE] Updated {INDEX_DIR} cleanly!")


if __name__ == "__main__":
    main()
