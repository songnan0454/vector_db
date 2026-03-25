# 后端 API 模块需求文档

## 1. 模块概述

后端 API 模块提供 RESTful API 接口，作为系统的对外服务层，处理客户端请求并调用相应的业务逻辑。该模块负责请求验证、认证授权、业务逻辑处理和响应格式化。

## 2. 功能需求

### 2.1 知识库管理 API

#### 2.1.1 创建知识库
- **接口路径**: `POST /api/v1/knowledge-bases`
- **功能描述**: 创建新的知识库
- **请求参数**:
  ```json
  {
    "name": "知识库名称",
    "description": "知识库描述（可选）",
    "vector_dimension": 1024,
    "config": {
      "number_of_shards": 3,
      "number_of_replicas": 1
    },
    "chunking_config": {
      "chunk_overlap_length": 50,
      "chunk_max_length": 500,
      "chunk_delimiter": "\n\n",
      "enable_text_preprocessing": true
    }
  }
  ```
- **分块配置说明**:
  - `chunk_overlap_length`: 分段重叠长度（默认 50）
  - `chunk_max_length`: 分段最大长度（默认 500）
  - `chunk_delimiter`: 分段标识符（可选，如段落分隔符）
  - `enable_text_preprocessing`: 使能文本预处理规则（默认 true）
    - 替换连续空格
    - 替换连续换行符
    - 替换连续制表符
- **响应示例**:
  ```json
  {
    "code": 200,
    "message": "创建成功",
    "data": {
      "knowledge_base_id": "550e8400-e29b-41d4-a716-446655440000",
      "knowledge_base_name": "知识库名称",
      "description": "知识库描述",
      "vector_dimension": 1024,
      "chunking_config": {
        "chunk_overlap_length": 50,
        "chunk_max_length": 500,
        "chunk_delimiter": "\n\n",
        "enable_text_preprocessing": true
      },
      "created_at": "2026-03-08T10:00:00Z",
      "status": "active"
    }
  }
  ```
- **说明**:
  - `knowledge_base_id`: 使用 UUID 格式（如 "550e8400-e29b-41d4-a716-446655440000"）
  - `knowledge_base_name`: 知识库名称
  - 所有文档操作接口需要使用知识库的 UUID 作为路径参数
- **错误响应**:
  ```json
  {
    "code": 400,
    "message": "参数错误",
    "errors": ["name 不能为空"]
  }
  ```

#### 2.1.2 删除知识库
- **接口路径**: `DELETE /api/v1/knowledge-bases/{knowledge_base_id}`
- **功能描述**: 删除指定的知识库
- **路径参数**:
  - `knowledge_base_id`: 知识库 ID
- **响应示例**:
  ```json
  {
    "code": 200,
    "message": "删除成功",
    "data": {
      "knowledge_base_id": "kb_1234567890",
      "deleted_at": "2026-03-08T10:00:00Z"
    }
  }
  ```

#### 2.1.3 查询知识库
- **接口路径**: `GET /api/v1/knowledge-bases/{knowledge_base_id}`
- **功能描述**: 查询指定知识库的详细信息
- **路径参数**:
  - `knowledge_base_id`: 知识库 ID
- **响应示例**:
  ```json
  {
    "code": 200,
    "message": "查询成功",
    "data": {
      "knowledge_base_id": "kb_1234567890",
      "name": "知识库名称",
      "description": "知识库描述",
      "vector_dimension": 768,
      "document_count": 1000,
      "created_at": "2026-03-08T10:00:00Z",
      "updated_at": "2026-03-08T12:00:00Z",
      "status": "active"
    }
  }
  ```

#### 2.1.4 列出知识库
- **接口路径**: `GET /api/v1/knowledge-bases`
- **功能描述**: 列出所有知识库
- **查询参数**:
  - `page`: 页码（默认 1）
  - `page_size`: 每页数量（默认 10）
  - `sort_by`: 排序字段（默认 created_at）
  - `sort_order`: 排序顺序（asc/desc，默认 desc）
- **响应示例**:
  ```json
  {
    "code": 200,
    "message": "查询成功",
    "data": {
      "items": [
        {
          "knowledge_base_id": "kb_1234567890",
          "name": "知识库名称",
          "description": "知识库描述",
          "document_count": 1000,
          "created_at": "2026-03-08T10:00:00Z"
        }
      ],
      "total": 50,
      "page": 1,
      "page_size": 10
    }
  }
  ```

#### 2.1.5 更新知识库
- **接口路径**: `PUT /api/v1/knowledge-bases/{knowledge_base_id}`
- **功能描述**: 更新知识库信息
- **路径参数**:
  - `knowledge_base_id`: 知识库 ID
