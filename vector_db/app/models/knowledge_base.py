from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ChunkingConfig(BaseModel):
    chunk_overlap_length: int = 50
    chunk_max_length: int = 500
    chunk_delimiter: Optional[str] = "\n\n"
    enable_text_preprocessing: bool = True


class IndexConfig(BaseModel):
    number_of_shards: int = 3
    number_of_replicas: int = 1


class CreateKnowledgeBaseRequest(BaseModel):
    name: str = Field(..., min_length=1, description="知识库名称")
    description: Optional[str] = Field(None, description="知识库描述")
    config: Optional[IndexConfig] = Field(None, description="OpenSearch 索引配置")
    chunking_config: Optional[ChunkingConfig] = Field(None, description="分块配置")


class UpdateKnowledgeBaseRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=1, description="新名称")
    description: Optional[str] = Field(None, description="新描述")
