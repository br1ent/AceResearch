# AceResearch 研思

> 基于 LangGraph 多 Agent 协作的深度研究平台

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![Vue](https://img.shields.io/badge/Vue-3.x-green.svg)](https://vuejs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688.svg)](https://fastapi.tiangolo.com/)

AceResearch（研思）提供三个研究入口。研究助手用于查找论文和解释概念，研究模式根据用户确认的提纲生成带参考来源的报告，文献库检索用于总结已上传的 PDF 和基于原文问答。

## 核心特性

- **多 Agent 协作** — Planner、Researcher、Analyst、Writer、Reviewer 五个 Agent 自动完成深度研究
- **研究流水线** — 主题规划 → 用户确认或调整提纲 → 并行搜索 → 综合分析 → 报告撰写 → 质量审查（最多重写 1 次）
- **并发与可靠性** — Researcher 基于 asyncio.gather 并行检索，Semaphore 限流 + 单路超时降级 + 来源不足显式失败
- **RAG 文献库** — 上传 PDF 文献，切片 + 向量检索 + 重排序，精准文献问答
- **流式对话** — SSE 实时推送，用户即时看到 AI 回复内容
- **独立记忆** — 研究助手和文献库对话各自拥有独立记忆，文献库模式每轮独立检索无历史污染
- **报告广场** — 一键发布报告到广场，全站用户可浏览、点赞，支持按标题/作者搜索和点赞量/日期排序
- **用户级 API Key** — 用户在个人资料页配置自己的 DeepSeek / 阿里云百炼 Key，未配置则对应功能不可用
- **Token 安全** — Redis 白名单机制，logout 后 Token 立即失效
- **结构化日志** — loguru 结构化日志 + 关联 ID 追踪单份报告跨节点链路，按节点/状态/日期分文件、保留 7 天

## 快速开始

### 前置条件

- Python 3.11+
- Node.js 22.18.0 至 22.x，或 24.12.0 及以上（与前端 package.json 一致）
- MySQL 8.0+
- Redis 7+
- Tavily API Key（供网页检索使用，平台全局配置）
- 大模型调用使用**用户自行申请的 API Key**（DeepSeek 与阿里云百炼），无需在服务端配置：
  - DeepSeek：https://platform.deepseek.com/api_keys
  - 阿里云百炼（嵌入 + 重排序 + Workspace ID）：https://bailian.console.aliyun.com/cn-beijing/model/settings/api-key

### 安装 Redis

```bash
docker run -d --name redis -p 6379:6379 redis:7-alpine
```

### 后端安装

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r ../requirements.txt
```

### 前端安装

```bash
cd frontend
npm ci
npm run build
```

首次启动后端前请先完成前端构建。后端启动时会挂载构建生成的 `frontend/dist/assets/`。

### 配置环境变量

在 `backend/` 目录下创建 `.env` 文件：

```env
# 数据库
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=smart_research

# JWT
SECRET_KEY=your-secret-key
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# Redis
REDIS_URL=redis://localhost:6379/0

# Tavily（联网搜索）
TAVILY_API_KEY=your-tavily-api-key

# OpenAlex（学术检索，API Key 可选）
OPENALEX_BASE_URL=https://api.openalex.org
OPENALEX_API_KEY=

# 文献库重排序
RERANK_MODEL=qwen3-rerank
RERANK_TOP_N=3
```

### 创建数据库

```sql
CREATE DATABASE smart_research CHARACTER SET utf8mb4;
```

### 启动服务

**后端**（自动创建数据库表）：

```bash
cd backend
uvicorn main:app --reload --port 8000
```

首次部署时，待后端建表完成，在 MySQL 客户端中向空的 `agent_prompts` 表导入仓库根目录的 [agent_prompts.sql](agent_prompts.sql)。脚本中的库名为 `smart_research`，使用其他库名时请先调整。已有部署请按模式和阶段核对提示词，保留本地定制内容。

**前端**（另开终端，从仓库根目录运行）：

```bash
cd frontend
npm run dev
```

访问 http://localhost:5173 即可使用。

### 生产部署

```bash
cd frontend && npm run build
```

后端自动托管 `frontend/dist/` 静态文件，访问 http://localhost:8000 即可。

## 功能概览

| 功能 | 说明 |
|------|------|
| **研究助手模式** | OpenAlex 论文检索、按编号追问、概念解释 |
| **研究模式** | 五 Agent 协作，主题规划 → 搜索 → 分析 → 撰写 → 审查 |
| **文献库 RAG** | PDF 文献上传，切片 + 向量召回(10) + 重排序(3) |
| **报告广场** | 发布报告到广场，点赞/搜索/排序（登录可用） |
| **首页统计** | 今日发布报告数、今日研究次数（公开） |
| **用户 API Key** | 个人资料页配置 DeepSeek / 百炼 Key，按用户缓存客户端 |
| **实时进度** | WebSocket 推送研究进度，可视化每个 Agent 工作状态 |
| **Token 管理** | Redis 白名单，logout 后 Token 立即失效 |
| **用户缓存** | Redis 缓存用户信息，减少 DB 查询 |
| **结构化日志** | loguru 关联 ID + 节点耗时/token 埋点，按节点/状态/日期分文件 |

## 系统架构

Vue 前端通过 REST 管理文献、会话和报告，通过 SSE 接收聊天回答，通过 WebSocket 接收报告方案和执行进度。

| 入口 | 后端处理 | 持久化 |
|------|----------|--------|
| 研究助手 | ChatGraph 组装上下文，按需调用论文和网页检索工具 | MySQL 保存消息、论文列表和研究偏好 |
| 研究模式 | 规划、检索、分析、写作与审查 | MySQL 保存报告、参考来源、审查记录和导读 |
| 文献库检索 | 检索 PDF 片段，重排序并根据原文回答 | ChromaDB 保存向量，MySQL 保存文献记录、消息和阅读偏好 |

## 技术栈

| 层级 | 技术 |
|------|------|
| **后端框架** | FastAPI + Uvicorn |
| **AI 编排** | LangGraph + LangChain |
| **LLM** | DeepSeek (OpenAI 兼容接口) |
| **向量数据库** | ChromaDB |
| **嵌入模型** | 阿里云百炼 text-embedding-v4 (1024 维) |
| **重排序** | 阿里云百炼 qwen3-rerank (DashScope 标准 API) |
| **数据库** | MySQL + SQLAlchemy 2.0 |
| **缓存** | Redis (Token 白名单 / User 缓存) |
| **搜索引擎** | Tavily（网页）和 OpenAlex（论文） |
| **前端** | Vue 3 + Vite + Pinia + Tailwind CSS 4 + DaisyUI 5 |
| **认证** | JWT + BCrypt + Redis 白名单 |
| **日志** | loguru（结构化 JSON + 关联 ID + 每日滚动） |

## 研究助手与记忆

按主题或年份查论文时，每次返回一组最多 5 篇的结果，每篇展示标题、作者、发表年份、摘要节选和推荐理由。打开历史对话后，仍可按编号追问，例如“第二篇里的召回率是什么意思？”。需要总结文献时，请在文献库检索中上传 PDF 并提问。

论文编号来自当前会话保存的结果。跨会话偏好由研究助手和文献库共用的单节点记忆提取图处理。每个会话累计 5 条用户发言时，后台使用最近 5 条发言和已有摘要提取偏好，此后每 5 条触发一次。图根据当前模式读取和更新用户字段：研究助手使用 `users.memory`，文献库使用 `users.kb_memory`。

## 文献库 RAG

### 文献管理

- 仅支持 **PDF (.pdf)** 文件上传
- 每用户最多 50 份文献，每份不超过 30MB
- 上传后异步解析 → 切片 → 向量化 → 存入 ChromaDB

### 文本切片

用 PyMuPDF 提取 PDF 全文，再按 RecursiveCharacterTextSplitter 切片，相邻短块自动合并避免碎片化。

### 检索流程

```
用户提问
  → Embedding 向量召回 10 条候选
  → qwen3-rerank 重排序 → 返回 Top-3
  → 返回带文献标题的片段，供模型回答
```

重排序不可用时，服务按向量召回顺序返回候选片段。

### 对话策略

文献库模式每轮**独立检索**，不拼接历史消息到上下文，避免 LLM 依赖上一轮的检索结果而跳过搜索。

## 回归测试与评测

从仓库根目录进入后端目录，运行论文检索、连续追问和记忆隔离的回归测试。用例使用 SQLite 和模拟模型。

```bash
cd backend
python -m unittest discover -s tests -p "test_*.py" -v
```

以下评测也在 `backend/` 下运行。RAG 评测使用 `RAG_EVAL_USER_ID` 指定的用户（默认 8），需要其文献库已收录对应测试材料，并配置百炼服务，报告评测需要运行中的后端、Redis 和已配置 DeepSeek Key 的评测账号。

```bash
python tests/ace_eval_rag.py
python tests/ace_eval_rewrite.py
```

## 报告广场

- 用户在「我的报告」点击发布，报告（标题快照 + 正文）进入广场
- 广场列表支持按标题/作者搜索、按点赞量或发布日期排序、点赞/取消点赞（每人每报告一次）
- 报告正文从 `reports` 实时读取；取消发布或删除报告会级联清理分享与点赞记录

## 用户 API Key

- 用户在「个人资料 → 模型 API 配置」中填写自己的 DeepSeek API Key、阿里云百炼 API Key 和 Workspace ID（页面提供申请入口链接，模型名只读展示）
- 后端按用户构建 LLM / Embedding 客户端并缓存；Key 变更后缓存自动失效
- 未配置 Key 的用户无法使用对应功能：DeepSeek Key 缺失不能使用研究助手/研究，百炼 Key 缺失不能使用文献库
- Key 仅存于数据库，接口只返回掩码（`sk-****1234`）

## 研究模式流程

在研究模式输入主题后，先检查或修改提纲。确认后，系统开始检索资料、撰写和审查报告。

生成报告时，Researcher 同时检索 Tavily 网页和 OpenAlex 论文。任一路不可用时，只要合并后的来源数量达到要求即可继续生成。检索内容用于分析和写作，报告只保存参考文献的编号、标题和链接。点击正文引用可查看文献标题并打开原文，底部「参考文献」列表直接链接至原文。

```
用户提交主题
  → Planner 生成大纲 + 子任务
  → 用户确认/修改方案（WebSocket 推送）
  → Researcher 并行检索 Tavily 网页和 OpenAlex 论文，合并去重后统一编号
  → Analyst 综合分析结果
  → Writer 撰写报告
  → Reviewer 质量评估（报告生成时最多重写 1 次）
  → Summarizer 生成摘要
  → 报告保存到"我的报告"
```

### 报告导读

在「我的报告」中打开已完成的报告，可生成后续研究方向。模型根据报告内容判断是否需要附上学习路线。生成的导读保存到 `report_guides`，之后随报告详情一起返回。

## 提示词配置

系统通过 `mode` 和 `stage` 从 MySQL 的 `agent_prompts` 表读取提示词。初始内容见 [agent_prompts.sql](agent_prompts.sql)。

| 用途 | mode | stage |
|------|------|-------|
| 研究助手问答 | `chat` | `assistant` |
| 文献库问答 | `knowledge` | `system` |
| 两个模式共用的记忆提取 | `memory` | `extract` |
| 报告规划、分析、撰写与审查 | `research` | `planner`、`analyst`、`writer`、`reviewer` |
| 报告完成通知摘要 | `research` | `summarizer` |
| 论文卡片推荐理由 | `research` | `academic_recommendation` |
| 报告导读 | `guide` | `system` |

研究助手和文献库的系统提示词缺失时，对话接口返回配置错误。缺少记忆提取提示词时跳过该次更新。缺少推荐理由提示词时仍可展示论文资料。

## 性能基线

下表引用仓库保存的历史测量结果：[报告流程](backend/benchmarks/baseline.json) 和 [检索并发](backend/benchmarks/concurrency.json)。重新运行会调用外部服务，并默认写入同名结果文件。

```bash
# 研究流水线（端到端 / 每节点时延 / token / 打回率），建议 --runs 20 取正式基线
cd backend
python -m benchmarks.run_baseline --runs 20

# 检索并发（串行 vs 并行加速比）
python -m benchmarks.run_concurrency
```

> 下表为 3 篇冒烟结果（`--runs 3`，P50/P95 因样本少会偏近）。正式基线请用 20 篇。

| 指标 | 基线值 | 说明 |
|------|--------|------|
| 端到端时延 P50 / P95 | 124.4s / 124.4s | 提交主题 → 报告完成 + 总结 |
| 每报告 token（input/output） | 47.3K / 16.6K（总 64.0K） | 五节点 + 总结累计 |
| 每节点时延 P50 | Planner 6.6s · Researcher 7.6s · Analyst 33.7s · Writer 55.3s · Reviewer 7.6s · Summarizer 4.4s | 瓶颈在 Writer/Analyst（LLM 生成），不在搜索 |
| Reviewer 打回率 | 0%（0/3） | 触发重写次数 / 报告数 |
| Prompt 缓存命中 token | 0 | `input_token_details.cache_read`，基线阶段尚未命中 |
| 检索并发 | 串行 14.4s → 并行 3.9s（3.73×） | asyncio.gather + Semaphore(5) 并行检索 |

数据落地：`backend/benchmarks/baseline.json`（研究）。

## 日志系统

基于 loguru 的结构化日志，三个输出：

| Sink | 用途 |
|------|------|
| 控制台 | 开发时实时查看 |
| `log/{节点}_{状态}_{日期}.log` | 人看，按 Agent 节点 / 错误级别 / 日期分文件 |
| `log/app.jsonl` | 机器看，结构化 JSON，用于检索统计 |

- **关联 ID**：`conversation_id` / `report_id` / `user_id` 通过 loguru `contextualize`（contextvars）绑定，随 asyncio 任务自动传播，单份报告跨 5 个节点的日志带同一 `report_id`，可 `grep` 还原完整链路。
- **节点 span**：每个 Agent 节点完成时记一条「节点 + 时延 + token」日志，实时看到瓶颈与成本分布。
- **文件命名**：`{模块名称}_{状态}_{年-月-日}.log`，模块名称 = Agent 节点名（非节点日志归入 `app`），状态分 `error`（WARNING 及以上）/ `info`（其余）。
- **滚动与保留**：每日 0 点自然滚动到新文件，自动清理 7 天前的日志。

```
2026-11-22 21:04:25.205 | INFO | conv=12 report=45 | summarizer | summarizer 完成 | 3.1s | 2051 tokens
```

## Redis 缓存设计

| 功能 | Key | TTL | 说明 |
|------|-----|-----|------|
| Token 白名单 | `token:{jti}` | 与 JWT 一致 | logout 时删除，实现主动吊销 |
| User 缓存 | `user:{id}` | 5 分钟 | 避免每次请求 `SELECT` users |

## 项目结构

```
AceResearch/
├── backend/
│   ├── main.py                   # FastAPI 入口，路由注册
│   ├── agents/
│   │   ├── chat/                 # 研究助手/文献库 Agent (ChatGraph + ReAct)
│   │   ├── research/             # 研究 Agent (Planner/Researcher/Analyst/Writer/Reviewer)
│   │   ├── guide/                # 报告导读
│   │   └── memory/               # 记忆提取 Agent
│   ├── services/
│   │   ├── chat/                 # 对话服务 (SSE 流式)
│   │   ├── research/             # 研究任务调度
│   │   ├── knowledge_base/       # 文献上传、切片、RAG 检索
│   │   └── user/                 # 用户服务
│   ├── routers/                  # FastAPI 路由 (REST + WebSocket)
│   ├── models/                   # SQLAlchemy ORM 模型
│   ├── schemas/                  # Pydantic Schema
│   ├── config/                   # 配置 (settings / agents / prompts / knowledge_base)
│   ├── utils/                    # 工具 (auth / user_llm / logger / telemetry / ws_manager / redis)
│   ├── benchmarks/               # 基准评测脚本 (baseline / concurrency)
│   └── tests/                    # 回归测试与评测（对话 / 记忆 / 检索 / 报告）
├── frontend/
│   └── src/
│       ├── views/                # 页面 (聊天 / 文献库 / 报告 / 用户)
│       ├── stores/               # Pinia 状态管理
│       ├── components/           # 通用组件
│       ├── router/               # 路由配置
│       └── js/                   # HTTP 客户端
├── requirements.txt
└── README.md
```

## API 路由

### 认证

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/user/register` | 注册 |
| POST | `/api/user/login` | 登录，签发 JWT 并写入 Redis 白名单 |
| POST | `/api/user/logout` | 注销并撤销当前用户的 Token |
| POST | `/api/user/refresh` | 刷新 Access Token |
| POST | `/api/user/reset-password` | 重置密码 |
| GET  | `/api/user/me` | 获取当前用户信息 |
| PUT  | `/api/user/profile` | 更新个人资料（自动失效 User 缓存） |
| POST | `/api/user/avatar` | 上传头像 |
| GET  | `/api/user/apikeys` | 获取 API Key 配置状态（掩码）与只读模型名 |
| POST | `/api/user/apikeys` | 保存 API Key（DeepSeek / 百炼 / Workspace ID） |
| POST | `/api/user/apikeys/delete` | 清除指定的 API Key |

### 对话

| 方法 | 路径 | 说明 |
|------|------|------|
| GET    | `/api/chat/conversations` | 对话列表 |
| POST   | `/api/chat/conversations` | 新建对话 |
| GET    | `/api/chat/conversations/search` | 按标题搜索对话 |
| POST   | `/api/chat/conversations/{id}/title` | 重命名对话 |
| DELETE | `/api/chat/conversations/{id}` | 删除对话 |
| GET    | `/api/chat/conversations/{id}/messages` | 消息历史 |
| GET    | `/api/chat/conversations/{id}/report` | 获取研究报告 |
| POST   | `/api/chat/send` | 发起研究（WebSocket 进度） |
| POST   | `/api/chat/send/stream` | 研究助手/文献库流式输出（SSE） |

### 提示词

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/prompts` | 列出提示词及内容 |
| GET | `/api/prompts/{id}` | 获取指定提示词（需登录） |
| PUT | `/api/prompts/{id}` | 更新共享提示词的 content 字段（需登录） |

### 研究

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/chat/research/confirm` | 确认方案，开始执行 |
| POST | `/api/chat/research/revise` | 修改方案，重新规划 |

### 文献库

| 方法 | 路径 | 说明 |
|------|------|------|
| GET    | `/api/kb/documents` | 文献列表 |
| GET    | `/api/kb/documents/count` | 文献数量 |
| POST   | `/api/kb/documents/upload` | 上传文献（仅 .pdf） |
| DELETE | `/api/kb/documents/{id}` | 删除文献 |

### 报告

| 方法 | 路径 | 说明 |
|------|------|------|
| GET    | `/api/reports` | 报告列表（含发布状态） |
| GET    | `/api/reports/{id}` | 报告详情 |
| DELETE | `/api/reports/{id}` | 删除报告 |
| POST | `/api/reports/{id}/guide` | 生成报告导读 |

### 报告广场

| 方法 | 路径 | 说明 |
|------|------|------|
| GET    | `/api/plaza/stats/today` | 今日统计（公开）：发布报告数 / 研究次数 |
| GET    | `/api/plaza/reports` | 广场列表（标题/作者搜索，点赞量/日期排序，分页） |
| GET    | `/api/plaza/reports/{id}` | 广场报告全文 |
| POST   | `/api/plaza/reports/{id}/like` | 点赞 / 取消点赞 |
| POST   | `/api/plaza/publish/{report_id}` | 发布报告到广场 |
| DELETE | `/api/plaza/publish/{report_id}` | 从广场取消发布 |

### WebSocket

| 路径 | 说明 |
|------|------|
| `/ws/{conversation_id}?token=...` | 研究进度实时推送 |

## 环境变量

| 变量 | 说明 | 默认值 | 必填 |
|------|------|--------|------|
| `DB_HOST` | MySQL 地址 | `localhost` | 是 |
| `DB_PORT` | MySQL 端口 | `3306` | 是 |
| `DB_USER` | MySQL 用户名 | `root` | 是 |
| `DB_PASSWORD` | MySQL 密码 | - | 是 |
| `DB_NAME` | 数据库名 | `smart_research` | 是 |
| `SECRET_KEY` | JWT 密钥 | - | 是 |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token 过期（分钟） | `30` | 否 |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh Token 过期（天） | `7` | 否 |
| `REDIS_URL` | Redis 连接地址 | `redis://localhost:6379/0` | 是 |
| `DEEPSEEK_BASE_URL` | DeepSeek API 地址 | `https://api.deepseek.com/v1` | 否 |
| `DEEPSEEK_MODEL` | 模型名 | `deepseek-v4-flash` | 否 |
| `DEEPSEEK_MAX_TOKENS` | 最大输出 Token | `8192` | 否 |
| `OPENALEX_BASE_URL` | 论文检索服务地址 | `https://api.openalex.org` | 否 |
| `OPENALEX_API_KEY` | OpenAlex 服务凭据 | 空 | 按服务配置 |
| `TAVILY_API_KEY` | Tavily 搜索 Key | - | 网页检索需要 |
| `EMBEDDING_API_KEY` | RAG 评测用百炼 Key；应用侧使用用户配置 | - | 否 |
| `RERANK_WORKSPACE_ID` | RAG 评测用 Workspace ID；应用侧使用用户配置 | - | 否 |
| `RERANK_MODEL` | 重排序模型 | `qwen3-rerank` | 否 |
| `RERANK_TOP_N` | 重排序返回条数 | `3` | 否 |
| `CHUNK_SIZE` | 分块大小（字符） | `800` | 否 |
| `CHUNK_OVERLAP` | 分块重叠（字符） | `100` | 否 |
| `RECALL_K` | 向量召回条数 | `10` | 否 |
| `MAX_DOCUMENTS_PER_USER` | 每用户文献上限 | `50` | 否 |
| `MAX_FILE_SIZE_MB` | 上传文件上限（MB） | `30` | 否 |

## 数据模型

### MySQL

| 表 | 说明 | 关键字段 |
|----|------|----------|
| `users` | 用户 | id, username, email, password_hash, photo, memory, kb_memory, deepseek_api_key, dashscope_api_key, dashscope_workspace_id |
| `conversations` | 对话 | id, user_id, title, mode (chat/research/knowledge) |
| `messages` | 消息 | id, conversation_id, role, content, msg_type |
| `report_guides` | 报告导读 | report_id, result |
| `reports` | 报告 | id, conversation_id, title, content, status, reviewer_rewrite_count |
| `report_shares` | 广场发布 | id, report_id, publisher_id, title, like_count |
| `report_likes` | 广场点赞 | id, share_id, user_id（联合唯一） |
| `knowledge_documents` | 文献 | id, user_id, title, file_type, chunk_count, status |
| `agent_prompts` | 提示词 | id, mode, stage, content |


### ChromaDB

每个用户独立 collection（`user_{id}_kb`），存储文献切片的 1024 维向量，支持 top-k 检索 + 重排序。

## 许可证

MIT License