- **请求参数**:
  ```json
  {
    "name": "新名称",
    "description": "新描述"
  }
  ```
- **响应示例**:
  ```json
  {
    "code": 200,
    "message": "更新成功",
    "data": {
      "knowledge_base_id": "kb_1234567890",
      "name": "新名称",
      "description": "新描述",
      "updated_at": "2026-03-08T12:00:00Z"
    }
  }
  ```

### 2.2 文档管理 API

#### 2.2.1 创建文档
- **接口路径**: `POST /api/v1/knowledge-bases/{knowledge_base_id}/document/create_by_text`
- **功能描述**: 在知识库中创建新文档。支持自动分块处理和向量化。
- **路径参数**:
  - `knowledge_base_id`: 知识库 ID
- **请求参数**:
  ```json
  {
    "title": "文档标题",
    "doc_name": "技术规范文档.md",
    "content": "文档内容（无大小限制）",
    "metadata": {
      "document_name": "技术规范文档.md",
      "upload_date": "2026-03-08T10:00:00Z",
      "last_update_date": "2026-03-08T10:00:00Z",
      "source": "upload",
      "last_modified_date": "2026-03-08T10:00:00Z",
      "author": "张三",
      "category": "技术文档",
      "tags": ["AI", "向量数据库"],
      "file_type": "markdown"
    },
    "auto_vectorize": true
  }
  ```
- **说明**:
  - `document_id` 由后端自动生成
  - `content` 字段用于存储文档的原始内容
- **元数据字段说明**:
  - **必需字段**:
    - `document_name`: 文档名称
    - `upload_date`: 上传日期（ISO 8601 格式）
    - `last_update_date`: 最后更新日期（ISO 8601 格式）
    - `source`: 文档来源（如 "upload", "api", "internal"）
    - `last_modified_date`: 文档最后修改日期（ISO 8601 格式）
    - `author`: 文档作者
  - **可选字段**:
    - `category`: 文档分类
    - `tags`: 文档标签列表
    - `file_type`: 文件类型
    - `file_size`: 文件大小（字节）
    - `description`: 文档描述
- **响应示例**:
  ```json
  {
    "code": 200,
    "message": "创建成功",
    "data": {
      "document_id": "doc_1234567890",
      "knowledge_base_id": "kb_1234567890",
      "title": "文档标题",
      "chunk_count": 3,
      "created_at": "2026-03-08T10:00:00Z",
      "vectorized": true
    }
  }
  ```
- **分块处理**:
  - 在 vectorization 模块中统一实现分块算法
  - 支持文本预处理（替换连续空格、换行符、制表符）
  - 每个分块作为独立记录存储在 OpenSearch 中
  - 每个分块包含：原始文档 ID、分块索引、分块内容、分块向量、分块元数据
  - 返回分块数量

#### 2.2.2 删除文档
- **接口路径**: `DELETE /api/v1/knowledge-bases/{knowledge_base_id}/document/{document_id}`
- **功能描述**: 删除指定文档
- **路径参数**:
  - `knowledge_base_id`: 知识库 ID
  - `document_id`: 文档 ID
- **响应示例**:
  ```json
  {
    "code": 200,
    "message": "删除成功",
    "data": {
      "document_id": "doc_1234567890",
      "deleted_at": "2026-03-08T10:00:00Z",
      "deleted_chunk_count": 3
    }
  }
  ```

#### 2.2.3 查询文档
- **接口路径**: `GET /api/v1/knowledge-bases/{knowledge_base_id}/document/{document_id}`
- **功能描述**: 查询指定文档的详细信息
- **路径参数**:
  - `knowledge_base_id`: 知识库 ID
  - `document_id`: 文档 ID
- **查询参数**:
  - `include_vector`: 是否包含向量数据（默认 false）
- **响应示例**:
  ```json
  {
    "code": 200,
    "message": "查询成功",
    "data": {
      "document_id": "doc_1234567890",
      "knowledge_base_id": "kb_1234567890",
      "title": "文档标题",
      "content": "文档内容",
      "metadata": {
        "author": "张三",
        "category": "技术文档"
      },
      "created_at": "2026-03-08T10:00:00Z",
      "updated_at": "2026-03-08T12:00:00Z"
    }
  }
  ```

#### 2.2.4 列出文档
- **接口路径**: `GET /api/v1/knowledge-bases/{knowledge_base_id}/documents`
- **功能描述**: 列出知识库中的所有文档，支持分页和模糊搜索
- **路径参数**:
  - `knowledge_base_id`: 知识库 UUID
