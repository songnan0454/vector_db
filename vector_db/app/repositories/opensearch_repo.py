import logging
from typing import Any, Dict, List, Optional, Tuple

from opensearchpy import NotFoundError, OpenSearch
from opensearchpy.helpers import bulk

from app.config import settings

logger = logging.getLogger(__name__)

# 知识库元数据专用索引名
KB_META_INDEX = "vector_db_knowledge_bases"

# ── 模块级单例客户端 ───────────────────────────────────────────────────
_client: Optional[OpenSearch] = None


def _get_client() -> OpenSearch:
    global _client
    if _client is None:
        kwargs: Dict[str, Any] = {
            "hosts": [{"host": settings.opensearch_host, "port": settings.opensearch_port}],
            "timeout": settings.opensearch_timeout,
            "use_ssl": settings.opensearch_use_ssl,
            "verify_certs": settings.opensearch_verify_certs,
            "ssl_show_warn": False,
        }
        if settings.opensearch_username and settings.opensearch_password:
            kwargs["http_auth"] = (settings.opensearch_username, settings.opensearch_password)
        _client = OpenSearch(**kwargs)
    return _client


def _kb_index_name(kb_id: str) -> str:
    """将知识库 UUID 转换为 OpenSearch 合法索引名。"""
    return f"kb_{kb_id.replace('-', '_')}"


def _build_filter_clauses(filters: Dict[str, Any]) -> List[Dict]:
    """将三类过滤参数统一转换为 OpenSearch bool.filter 子句列表。"""
    clauses: List[Dict] = []

    simple = filters.get("filter")
    if simple:
        for field, value in simple.items():
            clauses.append({"term": {field: value}})

    bool_filter = filters.get("bool_filter")
    if bool_filter:
        clauses.append({"bool": bool_filter})

    range_filter = filters.get("range_filter")
    if range_filter:
        for field, range_vals in range_filter.items():
            clauses.append({"range": {field: range_vals}})

    return clauses


