from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.middleware.auth import verify_api_key
from app.models.document import CreateDocumentRequest, UpdateDocumentRequest
from app.services.document_service import DocumentService

router = APIRouter(prefix="/api/v1/knowledge-bases", tags=["documents"])

_svc: DocumentService | None = None


def _get_svc() -> DocumentService:
    global _svc
    if _svc is None:
        _svc = DocumentService()
    return _svc


@router.post(
    "/{knowledge_base_id}/document/create_by_text",
    dependencies=[Depends(verify_api_key)],
)
async def create_document(knowledge_base_id: str, req: CreateDocumentRequest):
    result = await _get_svc().create(knowledge_base_id, req)
    return {"code": 200, "message": "创建成功", "data": result}


@router.put(
    "/{knowledge_base_id}/document/update_by_text",
    dependencies=[Depends(verify_api_key)],
)
async def update_document(knowledge_base_id: str, req: UpdateDocumentRequest):
    result = await _get_svc().update(knowledge_base_id, req.document_id, req)
    if result is None:
        raise HTTPException(status_code=404, detail="文档不存在")
    return {"code": 200, "message": "更新成功", "data": result}


@router.get(
    "/{knowledge_base_id}/document/{document_id}",
    dependencies=[Depends(verify_api_key)],
)
def get_document(knowledge_base_id: str, document_id: str):
    doc = _get_svc().get(knowledge_base_id, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")
    return {"code": 200, "message": "查询成功", "data": doc}


@router.delete(
    "/{knowledge_base_id}/document/{document_id}",
    dependencies=[Depends(verify_api_key)],
)
def delete_document(knowledge_base_id: str, document_id: str):
    deleted_count = _get_svc().delete(knowledge_base_id, document_id)
    if deleted_count is None:
        raise HTTPException(status_code=404, detail="文档不存在")
    now = datetime.now(timezone.utc).isoformat()
    return {
        "code": 200,
        "message": "删除成功",
        "data": {
            "document_id": document_id,
            "deleted_chunk_count": deleted_count,
            "deleted_at": now,
        },
    }


@router.get(
    "/{knowledge_base_id}/documents",
    dependencies=[Depends(verify_api_key)],
)
def list_documents(
    knowledge_base_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    doc_name: Optional[str] = Query(default=None, description="doc_name 模糊搜索"),
    sort_by: str = Query(default="created_at"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
):
    docs, total = _get_svc().list_documents(
        knowledge_base_id, page, page_size, doc_name, sort_by, sort_order
    )
    return {
        "code": 200,
        "message": "查询成功",
        "data": {"items": docs, "total": total, "page": page, "page_size": page_size},
    }