- **查询参数**:
  - `page`: 页码（默认 1）
  - `page_size`: 每页数量（默认 10，最大 100）
  - `sort_by`: 排序字段（默认 created_at）
  - `sort_order`: 排序顺序（asc/desc，默认 desc）
  - `filter`: 过滤条件（JSON 字符串）
  - `search`: 模糊搜索关键词（可选，用于模糊文件名搜索）
- **说明**:
  - 支持分页设计，因为文档数量可能很多
  - 支持模糊文件名搜索，通过 `search` 参数指定搜索关键词
  - 搜索范围：文档名称（document_name）
- **响应示例**:
  ```json
  {
    "code": 200,
    "message": "查询成功",
    "data": {
      "items": [
        {
          "document_id": "doc_1234567890",
          "title": "文档标题",
          "document_name": "技术规范文档.md",
          "created_at": "2026-03-08T10:00:00Z"
        }
      ],
      "total": 1000,
      "page": 1,
      "page_size": 10
    }
  }
  ```

#### 2.2.5 更新文档
- **接口路径**: `PUT /api/v1/knowledge-bases/{knowledge_base_id}/document/update_by_text`
- **功能描述**: 更新文档内容
- **路径参数**:
  - `knowledge_base_id`: 知识库 ID
- **请求参数中需包含**:
  - `document_id`: 文档 ID（Body 参数）
- **请求参数**:
  ```json
  {
    "document_id": "doc_1234567890",
    "title": "新标题",
    "doc_name": "新文档名称.md",
    "content": "新内容",
    "metadata": {
      "author": "李四",
      "category": "更新文档"
    },
    "auto_vectorize": true
  }
  ```
- **响应示例**:
  ```json
  {
    "code": 200,
    "message": "更新成功",
    "data": {
      "document_id": "doc_1234567890",
      "updated_at": "2026-03-08T12:00:00Z",
      "vectorized": true
    }
  }
  ```

### 2.3 检索 API

#### 2.3.1 向量检索
- **接口路径**: `POST /api/v1/knowledge-bases/{knowledge_base_id}/search/vector`
- **功能描述**: 基于向量相似度的检索
- **路径参数**:
  - `knowledge_base_id`: 知识库 UUID
- **请求参数**:
  ```json
  {
    "query_text": "查询文本",
    "max_results": 5,
    "filter": {
      "category": "技术文档"
    },
    "bool_filter": {
      "must": [
        { "term": { "dynasty": "唐朝" } },
        { "term": { "type": "技术" } }
      ],
      "must_not": [
        { "term": { "theme": "诗歌" } }
      ]
    },
    "range_filter": {
      "year": {
        "gte": 618,
        "lte": 907
      }
    },
    "min_score": 0.8
  }
  ```
- **参数说明**:
  - `max_results`: 最大返回结果数量（默认 5，最大 5，可配置）
  - `min_score`: 最小相似度阈值（默认 0.8）
  - 相似度算法：余弦相似度
  - `bool_filter`: 布尔条件过滤（可选，高级过滤）
  - `range_filter`: 范围条件过滤（可选，高级过滤）
- **响应示例**:
  ```json
  {
    "code": 200,
    "message": "检索成功",
    "data": {
      "results": [
        {
          "document_id": "doc_1234567890",
          "title": "文档标题",
          "content": "文档内容摘要...",
          "score": 0.95,
          "metadata": {
            "author": "张三"
          }
        }
      ],
      "total": 10,
      "query_time_ms": 150
    }
  }
  ```

#### 2.3.2 关键词检索
- **接口路径**: `POST /api/v1/knowledge-bases/{knowledge_base_id}/search/keyword`
- **功能描述**: 基于关键词的全文检索
- **路径参数**:
  - `knowledge_base_id`: 知识库 UUID
- **请求参数**:
  ```json
  {
    "query_text": "查询关键词",
    "max_results": 5,
    "filter": {
      "category": "技术文档"
    },
    "bool_filter": {
      "must": [
        { "term": { "dynasty": "唐朝" } },
        { "term": { "type": "技术" } }
      ],
      "must_not": [
        { "term": { "theme": "诗歌" } }
      ],
      "should": [
        { "term": { "author": "李白" } }
      ]
    },
    "range_filter": {
      "year": {
        "gte": 618,
        "lte": 907
      }
    },
    "operator": "and"
  }
  ```
- **参数说明**:
  - `max_results`: 最大返回结果数量（默认 5，最大 5，可配置）
  - 检索模式：全文检索
  - `bool_filter`: 布尔条件过滤（可选，高级过滤）
  - `range_filter`: 范围条件过滤（可选，高级过滤）
