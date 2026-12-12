import json
import os
import pickle
from pathlib import Path
from typing import Optional
import faiss
import numpy as np
from sentence_transformers import CrossEncoder, SentenceTransformer

from src.retrieval.tokenizer import normalize_nfc, tokenize_for_bm25

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.getenv("DATA_DIR", str(PROJECT_ROOT / "data")))
MODELS_DIR = Path(os.getenv("MODELS_DIR", str(PROJECT_ROOT / "models_cache")))

DEFAULT_INDEX_DIR = str(DATA_DIR / "index")
DEFAULT_PARENTS = str(DATA_DIR / "cleaned" / "parents.json")
DEFAULT_EMBEDDER_HF = "AITeamVN/Vietnamese_Embedding"
DEFAULT_RERANKER_HF = "AITeamVN/Vietnamese_Reranker"
CACHE_DIR = str(MODELS_DIR)


def _resolve_model(candidate: Optional[str], local_subdir: str, hf_repo_id: str, cache_dir: str) -> str:
    """Resolve model path across Windows, Colab Linux, and Docker offline containers."""
    if candidate and os.path.isdir(candidate):
        return candidate
    local_path = os.path.join(cache_dir, local_subdir)
    if os.path.isdir(local_path):
        return local_path
    return hf_repo_id


