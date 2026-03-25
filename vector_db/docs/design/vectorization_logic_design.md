# 向量化与文本分块详细设计

## 1. 架构思路 (Architecture Approach)

本模块作为系统的核心预处理组件，负责将长文本高效地拆分为具有语义连贯性的短分块（Chunks），并利用 BGE-M3 模型将其转化为高维向量。

### 1.1 分块原则
- **语义完整性**: 通过设置 `chunk_overlap_length` 确保分块边界处的语义不丢失。
- **预处理标准化**: 在分块前统一清洗无意义的空白符，提高向量表示的质量。
- **配置驱动**: 分块参数（长度、重叠、分隔符）通过后端配置文件全局控制。

## 2. 逻辑流程 (Logic Flow)

### 2.1 文档入库处理全流程图

```mermaid
sequenceDiagram
    participant API as 后端 API
    participant Pre as 文本预处理
    participant Chunk as 分块处理器
    participant BGE as BGE-M3 API
    participant DB as OpenSearch (数据层)

    API->>Pre: 输入原始文本内容
    Pre->>Pre: 替换连续空格、换行、制表符
    Pre->>Chunk: 提供清洗后的文本
    
    loop 分块循环 (Window Sliding)
        Chunk->>Chunk: 根据 max_length 截取文本
        Chunk->>Chunk: 保留 overlap_length 作为下一块开头
    end
    
    Chunk->>API: 返回分块列表 (Text List)
    API->>BGE: 批量发送分块内容
    BGE-->>API: 返回高维向量 (Vector List)
    
    loop 存储循环
        API->>DB: 写入原始记录 (is_chunk: false)
        API->>DB: 级联写入分块记录 (is_chunk: true)
    end
    DB-->>API: 确认存储成功
```

## 3. 接口定义 (API Definition)

### 3.1 核心处理函数 (Internal API)

| 函数名 | 输入 | 输出 | 说明 |
| :--- | :--- | :--- | :--- |
| `preprocess_text` | `text: str` | `clean_text: str` | 文本预处理逻辑。 |
| `split_chunks` | `text: str, config: Dict` | `chunks: List[TextChunk]` | 基于滑动窗口的分块实现。 |
| `get_embeddings` | `texts: List[str]` | `vectors: List[List[float]]` | 异步批量调用 BGE 模型接口。 |

### 3.2 关键配置参数
- `chunk_max_length`: 500 (默认)
- `chunk_overlap_length`: 50 (默认)
- `vector_dimension`: 1024 (对应 BGE-M3)
- `vectorization.timeout`: 30s
- `vectorization.batch_size`: 16
- `reranker.rerank_candidates`: 30（仅对前 30 个候选结果重排）
- `reranker.timeout`: 5s

## 4. 与其他模块的交互逻辑 (Interaction with other modules)

1. **[数据库与数据模型设计](database_model_design.md)**: 分块后的内容及其向量必须符合 Mapping 定义，特别是 `parent_document_id` 的关联。
2. **[后端 API 与服务逻辑设计](backend_api_design.md)**: 文档创建/更新接口会内部调用此模块完成预处理流程。
3. **[检索引擎与融合策略设计](search_engine_design.md)**: 检索时的查询文本 (Query) 同样需经过此模块的 `get_embeddings` 转换为查询向量。

---
**最后更新**: 2026-03-17  
**维护者**: SpecMate
