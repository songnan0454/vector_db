from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class VectorSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="查询文本")
    max_results: int = Field(default=5, ge=1, le=5, description="最大返回结果数（上限 5）")
    min_score: float = Field(default=0.8, ge=0.0, le=1.0, description="最低相似度阈值")
    filter: Optional[Dict[str, Any]] = Field(None, description="简单键值过滤")
    bool_filter: Optional[Dict[str, Any]] = Field(None, description="布尔过滤（must/should/must_not）")
    range_filter: Optional[Dict[str, Any]] = Field(None, description="范围过滤（gt/gte/lt/lte）")


class KeywordSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="查询文本")
    max_results: int = Field(default=5, ge=1, le=5)
    operator: str = Field(default="or", pattern="^(and|or)$", description="BM25 算符（and/or）")
    filter: Optional[Dict[str, Any]] = None
    bool_filter: Optional[Dict[str, Any]] = None
    range_filter: Optional[Dict[str, Any]] = None


class HybridSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="查询文本")
    max_results: int = Field(default=5, ge=1, le=5)
    vector_weight: float = Field(default=0.7, ge=0.0, le=1.0, description="向量检索权重")
    keyword_weight: float = Field(default=0.3, ge=0.0, le=1.0, description="关键词检索权重")
    filter: Optional[Dict[str, Any]] = None
    bool_filter: Optional[Dict[str, Any]] = None
    range_filter: Optional[Dict[str, Any]] = None
    sort_by: str = Field(default="score", description="排序字段（score / created_at）")
    sort_order: str = Field(default="desc", pattern="^(asc|desc)$")