class HybridRetriever:
    """
    Production Offline Hybrid Retriever:
    - BM25 (Vietnamese segmented + technical tokens) + Dense FAISS
    - Option-Aware Multi-Query Fusion via RRF (k=60)
    - Optional Cross-Encoder Reranker
    - Parent expansion & Document Reordering (Lost-in-the-Middle defense)
    """

    def __init__(
        self,
        index_dir: str = DEFAULT_INDEX_DIR,
        parents_path: str = DEFAULT_PARENTS,
        embedding_model: Optional[str] = None,
        reranker_model: Optional[str] = None,
        use_reranker: bool = True,
        cache_dir: str = CACHE_DIR,
        device: Optional[str] = None,
    ):
        with open(os.path.join(index_dir, "meta.json"), "r", encoding="utf-8") as f:
            meta = json.load(f)
        self.chunks = meta["chunks"]
        self.embedding_model_name = _resolve_model(
            embedding_model or meta.get("embedding_model"),
            "Vietnamese_Embedding",
            DEFAULT_EMBEDDER_HF,
            cache_dir,
        )

        with open(os.path.join(index_dir, "bm25.pkl"), "rb") as f:
            self.bm25 = pickle.load(f)

        self.faiss_index = faiss.read_index(os.path.join(index_dir, "faiss.index"))
        self.embedder = SentenceTransformer(
            self.embedding_model_name,
            cache_folder=cache_dir,
            device=device,
        )

        with open(parents_path, "r", encoding="utf-8") as f:
            self.parents = json.load(f)

        self.reranker = None
        if use_reranker:
            resolved_reranker = _resolve_model(
                reranker_model,
                "Vietnamese_Reranker",
                DEFAULT_RERANKER_HF,
                cache_dir,
            )
            self.reranker = CrossEncoder(
                resolved_reranker,
                cache_folder=cache_dir,
                device=device,
            )

    def _search_single(self, query: str, top_n: int = 30, rrf_k: int = 60) -> dict[int, float]:
        q_norm = normalize_nfc(query)
        scores: dict[int, float] = {}

        # 1. BM25
        q_tokens = tokenize_for_bm25(q_norm)
        bm25_scores = self.bm25.get_scores(q_tokens)
        bm25_top = np.argsort(bm25_scores)[::-1][:top_n]
        for rank, idx in enumerate(bm25_top, start=1):
            if bm25_scores[idx] > 0:
                scores[int(idx)] = scores.get(int(idx), 0.0) + 1.0 / (rrf_k + rank)

        # 2. Dense FAISS
        q_emb = self.embedder.encode([q_norm], normalize_embeddings=True, convert_to_numpy=True).astype("float32")
        _, faiss_ids = self.faiss_index.search(q_emb, top_n)
        for rank, idx in enumerate(faiss_ids[0], start=1):
            if idx >= 0:
                scores[int(idx)] = scores.get(int(idx), 0.0) + 1.0 / (rrf_k + rank)

        return scores

    def retrieve(
        self,
        question: str,
        options: Optional[list[str]] = None,
        top_k: int = 6,
        candidate_k: int = 30,
        option_aware: bool = True,
        per_option_boost: bool = False,
        reorder_lost_in_middle: bool = True,
    ) -> list[dict]:
        """Retrieve top_k chunks using Option-Aware Hybrid Search + RRF + Reranker."""
        fused: dict[int, float] = {}

        # Main query: question
        q_scores = self._search_single(question, top_n=candidate_k)
        for idx, sc in q_scores.items():
            fused[idx] = fused.get(idx, 0.0) + 1.2 * sc

        # Option-aware query expansion (especially helpful for "Phát biểu nào đúng/sai?" & multi-select)
        option_top1_ids: list[int] = []
        if option_aware and options:
            opt_joined = " ".join(o for o in options if o)
            combo_query = f"{question} {opt_joined}"
            c_scores = self._search_single(combo_query, top_n=candidate_k)
            for idx, sc in c_scores.items():
                fused[idx] = fused.get(idx, 0.0) + 0.8 * sc

            # Per-option boost: prevents short/distinct entities (e.g. "C) FSK") from being crowded out
            if per_option_boost and len(options) >= 2:
                per_opt_k = max(6, candidate_k // 4)
                for opt in options:
                    opt_clean = opt.strip()
                    if len(opt_clean) >= 3:
                        o_scores = self._search_single(opt_clean, top_n=per_opt_k)
                        if o_scores:
                            best_opt_idx = max(o_scores.items(), key=lambda x: x[1])[0]
                            if best_opt_idx not in option_top1_ids:
                                option_top1_ids.append(best_opt_idx)
                        for idx, sc in o_scores.items():
                            fused[idx] = fused.get(idx, 0.0) + 0.35 * sc

        pool_k = max(candidate_k, 36) if per_option_boost else candidate_k
        ranked_ids = [idx for idx, _ in sorted(fused.items(), key=lambda x: x[1], reverse=True)[:pool_k]]
        for oid in option_top1_ids:
            if oid not in ranked_ids:
                ranked_ids.append(oid)

        # Cross-encoder rerank
        if self.reranker is not None and ranked_ids:
            rerank_query = normalize_nfc(question)
            if option_aware and options:
                rerank_query = f"{rerank_query} | " + " ; ".join(normalize_nfc(o) for o in options if o)
            pairs = [(rerank_query, self.chunks[idx]["text"]) for idx in ranked_ids]
            ce_scores = self.reranker.predict(pairs)
            score_map = {idx: float(sc) for idx, sc in zip(ranked_ids, ce_scores)}
            reranked = sorted(zip(ranked_ids, ce_scores), key=lambda x: float(x[1]), reverse=True)
            final_pairs = list(reranked[:top_k])

            # Guarantee per-option coverage even after cross-encoder reranking (crucial for multi-select!)
            if per_option_boost and option_top1_ids:
                present_ids = {idx for idx, _ in final_pairs}
                present_pages = {self.chunks[idx]["book_page"] for idx, _ in final_pairs}
                missing = [
                    oid for oid in option_top1_ids
                    if oid not in present_ids and self.chunks[oid]["book_page"] not in present_pages
                ]
                if missing:
                    keep_n = max(2, top_k - len(missing))
                    final_pairs = final_pairs[:keep_n] + [(oid, score_map.get(oid, 0.0)) for oid in missing[: top_k - keep_n]]
        else:
            final_pairs = [(idx, fused[idx]) for idx in ranked_ids[:top_k]]

        results = []
        for rank, (idx, score) in enumerate(final_pairs, start=1):
            ch = dict(self.chunks[idx])
            ch["score"] = float(score)
            ch["rank"] = rank
            results.append(ch)

        # Lost-in-the-Middle reordering: Top 1 first, Top 2 last, rest in middle
        if reorder_lost_in_middle and len(results) >= 3:
            results = [results[0]] + results[2:] + [results[1]]

        return results

    def get_chunks_by_book_page(self, book_page: int, max_chunks: int = 2) -> list[dict]:
        """Return figure chunk(s) first, then primary text chunk for an exact book_page."""
        fig_chunks = []
        other_chunks = []
        for ch in self.chunks:
            if ch.get("book_page") == book_page:
                item = dict(ch)
                item["score"] = 99.0
                if item.get("chunk_type") == "figure":
                    fig_chunks.append(item)
                else:
                    other_chunks.append(item)
        ordered = fig_chunks[:1] + other_chunks[: max(0, max_chunks - len(fig_chunks[:1]))]
        for rank, item in enumerate(ordered, start=1):
            item["rank"] = rank
        return ordered

    def format_context(self, retrieved_chunks: list[dict], use_parent_for_top1: bool = True, max_chars: int = 8500) -> str:
        """Format retrieved chunks into clean XML-tagged context within token budget."""
        blocks = []
        seen_parents = set()
        total = 0

        for i, ch in enumerate(retrieved_chunks):
            pid = ch["parent_id"]
            if ch.get("chunk_type") == "figure":
                # NEVER overwrite a digitized VLM figure description with the text-only parent page!
                content = ch["text"]
                src = f"Mô tả Hình vẽ — Trang sách {ch['book_page']}"
            elif use_parent_for_top1 and ch.get("rank") in (1, 2) and pid in self.parents and pid not in seen_parents:
                content = self.parents[pid]["text"]
                seen_parents.add(pid)
                src = f"Trang sách {ch['book_page']} (Full page)" if ch["book_page"] > 0 else "Bảng tổng hợp biên dịch"
            else:
                content = ch["text"]
                src = f"Trang sách {ch['book_page']}" if ch["book_page"] > 0 else "Bảng tổng hợp biên dịch"

            block = f"<doc id=\"{i+1}\" source=\"{src}\" protocol=\"{ch['protocol']}\">\n{content}\n</doc>"
            if total + len(block) > max_chars and blocks:
                break
            blocks.append(block)
            total += len(block)

        return "\n\n".join(blocks)
