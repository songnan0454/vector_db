import logging
import uuid
from datetime import datetime, timezone
from typing import Optional, Tuple

from app.models.document import CreateDocumentRequest, UpdateDocumentRequest
from app.models.knowledge_base import ChunkingConfig
from app.repositories.opensearch_repo import OpenSearchRepository
from app.vectorization.chunker import split_text
from app.vectorization.embedder import get_embeddings

logger = logging.getLogger(__name__)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class DocumentService:
    def __init__(self) -> None:
        self.repo = OpenSearchRepository()

    def _get_chunking_config(self, kb_id: str) -> ChunkingConfig:
        record = self.repo.get_kb_meta(kb_id)
        if record and record.get("chunking_config"):
            return ChunkingConfig(**record["chunking_config"])
        return ChunkingConfig()

    async def create(self, kb_id: str, req: CreateDocumentRequest) -> dict:
        doc_id = str(uuid.uuid4())
        now = _now()
        chunking_cfg = self._get_chunking_config(kb_id)

        # ── 原始文档记录（is_chunk=False，不含 content_vector）─────────
        parent_doc = {
            "document_id": doc_id,
            "parent_document_id": None,
            "is_chunk": False,
            "chunk_index": None,
            "knowledge_base_id": kb_id,
            "title": req.title,
            "doc_name": req.doc_name,
            "content": req.content,
            "metadata": req.metadata or {},
            "created_at": now,
            "updated_at": now,
        }

        chunks_data: list = []

        if req.auto_vectorize:
            chunk_texts = split_text(
                req.content,
                max_length=chunking_cfg.chunk_max_length,
                overlap_length=chunking_cfg.chunk_overlap_length,
                delimiter=chunking_cfg.chunk_delimiter,
                enable_preprocessing=chunking_cfg.enable_text_preprocessing,
            )
            vectors = await get_embeddings(chunk_texts)

            for i, (chunk_text, vector) in enumerate(zip(chunk_texts, vectors)):
                chunks_data.append(
                    {
                        "document_id": str(uuid.uuid4()),
                        "parent_document_id": doc_id,
                        "is_chunk": True,
                        "chunk_index": i,
                        "knowledge_base_id": kb_id,
                        "title": req.title,
                        "doc_name": req.doc_name,
                        "content": chunk_text,
                        "content_vector": vector,
                        "metadata": req.metadata or {},
                        "created_at": now,
                        "updated_at": now,
                    }
                )

        self.repo.index_document(kb_id, parent_doc)
        if chunks_data:
            self.repo.bulk_index_chunks(kb_id, chunks_data)

        logger.info("Created document %s with %d chunks in KB %s", doc_id, len(chunks_data), kb_id)
        return {"document_id": doc_id, "chunk_count": len(chunks_data), "created_at": now}

    async def update(self, kb_id: str, doc_id: str, req: UpdateDocumentRequest) -> Optional[dict]:
        existing = self.repo.get_document(kb_id, doc_id)
        if not existing or existing.get("is_chunk"):
            return None

        now = _now()
        chunking_cfg = self._get_chunking_config(kb_id)

        new_content = req.content if req.content is not None else existing["content"]
        new_title = req.title if req.title is not None else existing["title"]
        new_doc_name = req.doc_name if req.doc_name is not None else existing["doc_name"]
        new_metadata = req.metadata if req.metadata is not None else existing.get("metadata", {})

        if req.content is not None and req.auto_vectorize:
            # 内容变更：重新分块向量化，完整替换
            self.repo.delete_document_and_chunks(kb_id, doc_id)

            chunk_texts = split_text(
                new_content,
                max_length=chunking_cfg.chunk_max_length,
                overlap_length=chunking_cfg.chunk_overlap_length,
                delimiter=chunking_cfg.chunk_delimiter,
                enable_preprocessing=chunking_cfg.enable_text_preprocessing,
            )
            vectors = await get_embeddings(chunk_texts)

            parent_doc = {
                **existing,
                "title": new_title,
                "doc_name": new_doc_name,
                "content": new_content,
                "metadata": new_metadata,
                "updated_at": now,
            }
            chunks_data = [
                {
                    "document_id": str(uuid.uuid4()),
                    "parent_document_id": doc_id,
                    "is_chunk": True,
                    "chunk_index": i,
                    "knowledge_base_id": kb_id,
                    "title": new_title,
                    "doc_name": new_doc_name,
                    "content": chunk_text,
                    "content_vector": vector,
                    "metadata": new_metadata,
                    "created_at": existing.get("created_at", now),
                    "updated_at": now,
                }
                for i, (chunk_text, vector) in enumerate(zip(chunk_texts, vectors))
            ]

            self.repo.index_document(kb_id, parent_doc)
            if chunks_data:
                self.repo.bulk_index_chunks(kb_id, chunks_data)

            return {"document_id": doc_id, "chunk_count": len(chunks_data), "updated_at": now}
        else:
            # 仅更新元数据字段，不重新向量化
            updated_doc = {
                **existing,
                "title": new_title,
                "doc_name": new_doc_name,
                "metadata": new_metadata,
                "updated_at": now,
            }
            self.repo.index_document(kb_id, updated_doc)
            return {"document_id": doc_id, "updated_at": now}

    def get(self, kb_id: str, doc_id: str) -> Optional[dict]:
        doc = self.repo.get_document(kb_id, doc_id)
        if not doc or doc.get("is_chunk"):
            return None
        return doc

    def delete(self, kb_id: str, doc_id: str) -> Optional[int]:
        existing = self.repo.get_document(kb_id, doc_id)
        if not existing or existing.get("is_chunk"):
            return None
        deleted_chunks = self.repo.delete_document_and_chunks(kb_id, doc_id)
        logger.info("Deleted document %s and %d chunks from KB %s", doc_id, deleted_chunks, kb_id)
        return deleted_chunks

    def list_documents(
        self,
        kb_id: str,
        page: int,
        page_size: int,
        doc_name: Optional[str] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> Tuple[list, int]:
        return self.repo.list_documents(kb_id, page, page_size, doc_name, sort_by, sort_order)