- **响应示例**:
  ```json
  {
    "code": 200,
    "message": "检索成功",
    "data": {
      "results": [
        {
          "document_id": "doc_1234567890",
          "title": "文档标题",
          "content": "文档内容摘要...",
          "score": 1.0,
          "highlights": {
            "title": ["关键词高亮"],
            "content": ["内容中关键词高亮"]
          }
        }
      ],
      "total": 10,
      "query_time_ms": 80
    }
  }
  ```

#### 2.3.3 混合检索
- **接口路径**: `POST /api/v1/knowledge-bases/{knowledge_base_id}/search/hybrid`
- **功能描述**: 结合向量和关键词的混合检索
- **路径参数**:
  - `knowledge_base_id`: 知识库 UUID
- **请求参数**:
  ```json
  {
    "query_text": "查询文本",
    "vector_weight": 0.6,
    "keyword_weight": 0.4,
    "max_results": 5,
    "filter": {
      "category": "技术文档"
    },
    "bool_filter": {
      "must": [
        { "term": { "dynasty": "唐朝" } },
        { "term": { "type": "技术" } }
      ]
    },
    "range_filter": {
      "year": {
        "gte": 618,
        "lte": 907
      }
    },
    "fusion_method": "rrf",
    "sort_by": "score",
    "sort_order": "desc"
  }
  ```
- **参数说明**:
  - `max_results`: 最大返回结果数量（默认 5，最大 5，可配置）
  - `bool_filter`: 布尔条件过滤（可选，高级过滤）
  - `range_filter`: 范围条件过滤（可选，高级过滤）
  - `sort_by`: 排序字段（默认 score，可选 created_at）
  - `sort_order`: 排序顺序（默认 desc）
  - 双路并行：向量检索和全文检索在后端异步并行调用
  - 重排策略：仅对混合检索初步召回的前 `rerank_candidates` 个结果进行重排（通过配置文件 `reranker.rerank_candidates` 配置，默认 30）
- **响应示例**:
  ```json
  {
    "code": 200,
    "message": "检索成功",
    "data": {
      "results": [
        {
          "document_id": "doc_1234567890",
          "title": "文档标题",
          "content": "文档内容摘要...",
          "score": 0.85,
          "vector_score": 0.90,
          "keyword_score": 0.80,
          "metadata": {
            "author": "张三"
          }
        }
      ],
      "total": 10,
      "query_time_ms": 200
    }
  }
  ```

### 2.4 健康检查 API

#### 2.4.1 系统健康检查
- **接口路径**: `GET /health`
- **功能描述**: 检查系统健康状态
- **响应示例**:
  ```json
  {
    "status": "healthy",
    "timestamp": "2026-03-08T10:00:00Z",
    "components": {
      "database": "healthy",
      "vector_service": "healthy",
      "reranker_service": "healthy",
      "cache": "healthy"
    }
  }
  ```

### 2.5 配置管理 API

#### 2.5.1 获取配置
- **接口路径**: `GET /api/v1/config`
- **功能描述**: 获取系统配置信息
- **响应示例**:
  ```json
  {
    "code": 200,
    "message": "查询成功",
    "data": {
      "vectorization": {
        "model": "bge-m3",
        "api_url": "https://api.example.com/embeddings",
        "api_key": "***",
        "dimension": 1024
      },
      "reranker": {
        "model": "bge-reranker",
        "api_url": "http://localhost:9997/v1/rerank",
        "timeout": 5
      }
    }
  }
  ```

#### 2.5.2 更新配置
- **接口路径**: `PUT /api/v1/config`
- **功能描述**: 更新系统配置
- **请求参数**:
  ```json
  {
    "vectorization": {
      "model": "bge-m3",
      "api_url": "https://api.example.com/embeddings",
      "api_key": "new_api_key",
      "dimension": 1024
    },
    "reranker": {
      "model": "bge-reranker",
      "api_url": "http://localhost:9997/v1/rerank",
      "timeout": 5
    }
  }
  ```
- **响应示例**:
  ```json
  {
    "code": 200,
    "message": "更新成功",
    "data": {
      "vectorization": {
        "model": "bge-m3",
        "api_url": "https://api.example.com/embeddings",
        "dimension": 1024
      },
      "reranker": {
        "model": "bge-reranker",
        "api_url": "http://localhost:9997/v1/rerank",
        "timeout": 5
      }
    }
  }
  ```

## 3. 技术需求

