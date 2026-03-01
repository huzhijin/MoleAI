# CLAUDE.md

本文件为 Claude Code (claude.ai/code) 在此仓库中工作时提供指导。

## 语言要求

与用户的所有回复必须使用中文。代码注释、commit 消息、文档内容也使用中文。变量名、函数名等代码标识符保持英文。

## 项目概述

MoleAI 是一个全栈 AI 分子生物学平台，用于 qPCR 引物/探针设计、板布局生成、实验分析和基于 RAG 的知识库。界面语言为中文（zh-CN）。

## 技术栈

- **前端**: Next.js 16 (App Router), React 19, TypeScript 5, Tailwind CSS v4, shadcn/ui (Radix), React Query v5, pnpm
- **后端**: FastAPI, Python 3.10+, SQLAlchemy 2.0 (同步模式, SQLite), Pydantic Settings
- **核心集成**: Anthropic SDK, BioPython, ChromaDB, NCBI Entrez API
- **LLM 供应商**: Anthropic, DeepSeek, Qwen (通义千问), GLM (智谱), Kimi (月之暗面) -- 均通过 `llm_client.py` 中的 OpenAI 兼容 API 适配器调用

## 开发命令

### 前端 (`/frontend`, 使用 pnpm)

```bash
cd frontend
pnpm install
pnpm dev          # 开发服务器，端口 3000
pnpm build        # 生产构建
pnpm lint         # ESLint 检查
```

### 后端 (`/backend`)

```bash
cd backend
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000   # 开发服务器
pytest                                       # 运行所有测试
pytest tests/test_foo.py -k test_name        # 运行单个测试
ruff check .                                 # 代码检查
ruff format .                                # 代码格式化
```

### 环境变量

将 `.env.example` 复制为 `backend/.env`。必填变量：`ANTHROPIC_API_KEY`、`NCBI_EMAIL`。数据库默认为 `sqlite:///./data/moleai.db`。

## 架构

```
frontend/src/
  app/            # Next.js App Router 页面 (design, sequences, plates, experiments, knowledge, settings)
  components/
    ui/           # shadcn/ui 基础组件 (button, dialog, card 等)
    layout/       # 应用外壳 (侧边栏, 顶栏)
  lib/
    api.ts        # 集中式 API 客户端，包含所有类型定义和请求方法
    providers.tsx # React Query Provider (staleTime 30秒, 重试 1 次)
    utils.ts      # cn() 工具函数

backend/app/
  main.py         # FastAPI 初始化、CORS 中间件、路由挂载、建表
  config.py       # Pydantic Settings (环境变量管理)
  database.py     # SQLAlchemy 引擎、会话工厂、Base 基类
  models/         # ORM 模型: project, sequence, primer_set, plate_layout, experiment, llm_config
  routers/        # 按领域划分的 API 端点 (projects, sequences, primer_design, plates, experiments, knowledge, llm_configs)
  services/       # 业务逻辑层:
    primer_designer.py       # 基于 LLM tool_use 的引物设计编排
    llm_client.py            # 多供应商 LLM 客户端 (Anthropic 原生 + OpenAI 兼容)
    rag_service.py           # SQLite FTS5 知识库，用于 RAG 上下文检索
    ncbi_service.py          # NCBI Entrez 序列获取
    sequence_preprocessor.py # DNA 序列验证和过滤
    plate_generator.py       # qPCR 板布局生成
    result_analyzer.py       # Ct 值分析和扩增效率计算
    knowledge_importer.py    # Excel 实验数据导入解析
```

## 核心设计模式

- **API 版本控制**: 所有端点在 `/api/v1/` 下，路由在 `main.py` 中统一挂载。
- **Router -> Service 分层**: Router 处理 HTTP 层关注点，业务逻辑委托给 Service 层。
- **数据库会话注入**: 通过 `get_db()` 依赖注入。同步 SQLAlchemy，SQLite 使用 `check_same_thread=False`。
- **前端数据获取**: 所有 API 调用通过 `lib/api.ts` 发起，其中定义了与后端模型对应的 TypeScript 类型。React Query 负责缓存和失效管理。
- **LLM 引物设计**: 使用 Claude 的 `tool_use` 功能 -- LLM 在循环中调用工具（NCBI 查询、序列验证、热力学检查）逐步完成引物设计。
- **无认证**: 当前无用户认证，面向单用户本地部署。

## 数据库

SQLite，启动时自动建表（`Base.metadata.create_all`）。暂未配置 Alembic 迁移。核心实体关系：

- `Project` 1:N `Sequence`、`PrimerProbeSet`、`PlateLayout`、`Experiment`
- `Experiment` 1:N `ExperimentResult`（关联 `PrimerProbeSet`）
- `LlmConfig` 和知识库条目独立于项目

## Ruff 配置

行长度上限 100，目标 Python 3.10，启用规则：E, F, I, N, W（见 `pyproject.toml`）。

## 路径别名

前端使用 `@/*` 映射到 `./src/*`（在 tsconfig 中配置）。
