import logging
from typing import Any, Dict, List

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


async def rerank(
    query: str,
    documents: List[Dict[str, Any]],
    top_k: int = 5,
) -> List[Dict[str, Any]]:
    """
    调用 Reranker 对候选集进行二次精排。
    若 reranker_enabled=false 或未配置 api_url，直接返回前 top_k 个结果（跳过重排）。
    """
    if not documents:
        return []

    if not settings.reranker_enabled or not settings.reranker_api_url:
        logger.debug("Reranker 未启用，跳过重排，直接返回 top_k 结果")
        return documents[:top_k]

    candidates = documents[: settings.reranker_candidates]
    doc_contents = [doc.get("content", "") for doc in candidates]

    async with httpx.AsyncClient(timeout=settings.reranker_timeout) as client:
        resp = await client.post(
            f"{settings.reranker_api_url}/v1/rerank",
            json={
                "model": settings.reranker_model,
                "query": query,
                "documents": doc_contents,
                "top_n": top_k,
            },
        )
        resp.raise_for_status()
        data = resp.json()

    results = data.get("results", [])
    reranked: List[Dict[str, Any]] = []
    for item in sorted(results, key=lambda x: x["relevance_score"], reverse=True):
        doc = dict(candidates[item["index"]])
        doc["score"] = round(float(item["relevance_score"]), 6)
        reranked.append(doc)

    return reranked[:top_k]