### 3.1 框架选择
- **推荐框架**: FastAPI (Python)
  - 高性能异步框架
  - 自动生成 OpenAPI 文档
  - 内置数据验证（Pydantic）
  - 类型提示支持

### 3.2 认证和授权

#### 3.2.1 认证方式
- **API Key**: 简单易用，适合内部服务
  - 请求头格式: `X-API-Key: {api_key}`
  - 所有接口都需要 API Key 认证
  - 不需要多租户支持
  - 不需要权限管理
  - 不需要审计日志

#### 3.2.2 认证实现
- 请求头格式: `X-API-Key: {api_key}`
- 中间件拦截: 在请求处理前验证 API Key
- 认证失败: 返回 401 错误
- 不需要权限检查（无权限管理）

### 3.3 请求验证

#### 3.3.1 参数验证
- 使用 Pydantic 模型进行请求参数验证
- 自动验证数据类型、格式、必填项
- 提供友好的错误提示

#### 3.3.2 业务验证
- 检查资源是否存在
- 检查用户权限
- 检查业务规则

### 3.4 响应格式

#### 3.4.1 成功响应
```json
{
  "code": 200,
  "message": "操作成功",
  "data": {}
}
```

#### 3.4.2 错误响应
```json
{
  "code": 400,
  "message": "请求参数错误",
  "errors": [
    {
      "field": "name",
      "message": "不能为空"
    }
  ]
}
```

#### 3.4.3 状态码定义
| 状态码 | 说明 |
|--------|------|
| 200 | 成功 |
| 201 | 创建成功 |
| 400 | 请求参数错误 |
| 401 | 未授权 |
| 403 | 禁止访问 |
| 404 | 资源不存在 |
| 429 | 请求过于频繁 |
| 500 | 服务器内部错误 |

## 4. 性能要求

### 4.1 响应时间
- 知识库 CRUD: < 200ms
- 文档 CRUD: < 300ms
- 向量检索: < 500ms
- 关键词检索: < 200ms
- 混合检索: < 600ms

### 4.2 并发能力
- 支持 100+ 并发请求
- 支持 1000+ QPS

### 4.3 限流策略
- 基于用户/IP 的限流
- 默认限制: 100 请求/分钟
- 支持动态调整

## 5. 安全要求

### 5.1 数据传输
- 强制使用 HTTPS
- 支持 TLS 1.2+
- 证书验证

### 5.2 输入验证
- 防止 SQL 注入
- 防止 XSS 攻击
- 防止 CSRF 攻击

### 5.3 敏感信息
- 不在日志中记录敏感信息
- 不在响应中暴露内部错误
- 密码等敏感信息加密存储

### 5.4 审计日志
- 记录所有 API 调用
- 记录用户操作
- 记录异常和错误

## 6. 监控和日志

### 6.1 监控指标
- API 请求量
- 响应时间（P50、P95、P99）
- 错误率
- 并发连接数

### 6.2 日志记录
- 请求日志（方法、路径、参数、响应时间）
- 错误日志（异常堆栈、错误信息）
- 业务日志（关键操作、状态变更）

### 6.3 日志级别
- DEBUG: 详细调试信息
- INFO: 一般信息
- WARNING: 警告信息
- ERROR: 错误信息
- CRITICAL: 严重错误

## 7. 部署要求

### 7.1 容器化
- 支持 Docker 部署
- 提供 Dockerfile
- 提供 docker-compose 配置

### 7.2 配置管理
- 支持环境变量配置
- 支持配置文件
- 敏感配置使用密钥管理

### 7.3 健康检查
- 提供 /health 端点
- 检查数据库连接
- 检查依赖服务

## 8. 文档要求

### 8.1 API 文档
- 自动生成 OpenAPI 文档
- 提供 Swagger UI
- 提供请求/响应示例

### 8.2 部署文档
- 安装步骤
- 配置说明
- 常见问题

### 8.3 开发文档
- 代码结构
- 开发规范
- 测试指南

## 9. 测试要求

### 9.1 单元测试
- 覆盖率 > 80%
- 测试核心业务逻辑
- 测试边界条件

### 9.2 集成测试
- 测试 API 接口
- 测试数据库交互
- 测试异常场景

### 9.3 性能测试
- 压力测试
- 负载测试
- 稳定性测试

## 10. 待确认事项

- 后端编程语言和框架选择
- 认证方式选择（API Key/JWT/OAuth2）
- 是否需要多租户支持
- 是否需要 API 版本控制
- 是否需要 WebSocket 支持
- 是否需要文件上传功能
- 是否需要支持文档解析（PDF、Word 等）