class OpenSearchRepository:
    """封装所有 OpenSearch 读写操作，屏蔽底层查询语法。"""

    def __init__(self) -> None:
        self.client = _get_client()

    # ── 知识库元数据索引 ───────────────────────────────────────────────

    def ensure_meta_index(self) -> None:
        """若元数据索引不存在则创建。应在应用启动时调用一次。"""
        if self.client.indices.exists(index=KB_META_INDEX):
            return
        self.client.indices.create(
            index=KB_META_INDEX,
            body={
                "mappings": {
                    "properties": {
                        "knowledge_base_id": {"type": "keyword"},
                        "knowledge_base_name": {
                            "type": "text",
                            "fields": {"keyword": {"type": "keyword"}},
                        },
                        "description": {"type": "text"},
                        "vector_dimension": {"type": "integer"},
                        "chunking_config": {"type": "object", "dynamic": True},
                        "index_config": {"type": "object", "dynamic": True},
                        "created_at": {"type": "date"},
                        "updated_at": {"type": "date"},
                        "status": {"type": "keyword"},
                    }
                }
            },
        )
        logger.info("Created meta index: %s", KB_META_INDEX)

    # ── 知识库索引管理 ────────────────────────────────────────────────

    def create_kb_index(self, kb_id: str, dimension: int, index_config: Dict) -> None:
        """为知识库创建专属 OpenSearch 索引（启用 k-NN）。"""
        index_name = _kb_index_name(kb_id)
        body = {
            "settings": {
                "index": {
                    "knn": True,
                    "knn.algo_param.ef_search": 256,
                    "number_of_shards": index_config.get("number_of_shards", 3),
                    "number_of_replicas": index_config.get("number_of_replicas", 1),
                }
            },
            "mappings": {
                "properties": {
                    "document_id": {"type": "keyword"},
                    "parent_document_id": {"type": "keyword"},
                    "is_chunk": {"type": "boolean"},
                    "chunk_index": {"type": "integer"},
                    "knowledge_base_id": {"type": "keyword"},
                    "title": {
                        "type": "text",
                        "fields": {"keyword": {"type": "keyword"}},
                    },
                    "doc_name": {
                        "type": "text",
                        "analyzer": "standard",
                        "fields": {"keyword": {"type": "keyword"}},
                    },
                    "content": {"type": "text", "analyzer": "standard"},
                    "content_vector": {
                        "type": "knn_vector",
                        "dimension": dimension,
                        "method": {
                            "name": "hnsw",
                            "engine": "faiss",
                            "space_type": "cosinesimil",
                            "parameters": {"m": 16, "ef_construction": 256},
                        },
                    },
                    "metadata": {"type": "object", "dynamic": True},
                    "created_at": {"type": "date"},
                    "updated_at": {"type": "date"},
                }
            },
        }
        self.client.indices.create(index=index_name, body=body)
        logger.info("Created KB index: %s", index_name)

    def delete_kb_index(self, kb_id: str) -> None:
        index_name = _kb_index_name(kb_id)
        if self.client.indices.exists(index=index_name):
            self.client.indices.delete(index=index_name)
            logger.info("Deleted KB index: %s", index_name)

    # ── 知识库元数据 CRUD ─────────────────────────────────────────────

    def save_kb_meta(self, record: Dict) -> None:
        self.client.index(
            index=KB_META_INDEX,
            id=record["knowledge_base_id"],
            body=record,
            refresh=True,
        )

    def get_kb_meta(self, kb_id: str) -> Optional[Dict]:
        try:
            resp = self.client.get(index=KB_META_INDEX, id=kb_id)
            return resp["_source"]
        except NotFoundError:
            return None

    def list_kb_meta(self, page: int, page_size: int) -> Tuple[List[Dict], int]:
        from_ = (page - 1) * page_size
        resp = self.client.search(
            index=KB_META_INDEX,
            body={
                "query": {"match_all": {}},
                "sort": [{"created_at": {"order": "desc"}}],
                "from": from_,
                "size": page_size,
            },
        )
        items = [hit["_source"] for hit in resp["hits"]["hits"]]
        total = resp["hits"]["total"]["value"]
        return items, total

    def update_kb_meta(self, kb_id: str, updates: Dict) -> Optional[Dict]:
        try:
            self.client.update(
                index=KB_META_INDEX,
                id=kb_id,
                body={"doc": updates},
                refresh=True,
            )
            return self.get_kb_meta(kb_id)
        except NotFoundError:
            return None

    def delete_kb_meta(self, kb_id: str) -> bool:
        try:
            self.client.delete(index=KB_META_INDEX, id=kb_id, refresh=True)
            return True
        except NotFoundError:
            return False

    def get_document_count(self, kb_id: str) -> int:
        index_name = _kb_index_name(kb_id)
        try:
            resp = self.client.count(
                index=index_name,
                body={"query": {"term": {"is_chunk": False}}},
            )
            return int(resp["count"])
        except Exception:
            return 0

    # ── 文档 CRUD ─────────────────────────────────────────────────────

    def index_document(self, kb_id: str, doc: Dict) -> None:
        """写入或覆盖单条文档（原始文档或分块）。"""
        self.client.index(
            index=_kb_index_name(kb_id),
            id=doc["document_id"],
            body=doc,
            refresh=True,
        )

    def bulk_index_chunks(self, kb_id: str, chunks: List[Dict]) -> None:
        """批量写入分块记录。"""
        if not chunks:
            return
        actions = [
            {"_index": _kb_index_name(kb_id), "_id": c["document_id"], "_source": c}
            for c in chunks
        ]
        bulk(self.client, actions, refresh=True)

    def get_document(self, kb_id: str, doc_id: str) -> Optional[Dict]:
        try:
            resp = self.client.get(index=_kb_index_name(kb_id), id=doc_id)
            return resp["_source"]
        except NotFoundError:
            return None

    def delete_document_and_chunks(self, kb_id: str, doc_id: str) -> int:
        """级联删除：先删分块，再删原文档。返回已删除分块数。"""
        index_name = _kb_index_name(kb_id)

        # 1. 删除所有关联分块
        resp = self.client.delete_by_query(
            index=index_name,
            body={
                "query": {
                    "bool": {
                        "must": [
                            {"term": {"is_chunk": True}},
                            {"term": {"parent_document_id": doc_id}},
                        ]
                    }
                }
            },
            refresh=True,
        )
        deleted_chunks = int(resp.get("deleted", 0))

        # 2. 删除原始文档
        try:
            self.client.delete(index=index_name, id=doc_id, refresh=True)
        except NotFoundError:
            pass

        return deleted_chunks

    def list_documents(
        self,
        kb_id: str,
        page: int,
        page_size: int,
        doc_name_query: Optional[str] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> Tuple[List[Dict], int]:
        index_name = _kb_index_name(kb_id)
        from_ = (page - 1) * page_size

        filter_clauses = [
            {"term": {"is_chunk": False}},
            {"term": {"knowledge_base_id": kb_id}},
        ]

        query: Dict[str, Any] = {"bool": {"filter": filter_clauses}}
        if doc_name_query:
            query["bool"]["must"] = [{"match": {"doc_name": doc_name_query}}]

        # 允许在数值/日期字段上排序，文本字段使用 .keyword 子字段
        _text_fields = {"title", "doc_name", "knowledge_base_name"}
        sort_field = f"{sort_by}.keyword" if sort_by in _text_fields else sort_by

        resp = self.client.search(
            index=index_name,
            body={
                "query": query,
                "sort": [{sort_field: {"order": sort_order}}],
                "from": from_,
                "size": page_size,
            },
        )

        docs = [hit["_source"] for hit in resp["hits"]["hits"]]
        total = int(resp["hits"]["total"]["value"])

        # 追加每条文档的分块数量（批量聚合，单次查询）
        if docs:
            doc_ids = [d["document_id"] for d in docs]
            agg_resp = self.client.search(
                index=index_name,
                body={
                    "query": {
                        "bool": {
                            "must": [
                                {"term": {"is_chunk": True}},
                                {"terms": {"parent_document_id": doc_ids}},
                            ]
                        }
                    },
                    "aggs": {
                        "chunk_counts": {
                            "terms": {"field": "parent_document_id", "size": len(doc_ids)}
                        }
                    },
                    "size": 0,
                },
            )
            count_map = {
                b["key"]: b["doc_count"]
                for b in agg_resp["aggregations"]["chunk_counts"]["buckets"]
            }
            for doc in docs:
                doc["chunk_count"] = count_map.get(doc["document_id"], 0)

        return docs, total

    # ── 检索 ──────────────────────────────────────────────────────────

    def vector_search(
        self,
        kb_id: str,
        vector: List[float],
        k: int,
        min_score: float,
        filters: Dict,
    ) -> List[Dict]:
        """k-NN 向量检索，仅在分块记录（is_chunk=true）上执行。"""
        index_name = _kb_index_name(kb_id)

        base_filters = [
            {"term": {"is_chunk": True}},
            {"term": {"knowledge_base_id": kb_id}},
        ]
        base_filters.extend(_build_filter_clauses(filters))

        body: Dict[str, Any] = {
            "query": {
                "bool": {
                    "must": [{"knn": {"content_vector": {"vector": vector, "k": k}}}],
                    "filter": base_filters,
                }
            },
            "size": k,
        }
        if min_score > 0:
            body["min_score"] = min_score

        resp = self.client.search(index=index_name, body=body)
        return [
            {**hit["_source"], "_score": hit["_score"]}
            for hit in resp["hits"]["hits"]
        ]

    def keyword_search(
        self,
        kb_id: str,
        query_text: str,
        k: int,
        operator: str,
        filters: Dict,
    ) -> List[Dict]:
        """BM25 全文检索，仅在分块记录（is_chunk=true）上执行。"""
        index_name = _kb_index_name(kb_id)

        base_filters = [
            {"term": {"is_chunk": True}},
            {"term": {"knowledge_base_id": kb_id}},
        ]
        base_filters.extend(_build_filter_clauses(filters))

        resp = self.client.search(
            index=index_name,
            body={
                "query": {
                    "bool": {
                        "must": [
                            {"match": {"content": {"query": query_text, "operator": operator}}}
                        ],
                        "filter": base_filters,
                    }
                },
                "size": k,
            },
        )
        return [
            {**hit["_source"], "_score": hit["_score"]}
            for hit in resp["hits"]["hits"]
        ]

    # ── 健康检查 ──────────────────────────────────────────────────────

    def check_connection(self) -> bool:
        try:
            self.client.cluster.health()
            return True
        except Exception:
            return False
