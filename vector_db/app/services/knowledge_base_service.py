import logging
import uuid
from datetime import datetime, timezone
from typing import Optional, Tuple

from app.config import settings
from app.models.knowledge_base import (
    ChunkingConfig,
    CreateKnowledgeBaseRequest,
    IndexConfig,
    UpdateKnowledgeBaseRequest,
)
from app.repositories.opensearch_repo import OpenSearchRepository

logger = logging.getLogger(__name__)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class KnowledgeBaseService:
    def __init__(self) -> None:
        self.repo = OpenSearchRepository()

    def create(self, req: CreateKnowledgeBaseRequest) -> dict:
        kb_id = str(uuid.uuid4())
        chunking_cfg = req.chunking_config or ChunkingConfig()
        index_cfg = req.config or IndexConfig()
        now = _now()

        record = {
            "knowledge_base_id": kb_id,
            "knowledge_base_name": req.name,
            "description": req.description,
            "vector_dimension": settings.vector_dimension,
            "chunking_config": chunking_cfg.model_dump(),
            "index_config": index_cfg.model_dump(),
            "created_at": now,
            "updated_at": now,
            "status": "active",
        }

        self.repo.create_kb_index(kb_id, settings.vector_dimension, index_cfg.model_dump())
        self.repo.save_kb_meta(record)
        logger.info("Created knowledge base: %s", kb_id)
        return record

    def get(self, kb_id: str) -> Optional[dict]:
        record = self.repo.get_kb_meta(kb_id)
        if not record:
            return None
        record["document_count"] = self.repo.get_document_count(kb_id)
        return record

    def list_all(self, page: int, page_size: int) -> Tuple[list, int]:
        items, total = self.repo.list_kb_meta(page, page_size)
        for item in items:
            item["document_count"] = self.repo.get_document_count(item["knowledge_base_id"])
        return items, total

    def update(self, kb_id: str, req: UpdateKnowledgeBaseRequest) -> Optional[dict]:
        updates: dict = {"updated_at": _now()}
        if req.name is not None:
            updates["knowledge_base_name"] = req.name
        if req.description is not None:
            updates["description"] = req.description
        return self.repo.update_kb_meta(kb_id, updates)

    def delete(self, kb_id: str) -> bool:
        if not self.repo.get_kb_meta(kb_id):
            return False
        self.repo.delete_kb_index(kb_id)
        self.repo.delete_kb_meta(kb_id)
        logger.info("Deleted knowledge base: %s", kb_id)
        return True
