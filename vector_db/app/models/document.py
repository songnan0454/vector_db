from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class CreateDocumentRequest(BaseModel):
    title: str = Field(..., min_length=1, description="文档标题")
    doc_name: str = Field(..., min_length=1, description="文档原始文件名")
    content: str = Field(..., min_length=1, description="文档内容（无大小限制）")
    metadata: Optional[Dict[str, Any]] = Field(None, description="自定义元数据")
    auto_vectorize: bool = Field(True, description="是否自动分块并向量化")


class UpdateDocumentRequest(BaseModel):
    document_id: str = Field(..., description="目标文档 ID")
    title: Optional[str] = Field(None, min_length=1)
    doc_name: Optional[str] = Field(None, min_length=1)
    content: Optional[str] = Field(None, min_length=1)
    metadata: Optional[Dict[str, Any]] = None
    auto_vectorize: bool = Field(True, description="content 变更时是否重新向量化")
