import logging
from typing import List

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


async def get_embeddings(texts: List[str]) -> List[List[float]]:
    """
    批量调用 Embedding 服务将文本列表转换为向量列表。
    兼容 HuggingFace TEI 接口：POST /embed  {"inputs":[...], "truncate":true}
    响应格式：[[float, ...], ...]，与 texts 一一对应。
    """
    if not texts:
        return []

    all_vectors: List[List[float]] = []
    batch_size = settings.vector_batch_size

    headers: dict = {"Content-Type": "application/json"}
    if settings.vector_api_key:
        headers["Authorization"] = f"Bearer {settings.vector_api_key}"

    async with httpx.AsyncClient(timeout=settings.vector_timeout) as client:
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            resp = await client.post(
                f"{settings.vector_api_url}/embed",
                json={"inputs": batch, "truncate": True},
                headers=headers,
            )
            resp.raise_for_status()
            # TEI 响应直接是 List[List[float]]
            vectors = resp.json()
            all_vectors.extend(vectors)

    return all_vectors
