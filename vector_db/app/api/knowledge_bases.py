from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query

from app.middleware.auth import verify_api_key
from app.models.knowledge_base import CreateKnowledgeBaseRequest, UpdateKnowledgeBaseRequest
from app.services.knowledge_base_service import KnowledgeBaseService

router = APIRouter(prefix="/api/v1/knowledge-bases", tags=["knowledge-bases"])

# 模块级单例，避免重复初始化
_svc: KnowledgeBaseService | None = None


def _get_svc() -> KnowledgeBaseService:
    global _svc
    if _svc is None:
        _svc = KnowledgeBaseService()
    return _svc


@router.post("", dependencies=[Depends(verify_api_key)])
def create_knowledge_base(req: CreateKnowledgeBaseRequest):
    record = _get_svc().create(req)
    return {"code": 200, "message": "创建成功", "data": record}


@router.get("", dependencies=[Depends(verify_api_key)])
def list_knowledge_bases(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100, alias="page_size"),
):
    items, total = _get_svc().list_all(page, page_size)
    return {
        "code": 200,
        "message": "查询成功",
        "data": {"items": items, "total": total, "page": page, "page_size": page_size},
    }


@router.get("/{knowledge_base_id}", dependencies=[Depends(verify_api_key)])
def get_knowledge_base(knowledge_base_id: str):
    record = _get_svc().get(knowledge_base_id)
    if not record:
        raise HTTPException(status_code=404, detail="知识库不存在")
    return {"code": 200, "message": "查询成功", "data": record}


@router.put("/{knowledge_base_id}", dependencies=[Depends(verify_api_key)])
def update_knowledge_base(knowledge_base_id: str, req: UpdateKnowledgeBaseRequest):
    record = _get_svc().update(knowledge_base_id, req)
    if not record:
        raise HTTPException(status_code=404, detail="知识库不存在")
    return {"code": 200, "message": "更新成功", "data": record}


@router.delete("/{knowledge_base_id}", dependencies=[Depends(verify_api_key)])
def delete_knowledge_base(knowledge_base_id: str):
    ok = _get_svc().delete(knowledge_base_id)
    if not ok:
        raise HTTPException(status_code=404, detail="知识库不存在")
    now = datetime.now(timezone.utc).isoformat()
    return {
        "code": 200,
        "message": "删除成功",
        "data": {"knowledge_base_id": knowledge_base_id, "deleted_at": now},
    }
