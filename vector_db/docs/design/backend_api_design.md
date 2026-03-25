# 后端 API 与服务逻辑设计

## 1. 架构思路 (Architecture Approach)

本系统后端基于 **FastAPI** 异步框架构建，采用“**API -> Service -> Repository**”的三层解耦模式，确保业务逻辑与底层基础设施（如 OpenSearch 客户端）相互独立。

### 1.1 代码组织结构
- **API 层 (Routers)**: 负责路由分发、请求参数验证 (Pydantic) 及 HTTP 响应。
- **服务层 (Services)**: 核心业务逻辑实现，协调向量化、检索及数据库模块。
- **仓库层 (Repositories)**: 封装对 OpenSearch 的直接调用，屏蔽底层查询语法。

## 2. 逻辑流程 (Logic Flow)

### 2.1 文档创建请求处理时序图

```mermaid
sequenceDiagram
    participant Client as 客户端
    participant Router as API Router
    participant Service as Document Service
    participant Vec as Vector Logic
    participant Repo as OpenSearch Repo

    Client->>Router: POST /api/v1/knowledge-bases/{knowledge_base_id}/document/create_by_text
    Router->>Router: Pydantic 参数校验
    Router->>Service: 调用 create_document()
    
    Service->>Vec: 调用 split_chunks() & get_embeddings()
    Vec-->>Service: 返回分块文本与向量
    
    Service->>Repo: 调用 index_document() (Parent + Chunks)
    Repo-->>Service: 确认写入成功
    
    Service-->>Router: 返回 Document ID
    Router-->>Client: 200 OK (JSON Response)
```

## 3. 接口定义 (API Definition)

本模块总结了系统对外暴露的核心端点。详细参数定义见 [后端 API 模块需求文档](../requirements/后端API模块.md)。

| 接口组 | 端点 (Endpoint) | 方法 | 描述 |
| :--- | :--- | :--- | :--- |
| **知识库** | `/api/v1/knowledge-bases` | POST/GET | 创建与分页列表查询。 |
| **知识库详情** | `/api/v1/knowledge-bases/{knowledge_base_id}` | GET/PUT/DELETE | 详情查询、更新、删除。 |
| **文档创建/更新** | `/api/v1/knowledge-bases/{knowledge_base_id}/document/create_by_text` / `/document/update_by_text` | POST/PUT | 自动分块、向量化、写入。 |
| **文档查询/删除** | `/api/v1/knowledge-bases/{knowledge_base_id}/document/{document_id}` | GET/DELETE | 单文档查询与删除（含级联分块删除）。 |
| **文档列表** | `/api/v1/knowledge-bases/{knowledge_base_id}/documents` | GET | 分页 + `doc_name` 模糊搜索（仅原始文档）。 |
| **检索** | `/api/v1/knowledge-bases/{knowledge_base_id}/search/vector` / `/search/keyword` / `/search/hybrid` | POST | 向量、关键词、混合检索统一入口。 |
| **健康** | `/health` | GET | 系统与依赖项健康状态自检。 |

### 3.1 请求约束（关键设计）

- 检索接口 `max_results` 默认 5，最大 5（可配置上限但不得超过全局配置）。
- 向量检索 `min_score` 默认 0.8；相似度算法固定为余弦相似度。
- 检索过滤支持三层：`filter`（简单过滤）、`bool_filter`（must/should/must_not）、`range_filter`（gt/gte/lt/lte）。
- 文档列表接口必须固定 `is_chunk=false`，避免分块记录泄露到列表结果。
- 文档创建/更新中的分块参数从知识库配置读取，向量维度从系统配置统一读取，不由接口调用方直接覆盖。

### 3.2 响应与错误处理约定

- 统一响应结构：`code`、`message`、`data`；参数错误返回 `400`，认证失败返回 `401`。
- 删除文档返回 `deleted_chunk_count`，用于验证级联删除结果。
- 认证失败不暴露具体失败原因，仅返回统一 `401 Unauthorized`。

## 4. 与其他模块的交互逻辑 (Interaction with other modules)

1. **[认证与安全机制设计](security_auth_design.md)**: 所有 API Router 均挂载 `X-API-Key` 校验依赖。
2. **[数据库与数据模型设计](database_model_design.md)**: Repository 层必须严格遵循索引 Mapping 规范进行数据读写。
3. **[向量化与文本分块详细设计](vectorization_logic_design.md)**: Service 层在处理文档和检索 query 时必须调用其向量化组件。

---
**最后更新**: 2026-03-17  
**维护者**: SpecMate
