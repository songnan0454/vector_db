# 系统总体架构设计

## 1. 架构思路 (Architecture Approach)

本系统采用经典的三层架构模式，结合容器化部署，确保系统的可扩展性、高可用性与低耦合度。

### 1.1 分层架构
- **接入层 (Access Layer)**: 使用 **FastAPI** 提供的 RESTful 接口进行请求接收与认证校验。
- **业务逻辑层 (Service Layer)**: 核心逻辑处理层，包括文档分块、向量化转换（调用外部 BGE 模型）以及多路搜索融合逻辑。
- **数据基础设施层 (Infrastructure Layer)**: 基于 **OpenSearch** 实现向量数据与文本索引的统一存储与并行查询。

### 1.2 技术栈选型
| 组件 | 选型 | 理由 |
| :--- | :--- | :--- |
| 开发语言 | Python 3.9+ | 丰富的 AI 生态，适合文本处理与模型集成。 |
| API 框架 | FastAPI | 高性能异步支持，原生 OpenAPI 文档支持。 |
| 向量数据库 | OpenSearch 2.11 | 成熟的分布式搜索能力，支持高效的 k-NN 插件与混合检索。 |
| 向量模型 | BGE-M3 | 多语言支持出色，1024 维语义表达丰富。 |
| 重排模型 | BGE-Reranker | 针对中文搜索结果精准排序效果佳。 |
| 容器化 | Docker Compose | 简化单机多容器部署，容器间网络隔离安全。 |

## 2. 逻辑流程 (Logic Flow)

系统整体交互逻辑如下 Mermaid 架构图所示：

```mermaid
graph TB
    subgraph Client_App [客户端应用]
        User[用户/应用端]
    end

    subgraph Backend_Service [后端服务容器]
        API_Gateway[RESTful API & Auth]
        Service_Controller[业务 Service 控制器]
        Vector_Service[向量化 & 分块逻辑]
        Search_Engine[混合检索 & 融合重排]
    end

    subgraph Model_Services [AI 模型服务]
        BGE_M3[Embedding: BGE-M3 API]
        Beranker[Reranker: BGE-Reranker API]
    end

    subgraph Storage_Layer [数据存储容器]
        OpenSearch[(OpenSearch 2.11 集群)]
        KN_Index[向量索引 k-NN]
        Text_Index[文本倒排索引 BM25]
    end

    %% 数据流向
    User -->|API Key| API_Gateway
    API_Gateway --> Service_Controller
    
    %% 文档入库流
    Service_Controller -->|1.分块| Vector_Service
    Vector_Service -->|2.Embedding| BGE_M3
    Vector_Service -->|3.持久化| OpenSearch

    %% 检索流
    Service_Controller -->|1.语义/文本检索| Search_Engine
    Search_Engine -->|2.并行召回| OpenSearch
    Search_Engine -->|3.重排序| Beranker
    Search_Engine -->|4.结果返回| Service_Controller
    
    Service_Controller -->|响应数据| API_Gateway
```

## 3. 接口定义 (API Definition)

本系统对外提供统一的 RESTful 接口规范。详细定义见 [后端 API 与服务逻辑设计](backend_api_design.md)。

- **知识库管理**:
    - `POST /api/v1/knowledge-bases`
    - `GET /api/v1/knowledge-bases`
    - `GET /api/v1/knowledge-bases/{knowledge_base_id}`
    - `PUT /api/v1/knowledge-bases/{knowledge_base_id}`
    - `DELETE /api/v1/knowledge-bases/{knowledge_base_id}`
- **文档管理**:
    - `POST /api/v1/knowledge-bases/{knowledge_base_id}/document/create_by_text`
    - `PUT /api/v1/knowledge-bases/{knowledge_base_id}/document/update_by_text`
    - `GET /api/v1/knowledge-bases/{knowledge_base_id}/document/{document_id}`
    - `DELETE /api/v1/knowledge-bases/{knowledge_base_id}/document/{document_id}`
    - `GET /api/v1/knowledge-bases/{knowledge_base_id}/documents`
- **检索接口**:
    - `POST /api/v1/knowledge-bases/{knowledge_base_id}/search/vector`
    - `POST /api/v1/knowledge-bases/{knowledge_base_id}/search/keyword`
    - `POST /api/v1/knowledge-bases/{knowledge_base_id}/search/hybrid`

## 4. MVP 范围说明 (MVP Scope)

- **性能监控模块为低优先级**，MVP 阶段不引入完整 Prometheus/Grafana 体系。
- MVP 期间通过结构化日志记录关键指标（接口耗时、错误率、依赖服务调用时延）。
- 完整监控体系在核心功能稳定后按需求文档扩展。

## 5. 与其他模块的交互逻辑 (Interaction with other modules)

1. **[数据库与数据模型设计](database_model_design.md)**: 定义存储容器中 OpenSearch 索引的具体 Mapping 结构。
2. **[向量化与文本分块详细设计](vectorization_logic_design.md)**: 实现逻辑流程中“向量化 & 分块逻辑”组件的具体算法。
3. **[基础设施与部署配置设计](infrastructure_deployment_design.md)**: 定义上述架构图中的各容器（后端、存储）在 Docker 环境下的具体配置。

---
**最后更新**: 2026-03-17  
**维护者**: SpecMate
