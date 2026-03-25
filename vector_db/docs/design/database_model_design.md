# 数据库与数据模型设计

## 1. 架构思路 (Architecture Approach)

本系统采用 **OpenSearch 2.11** 作为核心数据存储引擎。为了兼顾原始文档的可读性与向量检索的高效性，系统采用了“**同索引级联存储**”策略。

### 1.1 存储策略
- **统一索引结构**: 原始文档 (Parent) 与文档分块 (Chunks) 存储在同一个 OpenSearch 索引中。
- **记录区分**: 通过布尔字段 `is_chunk` 进行区分。
- **关联关系**: 分块记录通过 `parent_document_id` 关联其原始文档，形成逻辑父子关系。
- **检索优化**: 
  - 向量检索 (k-NN) 与 全文检索 (BM25) 仅针对 `is_chunk: true` 的记录执行。
  - 列表展示与基本信息查询仅针对 `is_chunk: false` 的记录执行。

## 2. 逻辑流程 (Logic Flow)

### 2.1 数据存储逻辑图

```mermaid
graph LR
    subgraph Data_Record [OpenSearch 数据记录]
        Doc_A[原始文档 A: is_chunk=false]
        Chunk_A1[分块 A-1: is_chunk=true]
        Chunk_A2[分块 A-2: is_chunk=true]
    end

    Doc_A -->|Parent of| Chunk_A1
    Doc_A -->|Parent of| Chunk_A2

    subgraph Query_Process [查询过程]
        List_Query[列表/管理查询] -->|Filter: is_chunk=false| Doc_A
        RAG_Query[检索/RAG查询] -->|Filter: is_chunk=true| Chunk_A1
    end
```

## 3. 接口定义 (API Definition)

本模块主要定义数据结构 Schema (Mappings)，而非 RESTful API。详细 API 定义参见 [后端 API 与服务逻辑设计](backend_api_design.md)。

### 3.1 OpenSearch 索引 Mapping 定义

| 字段名 | 类型 | 说明 | 索引策略 |
| :--- | :--- | :--- | :--- |
| `document_id` | keyword | 文档唯一标识符 (UUID) | 索引 |
| `parent_document_id` | keyword | 父文档 ID，分块记录必填 | 索引 |
| `is_chunk` | boolean | 区分是原始文档还是分块 | 索引 |
| `chunk_index` | integer | 分块序号 | 索引 |
| `knowledge_base_id` | keyword | 所属知识库 ID | 索引 |
| `title` | text | 文档标题 | 全文索引 + keyword |
| `doc_name` | text | 文档原始文件名 | 全文索引 |
| `content` | text | 文档文本内容 | 全文索引 (Standard) |
| `content_vector` | knn_vector | 文档向量数据 (1024 维) | k-NN (HNSW/Faiss) |
| `metadata` | object | 灵活的元数据字段 | 动态子项索引 |
| `created_at` | date | 创建时间 | 索引 |

### 3.2 向量索引配置 (k-NN Settings)
- **Engine**: Faiss
- **Space Type**: Cosine Similarity (余弦相似度)
- **Parameters**: 
  - `m`: 16 (最大连接数)
  - `ef_construction`: 256 (搜索效率与精度的平衡)
- **Dimension Source**:
  - `content_vector.dimension` 从配置文件 `vectorization.dimension` 读取（默认 1024）
  - 创建索引后不允许变更，必须与 Embedding 模型输出维度一致

### 3.3 数据一致性约束

- **级联删除**: 删除原始文档时，先删除 `is_chunk=true and parent_document_id=document_id` 的分块，再删除 `is_chunk=false` 原始文档。
- **列表过滤**: 文档列表查询固定附加 `is_chunk=false` 过滤条件，仅返回原始文档。
- **检索过滤**: 向量检索与关键词检索固定附加 `is_chunk=true` 过滤条件。

## 4. 与其他模块的交互逻辑 (Interaction with other modules)

1. **[后端 API 与服务逻辑设计](backend_api_design.md)**: 后端服务层根据此 Mapping 结构构建 OpenSearch 查询语句。
2. **[检索引擎与融合策略设计](search_engine_design.md)**: 检索算法将在此 Schema 基础上执行双路并行查询与 Rerank。
3. **[基础设施与部署配置设计](infrastructure_deployment_design.md)**: 确保部署环境支持 OpenSearch 的 k-NN 插件。

---
**最后更新**: 2026-03-17  
**维护者**: SpecMate
