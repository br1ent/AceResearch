# AceResearch 研思

> 基于 LangGraph 多 Agent 协作的深度研究平台

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![Vue](https://img.shields.io/badge/Vue-3.x-green.svg)](https://vuejs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688.svg)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

AceResearch 是一个基于大语言模型的智能研究平台，通过多个 AI Agent 协作自动完成从规划、搜索到撰写报告的全流程深度研究。同时支持智能对话、联网搜索、个人文献库 RAG 问答等多种交互模式。

## 核心特性

- **多 Agent 协作** — Planner、Researcher、Analyst、Writer、Reviewer 五个 Agent 自动完成深度研究
- **研究流水线** — 主题规划 → 并行搜索 → 综合分析 → 报告撰写 → 质量审查（最多 2 次重写），全流程自动化
- **并发与可靠性** — Researcher 基于 asyncio.gather 并行检索，Semaphore 限流 + 单路超时降级 + 来源不足显式失败
- **RAG 文献库** — 上传 PDF 文献，切片 + 向量检索 + 重排序，精准文献问答
- **流式对话** — SSE 实时推送，用户即时看到 AI 回复内容
- **独立记忆** — 闲聊和文献库对话各自拥有独立记忆，文献库模式每轮独立检索无历史污染
- **报告广场** — 一键发布报告到广场，全站用户可浏览、点赞，支持按标题/作者搜索和点赞量/日期排序
- **用户级 API Key** — 用户在个人资料页配置自己的 DeepSeek / 阿里云百炼 Key，未配置则对应功能不可用
- **Token 安全** — Redis 白名单机制，logout 后 Token 立即失效
- **结构化日志** — loguru 结构化日志 + 关联 ID 追踪单份报告跨节点链路，按节点/状态/日期分文件、保留 7 天

## 快速开始

### 前置条件

- Python 3.11+
- Node.js 18+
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
npm install
```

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

# DeepSeek（可选，仅作全局兜底；实际调用使用用户自己配置的 Key）
DEEPSEEK_API_KEY=your-deepseek-api-key

# Tavily（联网搜索）
TAVILY_API_KEY=your-tavily-api-key

# OpenAlex（学术检索，API Key 可选）
OPENALEX_BASE_URL=https://api.openalex.org
OPENALEX_API_KEY=

# 嵌入 + 重排序（可选，仅作全局兜底；实际调用使用用户自己配置的百炼 Key / Workspace ID）
EMBEDDING_API_KEY=sk-ws-xxx
RERANK_WORKSPACE_ID=llm-xxx
RERANK_MODEL=qwen3-rerank
RERANK_TOP_N=3

# 和风天气（可选）
QWEATHER_API_HOST=p86apyurp3.re.qweatherapi.com
QWEATHER_API_KEY=your-qweather-key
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

**前端**（开发模式）：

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
| **闲聊模式** | DeepSeek + Tool Calling（联网搜索、天气、时间） |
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

```
┌─────────────────────────────────────────────────────────┐
│                   前端 (Vue 3 + Vite)                │
│       Tailwind CSS 4 + DaisyUI 5 + Pinia            │
├─────────────────────────────────────────────────────────┤
│              SSE / WebSocket / REST                 │
├─────────────────────────────────────────────────────────┤
│                  后端 (FastAPI)                      │
├────────────┬───────────────────┬────────────────────────┤
│  闲聊模式   │    研究模式       │     文献库 RAG         │
│ ChatGraph  │ Planning + Exec │  ChatGraph (KB Tools)│
│ + ReAct    │   Workflow      │  + 切片 + 重排序    │
├────────────┴────────────────────┴───────────────────────┤
│               LangGraph (Agent 编排)                 │
├──────────────────────┬──────────────────────────────────┤
│   MySQL (ORM)      │ ChromaDB (向量) │ Redis (缓存)   │
└──────────────────────┴─────────────────┴────────────────┘
```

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
| **搜索引擎** | Tavily Search API |
| **前端** | Vue 3 + Vite + Pinia + Tailwind CSS 4 + DaisyUI 5 |
| **认证** | JWT + BCrypt + Redis 黑名单 |
| **日志** | loguru（结构化 JSON + 关联 ID + 每日滚动） |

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
  → 返回格式化文本
```

### 对话策略

文献库模式每轮**独立检索**，不拼接历史消息到上下文，避免 LLM 依赖上一轮的检索结果而跳过搜索。

### 评测

```bash
# RAG 检索准确率（41 条查询，Recall@3 / MRR）
cd backend && python -m backend.tests.ace_eval_rag

# 报告重写率评测（5 篇）
cd backend && python -m backend.tests.ace_eval_rewrite
```

## 报告广场

- 用户在「我的报告」点击发布，报告（标题快照 + 正文）进入广场
- 广场列表支持按标题/作者搜索、按点赞量或发布日期排序、点赞/取消点赞（每人每报告一次）
- 报告正文从 `reports` 实时读取；取消发布或删除报告会级联清理分享与点赞记录

## 用户 API Key

- 用户在「个人资料 → 模型 API 配置」中填写自己的 DeepSeek API Key、阿里云百炼 API Key 和 Workspace ID（页面提供申请入口链接，模型名只读展示）
- 后端按用户构建 LLM / Embedding 客户端并缓存；Key 变更后缓存自动失效
- 未配置 Key 的用户无法使用对应功能：DeepSeek Key 缺失不能使用闲聊/研究，百炼 Key 缺失不能使用文献库
- Key 仅存于数据库，接口只返回掩码（`sk-****1234`）

## 研究模式流程

输入框上方可切换「生成报告」和「学术检索」。学术检索按 OpenAlex 相关性展示最多 5 篇论文，包含作者、年份、摘要节选、论文链接和 DeepSeek 生成的简短推荐理由。检索结果会保存在当前对话。推荐提示词从 `agent_prompts` 表读取，使用 `mode=research`、`stage=academic_recommendation`。缺少提示词、DeepSeek Key 或推荐生成失败时，仍可查看论文资料。

### 报告导读

用户可在「我的报告」中为已完成的报告生成导读。同一次模型调用生成研究方向，并根据报告正文判断是否适用学习路线。结果保存到 `report_guides`，再次打开报告时直接读取。

在 `agent_prompts` 表配置 `mode=guide`、`stage=system`，将 Guide 的系统提示词填入 `content` 字段。已按旧方式配置的部署可把原 Guide 记录的 `mode` 和 `stage` 改为这两个值。

Agent 系统提示词统一从数据库读取。闲聊使用 `chat/system`，文献库问答使用 `knowledge/system`。研究报告各节点使用 `research` 下的对应阶段。缺少必需的提示词时，相关请求会提示配置缺失。缺少 `research/summarizer` 时，报告完成后展示简短的完成通知。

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

## 性能基线（第 0 步）

> 先量基线，再谈优化。数据由 `backend/benchmarks/` 脚本生成，可复现。

```bash
# 研究流水线（端到端 / 每节点时延 / token / 打回率），建议 --runs 20 取正式基线
cd backend && python -m backend.benchmarks.run_baseline --runs 20

# 检索并发（串行 vs 并行加速比）
cd backend && python -m backend.benchmarks.run_concurrency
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
│   │   ├── chat/                 # 闲聊/文献库 Agent (ChatGraph + ReAct)
│   │   ├── research/             # 研究 Agent (Planner/Researcher/Analyst/Writer/Reviewer)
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
│   └── tests/                    # 评测脚本 (检索评估 / 报告重写率)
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
| POST | `/api/user/logout` | 注销，删除 Redis 中所有 Token |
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
| POST   | `/api/chat/conversations/{id}/title` | 重命名对话 |
| DELETE | `/api/chat/conversations/{id}` | 删除对话 |
| GET    | `/api/chat/conversations/{id}/messages` | 消息历史 |
| GET    | `/api/chat/conversations/{id}/report` | 获取研究报告 |
| POST   | `/api/chat/send` | 发起研究（WebSocket 进度） |
| POST   | `/api/chat/send/stream` | 闲聊/文献库流式输出（SSE） |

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
| GET    | `/api/reports/` | 报告列表（含发布状态） |
| GET    | `/api/reports/{id}` | 报告详情 |
| DELETE | `/api/reports/{id}` | 删除报告 |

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
| `DEEPSEEK_API_KEY` | DeepSeek API Key（全局兜底，实际由用户配置） | - | 否 |
| `DEEPSEEK_BASE_URL` | DeepSeek API 地址 | `https://api.deepseek.com/v1` | 否 |
| `DEEPSEEK_MODEL` | 模型名 | `deepseek-v4-flash` | 否 |
| `DEEPSEEK_MAX_TOKENS` | 最大输出 Token | `8192` | 否 |
| `TAVILY_API_KEY` | Tavily 搜索 Key | - | 网页检索需要 |
| `EMBEDDING_API_KEY` | 百炼 API Key（全局兜底，实际由用户配置） | - | 否 |
| `RERANK_WORKSPACE_ID` | 百炼 Workspace ID（全局兜底，实际由用户配置） | - | 否 |
| `RERANK_MODEL` | 重排序模型 | `qwen3-rerank` | 否 |
| `RERANK_TOP_N` | 重排序返回条数 | `3` | 否 |
| `CHUNK_SIZE` | 分块大小（字符） | `800` | 否 |
| `CHUNK_OVERLAP` | 分块重叠（字符） | `100` | 否 |
| `RECALL_K` | 向量召回条数 | `10` | 否 |
| `MAX_DOCUMENTS_PER_USER` | 每用户文献上限 | `50` | 否 |
| `MAX_FILE_SIZE_MB` | 上传文件上限（MB） | `30` | 否 |
| `QWEATHER_API_HOST` | 和风天气 Host | - | 否 |
| `QWEATHER_API_KEY` | 和风天气 Key | - | 否 |

## 数据模型

### MySQL

| 表 | 说明 | 关键字段 |
|----|------|----------|
| `users` | 用户 | id, username, email, password_hash, photo, memory, kb_memory, deepseek_api_key, dashscope_api_key, dashscope_workspace_id |
| `conversations` | 对话 | id, user_id, title, mode (chat/research/knowledge) |
| `messages` | 消息 | id, conversation_id, role, content, msg_type |
| `reports` | 报告 | id, conversation_id, title, content, status, reviewer_rewrite_count |
| `report_shares` | 广场发布 | id, report_id, publisher_id, title, like_count |
| `report_likes` | 广场点赞 | id, share_id, user_id（联合唯一） |
| `knowledge_documents` | 文献 | id, user_id, title, file_type, chunk_count, status |
| `agent_prompts` | 提示词 | id, mode, stage, content |

> users 表的 API Key 相关字段由后端启动时幂等迁移自动添加，无需手动执行 SQL。

### ChromaDB

每个用户独立 collection（`user_{id}_kb`），存储文献切片的 1024 维向量，支持 top-k 检索 + 重排序。

## 许可证

MIT License
