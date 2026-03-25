from fastapi import APIRouter, Depends, HTTPException

from app.middleware.auth import verify_api_key
from app.models.search import HybridSearchRequest, KeywordSearchRequest, VectorSearchRequest
from app.services.search_service import SearchService

router = APIRouter(prefix="/api/v1/knowledge-bases", tags=["search"])

_svc: SearchService | None = None


def _get_svc() -> SearchService:
    global _svc
    if _svc is None:
        _svc = SearchService()
    return _svc


@router.post(
    "/{knowledge_base_id}/search/vector",
    dependencies=[Depends(verify_api_key)],
)
async def vector_search(knowledge_base_id: str, req: VectorSearchRequest):
    filters = {
        "filter": req.filter,
        "bool_filter": req.bool_filter,
        "range_filter": req.range_filter,
    }
    results = await _get_svc().vector_search(
        knowledge_base_id, req.query, req.max_results, req.min_score, filters
    )
    return {
        "code": 200,
        "message": "查询成功",
        "data": {"items": results, "total": len(results)},
    }


@router.post(
    "/{knowledge_base_id}/search/keyword",
    dependencies=[Depends(verify_api_key)],
)
async def keyword_search(knowledge_base_id: str, req: KeywordSearchRequest):
    filters = {
        "filter": req.filter,
        "bool_filter": req.bool_filter,
        "range_filter": req.range_filter,
    }
    results = await _get_svc().keyword_search(
        knowledge_base_id, req.query, req.max_results, req.operator, filters
    )
    return {
        "code": 200,
        "message": "查询成功",
        "data": {"items": results, "total": len(results)},
    }


@router.post(
    "/{knowledge_base_id}/search/hybrid",
    dependencies=[Depends(verify_api_key)],
)
async def hybrid_search(knowledge_base_id: str, req: HybridSearchRequest):
    filters = {
        "filter": req.filter,
        "bool_filter": req.bool_filter,
        "range_filter": req.range_filter,
    }
    results = await _get_svc().hybrid_search(
        knowledge_base_id,
        req.query,
        req.max_results,
        req.vector_weight,
        req.keyword_weight,
        filters,
        req.sort_by,
        req.sort_order,
    )
    return {
        "code": 200,
        "message": "查询成功",
        "data": {"items": results, "total": len(results)},
    }
