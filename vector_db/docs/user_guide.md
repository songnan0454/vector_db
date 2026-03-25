# Vector DB 用户使用手册

## 目录

1. [项目简介](#1-项目简介)
2. [环境要求](#2-环境要求)
3. [配置说明](#3-配置说明)
4. [启动服务](#4-启动服务)
5. [API 使用指南](#5-api-使用指南)
   - [5.1 认证方式](#51-认证方式)
   - [5.2 知识库管理](#52-知识库管理)
   - [5.3 文档管理](#53-文档管理)
   - [5.4 检索搜索](#54-检索搜索)
6. [在 OpenSearch Dashboards 查看数据](#6-在-opensearch-dashboards-查看数据)
7. [常见问题排查](#7-常见问题排查)

---

## 1. 项目简介

本项目是一个基于 **OpenSearch** 的向量数据库 RAG 服务，提供以下核心功能：

| 功能 | 说明 |
|---|---|
| 知识库管理 | 创建、更新、删除知识库（对应 OpenSearch 索引） |
| 文档管理 | 上传文本，自动分块 → 向量化 → 写入 OpenSearch |
| 向量搜索 | 基于语义相似度的向量检索 |
| 关键词搜索 | 基于全文检索的关键词匹配 |
| 混合搜索 | 向量 + 关键词加权融合搜索（推荐） |

**技术栈：** FastAPI · OpenSearch · Qwen3-Embedding-4B（向量维度 2560）

---

## 2. 环境要求

- Python 3.10+
- 可访问以下外部服务：

| 服务 | 地址 | 说明 |
|---|---|---|
| OpenSearch 集群 | `https://10.109.2.215:30920` | 向量数据库（3 节点，状态 green） |
| Embedding 服务 | `http://10.109.8.139:8888` | Qwen3-Embedding-4B，接口 `/embed` |
| OpenSearch Dashboards | `http://10.109.2.215:31276` | Web 管理界面 |

---

## 3. 配置说明

### 3.1 复制配置文件

```bash
cp .env.example .env
```

`.env` 文件已包含所有必要配置，无需手动修改即可直接使用：

```dotenv
# 本服务的 API 访问密钥（调用接口时需携带）
API_KEY=b22bS4I_N-AaAZeTz2VUufmY4Ec92aRHpSwfo04QJec

# OpenSearch 外部集群
OPENSEARCH_HOST=10.109.2.215
OPENSEARCH_PORT=30920
OPENSEARCH_USERNAME=admin
OPENSEARCH_PASSWORD=Opensearch@123
OPENSEARCH_USE_SSL=true
OPENSEARCH_VERIFY_CERTS=false

# Embedding 服务
VECTOR_API_URL=http://10.109.8.139:8888
VECTOR_API_KEY=

# Reranker（当前未启用）
RERANKER_API_URL=http://10.109.8.139:8888
```

### 3.2 关键配置项说明

| 变量 | 说明 |
|---|---|
| `API_KEY` | **本服务**的接口访问密钥，所有 API 请求必须携带 |
| `OPENSEARCH_*` | OpenSearch 集群连接信息 |
| `VECTOR_API_URL` | Embedding 模型服务地址（TEI 格式 `/embed` 接口） |
| `RERANKER_API_URL` | Reranker 服务地址（当前 `enabled: false`，暂不生效） |

---

## 4. 启动服务

### 方式一：本地直接运行（开发调试）

```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 方式二：Docker 容器运行

```bash
docker compose up --build
```

### 验证服务启动成功

```bash
curl http://localhost:8000/health
```

返回 `{"status": "ok"}` 说明服务正常。

**Swagger UI 文档地址：** `http://localhost:8000/docs`

---

## 5. API 使用指南

### 5.1 认证方式

所有接口均需在请求头中携带 `X-API-Key`：

```bash
-H 'X-API-Key: b22bS4I_N-AaAZeTz2VUufmY4Ec92aRHpSwfo04QJec'
```

**在 Swagger UI 中认证：**

1. 打开 `http://localhost:8000/docs`
2. 点击右上角 **Authorize** 按钮
3. 在 `X-API-Key` 输入框填入上方 Key，点击 **Authorize**

---

### 5.2 知识库管理

#### 创建知识库

**POST** `/api/v1/knowledge-bases`

```bash
curl -X POST 'http://localhost:8000/api/v1/knowledge-bases' \
  -H 'X-API-Key: b22bS4I_N-AaAZeTz2VUufmY4Ec92aRHpSwfo04QJec' \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "产品知识库",
    "description": "存储产品相关文档"
  }'
```

返回示例：
```json
{
  "code": 200,
  "message": "创建成功",
  "data": {
    "knowledge_base_id": "92c9ac6d-5a2c-4545-a813-399ea7a52911",
    "name": "产品知识库"
  }
}
```

> **重要：** 保存返回的 `knowledge_base_id`，后续所有操作都需要它。

#### 查询所有知识库

**GET** `/api/v1/knowledge-bases`

```bash
curl 'http://localhost:8000/api/v1/knowledge-bases?page=1&page_size=10' \
  -H 'X-API-Key: b22bS4I_N-AaAZeTz2VUufmY4Ec92aRHpSwfo04QJec'
```

#### 删除知识库

**DELETE** `/api/v1/knowledge-bases/{knowledge_base_id}`

```bash
curl -X DELETE 'http://localhost:8000/api/v1/knowledge-bases/92c9ac6d-5a2c-4545-a813-399ea7a52911' \
  -H 'X-API-Key: b22bS4I_N-AaAZeTz2VUufmY4Ec92aRHpSwfo04QJec'
```

---

### 5.3 文档管理

#### 上传文档（必填字段）

**POST** `/api/v1/knowledge-bases/{knowledge_base_id}/document/create_by_text`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `title` | string | ✅ | 文档标题 |
| `doc_name` | string | ✅ | 文档原始文件名（如 `说明书.pdf`） |
| `content` | string | ✅ | 文档正文内容 |
| `metadata` | object | ❌ | 自定义元数据（可选） |
| `auto_vectorize` | bool | ❌ | 是否自动向量化，默认 `true` |

```bash
curl -X POST 'http://localhost:8000/api/v1/knowledge-bases/92c9ac6d-5a2c-4545-a813-399ea7a52911/document/create_by_text' \
  -H 'X-API-Key: b22bS4I_N-AaAZeTz2VUufmY4Ec92aRHpSwfo04QJec' \
  -H 'Content-Type: application/json' \
  -d '{
    "title": "产品说明书",
    "doc_name": "产品说明书.pdf",
    "content": "这是产品介绍正文内容，系统将自动对其进行分块和向量化...",
    "metadata": {
      "source": "官网",
      "category": "产品"
    }
  }'
```

#### 更新文档

**PUT** `/api/v1/knowledge-bases/{knowledge_base_id}/document/update_by_text`

```bash
curl -X PUT 'http://localhost:8000/api/v1/knowledge-bases/92c9ac6d-5a2c-4545-a813-399ea7a52911/document/update_by_text' \
  -H 'X-API-Key: b22bS4I_N-AaAZeTz2VUufmY4Ec92aRHpSwfo04QJec' \
  -H 'Content-Type: application/json' \
  -d '{
    "document_id": "文档ID",
    "content": "更新后的内容"
  }'
```

#### 删除文档

**DELETE** `/api/v1/knowledge-bases/{knowledge_base_id}/document/{document_id}`

```bash
curl -X DELETE 'http://localhost:8000/api/v1/knowledge-bases/92c9ac6d-5a2c-4545-a813-399ea7a52911/document/文档ID' \
  -H 'X-API-Key: b22bS4I_N-AaAZeTz2VUufmY4Ec92aRHpSwfo04QJec'
```

#### 查询文档列表

**GET** `/api/v1/knowledge-bases/{knowledge_base_id}/documents`

```bash
curl 'http://localhost:8000/api/v1/knowledge-bases/92c9ac6d-5a2c-4545-a813-399ea7a52911/documents?page=1&page_size=10' \
  -H 'X-API-Key: b22bS4I_N-AaAZeTz2VUufmY4Ec92aRHpSwfo04QJec'
```

---

### 5.4 检索搜索

#### 混合搜索（推荐）

语义向量 + 关键词加权融合，效果最佳。

**POST** `/api/v1/knowledge-bases/{knowledge_base_id}/search/hybrid`

```bash
curl -X POST 'http://localhost:8000/api/v1/knowledge-bases/92c9ac6d-5a2c-4545-a813-399ea7a52911/search/hybrid' \
  -H 'X-API-Key: b22bS4I_N-AaAZeTz2VUufmY4Ec92aRHpSwfo04QJec' \
  -H 'Content-Type: application/json' \
  -d '{
    "query": "产品的主要功能是什么",
    "max_results": 5,
    "vector_weight": 0.7,
    "keyword_weight": 0.3
  }'
```

#### 向量搜索（纯语义）

**POST** `/api/v1/knowledge-bases/{knowledge_base_id}/search/vector`

```bash
curl -X POST 'http://localhost:8000/api/v1/knowledge-bases/92c9ac6d-5a2c-4545-a813-399ea7a52911/search/vector' \
  -H 'X-API-Key: b22bS4I_N-AaAZeTz2VUufmY4Ec92aRHpSwfo04QJec' \
  -H 'Content-Type: application/json' \
  -d '{
    "query": "产品功能介绍",
    "max_results": 5,
    "min_score": 0.5
  }'
```

#### 关键词搜索（精确匹配）

**POST** `/api/v1/knowledge-bases/{knowledge_base_id}/search/keyword`

```bash
curl -X POST 'http://localhost:8000/api/v1/knowledge-bases/92c9ac6d-5a2c-4545-a813-399ea7a52911/search/keyword' \
  -H 'X-API-Key: b22bS4I_N-AaAZeTz2VUufmY4Ec92aRHpSwfo04QJec' \
  -H 'Content-Type: application/json' \
  -d '{
    "query": "产品说明书",
    "max_results": 5
  }'
```

#### 搜索参数说明

| 参数 | 说明 | 默认值 |
|---|---|---|
| `query` | 搜索问题或关键词 | 必填 |
| `max_results` | 最多返回条数 | `5` |
| `min_score` | 最低相关性分数（0~1） | `0.0` |
| `vector_weight` | 向量得分权重（混合搜索） | `0.7` |
| `keyword_weight` | 关键词得分权重（混合搜索） | `0.3` |

---

## 6. 在 OpenSearch Dashboards 查看数据

### 登录

浏览器访问：`http://10.109.2.215:31276`
- 用户名：`admin`
- 密码：`Opensearch@123`

### 通过 Dev Tools 查询数据

左侧菜单 → **Management** → **Dev Tools**，输入以下查询：

```json
# 查看所有知识库索引
GET _cat/indices/kb_*?v

# 查询指定知识库下所有数据
# 规则：知识库ID中的 - 替换为 _，加前缀 kb_
GET kb_92c9ac6d_5a2c_4545_a813_399ea7a52911/_search
{
  "query": { "match_all": {} },
  "size": 10
}

# 按标题搜索
GET kb_92c9ac6d_5a2c_4545_a813_399ea7a52911/_search
{
  "query": {
    "match": { "title": "产品说明书" }
  }
}
```

> **索引命名规则：** `kb_` + 知识库ID（`-` 替换为 `_`）  
> 例如：`92c9ac6d-5a2c-4545-a813-399ea7a52911` → `kb_92c9ac6d_5a2c_4545_a813_399ea7a52911`

### 通过 Discover 可视化浏览

1. **Management** → **Stack Management** → **Index Patterns** → **Create index pattern**
2. 输入 `kb_*`，下一步选时间字段 `created_at`，点击 **Create**
3. 左侧 **Discover** → 选择 `kb_*` 模式，即可浏览所有文档数据

---

## 7. 常见问题排查

| 错误 | 原因 | 解决方法 |
|---|---|---|
| `401 Unauthorized` | `X-API-Key` 未携带或错误 | 检查请求头是否包含正确的 API Key；重启服务使 `.env` 生效 |
| `400 Field required: doc_name` | 缺少必填字段 `doc_name` | 请求体中加入 `"doc_name": "文件名.txt"` |
| `404 知识库不存在` | `knowledge_base_id` 错误 | 先调用 GET `/api/v1/knowledge-bases` 确认 ID |
| OpenSearch 连接失败 | 端口或 SSL 配置错误 | 确认 `OPENSEARCH_PORT=30920`，`OPENSEARCH_USE_SSL=true` |
| Embedding 失败 | 服务不可达 | 检查 `http://10.109.8.139:8888/health` 是否返回 `{"status":"ok"}` |
