# 检索引擎与融合策略设计

## 1. 架构思路 (Architecture Approach)

本系统采用 **双路并行召回 + 重排序 (Rerank)** 的架构，通过组合向量检索的语义理解能力与全文检索的精确匹配能力，实现检索精度的最大化。

### 1.1 检索架构模型
- **向量路 (Vector Path)**: 基于 OpenSearch k-NN 插件执行 Cosine 相似度搜索，侧重于语义相关性。
- **关键词路 (Keyword Path)**: 基于 OpenSearch BM25 算法执行全文匹配，侧重于专有名词与精确术语。
- **融合层 (Fusion Layer)**: 采用 **加权平均法 (Weighted Score)** 将两路分数归一化并按配置比例融合。
- **重排层 (Rerank Layer)**: 对融合后的候选集 (Candidates) 调用外部 BGE-Reranker 模型，进行二次精排。

## 2. 逻辑流程 (Logic Flow)

### 2.1 混合检索执行全流程图

```mermaid
graph TD
    UserQuery[用户查询文本] --> Vector_Path[向量召回路径]
    UserQuery --> Keyword_Path[关键词召回路径]

    subgraph Search_Execution [并行搜索层]
        Vector_Path --> Embedding[1. 调用 BGE-M3 生成向量]
        Embedding --> KNN[2. OpenSearch k-NN 检索]
        
        Keyword_Path --> BM25[1. OpenSearch BM25 检索]
    end

    KNN --> Fusion[加权融合: final_score = v_weight * v_score + k_weight * k_score]
    BM25 --> Fusion

    subgraph Rerank_Execution [重排序层]
        Fusion --> Candidates[选取 Top-N 候选集]
        Candidates --> Reranker[调用 BGE-Reranker API]
        Reranker --> Final_Sort[按 Rerank 分数重排]
    end

    Final_Sort --> Output[返回 Top-5 最优结果]
```

## 3. 接口定义 (API Definition)

### 3.1 混合检索核心函数 (Internal API)

| 函数名 | 输入 | 输出 | 说明 |
| :--- | :--- | :--- | :--- |
| `hybrid_search` | `query_text: str, weights: Dict` | `results: List[Dict]` | 异步并行调用双路查询。 |
| `calculate_fusion` | `v_results: List, k_results: List` | `fused_results: List` | 归一化并执行加权融合。 |
| `execute_rerank` | `query: str, items: List` | `reranked_items: List` | 外部 Reranker 调用接口。 |

### 3.2 关键配置参数
- `vector_weight`: 0.7 (默认权重，语义为主)
- `keyword_weight`: 0.3 (默认权重，精确匹配补充)
- `rerank_candidates`: 30 (执行重排的候选集深度)
- `max_results`: 默认 5，最大 5
- `min_score`: 默认 0.8（向量检索）

### 3.3 检索过滤参数设计

- `filter`: 简单键值过滤（如分类、标签）。
- `bool_filter`: 高级布尔过滤，支持 `must` / `should` / `must_not`。
- `range_filter`: 范围过滤，支持 `gt` / `gte` / `lt` / `lte`。
- 三类过滤统一映射到 OpenSearch `bool.filter` 子句，保证过滤不影响评分。

### 3.4 MVP 实施范围

- 当前实现采用 **加权融合 + Reranker** 作为主路径。
- **RRF / Learning to Rank** 保留为后续优化方案，不纳入 MVP 实施范围。

## 4. 与其他模块的交互逻辑 (Interaction with other modules)

1. **[数据库与数据模型设计](database_model_design.md)**: 检索查询必须使用 `is_chunk: true` 过滤器，且仅针对 `content_vector` 和 `content` 字段。
2. **[向量化与文本分块详细设计](vectorization_logic_design.md)**: 向量路召回依赖该模块提供的 Embedding 能力。
3. **[后端 API 与服务逻辑设计](backend_api_design.md)**: 检索接口的主入口函数会调用本模块的混合搜索服务。

---
**最后更新**: 2026-03-17  
**维护者**: SpecMate
