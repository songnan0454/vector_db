# 基础设施与部署配置设计

## 1. 架构思路 (Architecture Approach)

本系统采用 **完全容器化 (Containerization)** 的基础设施架构，确保环境配置在开发、测试与生产中的一致性。

### 1.1 容器化策略
- **解耦隔离**: 将后端服务、搜索引擎与可视化面板拆分为三个独立容器。
- **持久化方案**: 使用 Docker 命名卷 (Named Volumes) 挂载 OpenSearch 数据目录，确保容器重启或销毁后数据不丢失。
- **网络拓扑**: 三个容器运行在同一个自定义 Bridge 网络下，通过容器名（Service Name）实现内部 DNS 通信。
- **外部依赖**: 向量化服务（Embedding）与 Reranker 服务作为外部依赖接入，不纳入 MVP 的 Compose 编排容器。

## 2. 逻辑流程 (Logic Flow)

### 2.1 容器拓扑与启动依赖图

```mermaid
graph TB
    subgraph Host_Network [宿主机网络]
        Port_8000[端口 8000: API]
        Port_5601[端口 5601: WebUI]
    end

    subgraph Internal_Network [Docker Bridge 内部网络]
        direction TB
        
        Backend[1. backend 容器: API 服务]
        Dashboards[2. dashboards 容器: OpenSearch UI]
        OpenSearch[3. opensearch 容器: 存储引擎]

        %% 依赖关系
        Backend -->|依赖| OpenSearch
        Dashboards -->|依赖| OpenSearch
        
        %% 数据卷
        OpenSearch --- DB_Volume[(命名卷: opensearch-data)]
    end

    %% 端口映射
    Port_8000 --- Backend
    Port_5601 --- Dashboards
```

### 2.2 健康检查自检流程

```mermaid
sequenceDiagram
    participant OS as OpenSearch 容器
    participant BE as Backend 容器
    
    OS->>OS: 自检 (curl _cluster/health)
    Note over OS: 变为 Healthy 状态
    
    BE->>OS: 监控依赖 (Condition: service_healthy)
    BE->>BE: 启动后端 API
    BE->>BE: 执行 /health 健康检查端点
```

## 3. 接口定义 (API Definition)

本模块定义了用于基础设施监控的健康检查接口。

### 3.1 外部监控端点
- **GET /health**: 
  - 返回系统全局状态（API、数据库连接、外部模型服务可达性）。
  - 用于容器 Orchestration 层的存活检查 (Liveness) 和就绪检查 (Readiness)。

### 3.2 环境变量约束

- `API_KEY`：全局 API Key，必填。
- `OPENSEARCH_HOST` / `OPENSEARCH_PORT`：容器内访问 OpenSearch。
- `VECTOR_API_URL`：外部 Embedding 服务地址。
- `RERANKER_API_URL`：外部 Reranker 服务地址。

## 4. MVP 运维范围说明

- MVP 阶段只要求三容器稳定运行：`backend`、`opensearch`、`opensearch-dashboards`。
- 性能监控模块在 MVP 后再建设，MVP 期通过结构化日志 + `/health` 做基础可观测性。

## 5. 与其他模块的交互逻辑 (Interaction with other modules)

1. **[系统总体架构设计](system_architecture.md)**: 物理实现了总体架构图中定义的三个核心容器。
2. **[后端 API 与服务逻辑设计](backend_api_design.md)**: 后端 API 服务必须支持通过环境变量读取数据库连接配置。
3. **[数据库与数据模型设计](database_model_design.md)**: 本模块提供持久化卷分配，确保存储模型中的数据持久化存储。

---
**最后更新**: 2026-03-17  
**维护者**: SpecMate
