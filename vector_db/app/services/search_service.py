import asyncio
import logging
from typing import Any, Dict, List

from app.config import settings
from app.repositories.opensearch_repo import OpenSearchRepository
from app.vectorization.embedder import get_embeddings
from app.vectorization.reranker import rerank

logger = logging.getLogger(__name__)


class SearchService:
    def __init__(self) -> None:
        self.repo = OpenSearchRepository()

    async def vector_search(
        self,
        kb_id: str,
        query: str,
        max_results: int,
        min_score: float,
        filters: Dict,
    ) -> List[Dict]:
        vectors = await get_embeddings([query])
        query_vector = vectors[0]

        candidates_k = max(max_results * 10, settings.reranker_candidates)
        raw = await asyncio.to_thread(
            self.repo.vector_search, kb_id, query_vector, candidates_k, min_score, filters
        )
        if not raw:
            return []

        for r in raw:
            r["score"] = round(float(r.pop("_score", 0)), 6)

        return await rerank(query, raw, top_k=max_results)

    async def keyword_search(
        self,
        kb_id: str,
        query: str,
        max_results: int,
        operator: str,
        filters: Dict,
    ) -> List[Dict]:
        candidates_k = max(max_results * 10, settings.reranker_candidates)
        raw = await asyncio.to_thread(
            self.repo.keyword_search, kb_id, query, candidates_k, operator, filters
        )
        if not raw:
            return []

        for r in raw:
            r["score"] = round(float(r.pop("_score", 0)), 6)

        return await rerank(query, raw, top_k=max_results)

    async def hybrid_search(
        self,
        kb_id: str,
        query: str,
        max_results: int,
        vector_weight: float,
        keyword_weight: float,
        filters: Dict,
        sort_by: str,
        sort_order: str,
    ) -> List[Dict]:
        vectors = await get_embeddings([query])
        query_vector = vectors[0]

        candidates_k = max(max_results * 10, settings.reranker_candidates)

        # ── 并行双路召回 ─────────────────────────────────────────────
        vector_raw, keyword_raw = await asyncio.gather(
            asyncio.to_thread(
                self.repo.vector_search, kb_id, query_vector, candidates_k, 0.0, filters
            ),
            asyncio.to_thread(
                self.repo.keyword_search, kb_id, query, candidates_k, "or", filters
            ),
        )

        # ── 归一化分数 ───────────────────────────────────────────────
        def normalize(results: List[Dict]) -> Dict[str, float]:
            if not results:
                return {}
            scores = [r.get("_score", 0.0) for r in results]
            lo, hi = min(scores), max(scores)
            if hi == lo:
                return {r["document_id"]: 1.0 for r in results}
            return {r["document_id"]: (r["_score"] - lo) / (hi - lo) for r in results}

        v_scores = normalize(vector_raw)
        k_scores = normalize(keyword_raw)

        # ── 合并去重 + 加权融合 ──────────────────────────────────────
        all_docs: Dict[str, Any] = {}
        for r in vector_raw:
            all_docs[r["document_id"]] = r
        for r in keyword_raw:
            if r["document_id"] not in all_docs:
                all_docs[r["document_id"]] = r

        fused: List[Dict] = []
        for doc_id, doc in all_docs.items():
            final_score = (
                vector_weight * v_scores.get(doc_id, 0.0)
                + keyword_weight * k_scores.get(doc_id, 0.0)
            )
            doc_copy = {k: v for k, v in doc.items() if k != "_score"}
            doc_copy["score"] = round(final_score, 6)
            fused.append(doc_copy)

        # ── 融合排序 ─────────────────────────────────────────────────
        if sort_by == "score":
            fused.sort(key=lambda x: x["score"], reverse=(sort_order == "desc"))
        elif sort_by == "created_at":
            fused.sort(key=lambda x: x.get("created_at", ""), reverse=(sort_order == "desc"))

        # ── Reranker 精排 ────────────────────────────────────────────
        candidates = fused[: settings.reranker_candidates]
        return await rerank(query, candidates, top_k=max_results)
