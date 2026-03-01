# AGENTS.md

## Cursor Cloud specific instructions

### 服务概览

MoleAI 是全栈 AI 分子生物学平台，包含两个服务：

| 服务 | 端口 | 启动命令 |
|------|------|----------|
| FastAPI 后端 | 8000 | `cd backend && uvicorn app.main:app --reload --port 8000` |
| Next.js 前端 | 3000 | `cd frontend && pnpm dev --port 3000` |

数据库为 SQLite（自动创建于 `backend/data/moleai.db`），无需单独启动。

### 开发注意事项

- 开发命令见 `CLAUDE.md` "开发命令" 章节，lint/test/build 命令均在其中。
- 后端安装脚本会将可执行文件放入 `~/.local/bin`，运行 `uvicorn`、`ruff`、`pytest` 等命令前需确保 `$HOME/.local/bin` 在 `PATH` 中。
- 后端 `.env` 文件需从 `.env.example` 复制创建（`cp backend/.env.example backend/.env`）。没有 `ANTHROPIC_API_KEY` 时 LLM 引物设计功能不可用，但其余 CRUD 功能正常。
- 前端 `pnpm install` 会出现 `msw` build script 被忽略的警告，属正常现象，不影响功能。
- 后端 API 路由不带尾部斜杠（如 `POST /api/v1/projects`），FastAPI 会将带尾部斜杠的请求 307 重定向。
- 当前无后端测试文件（`backend/tests/` 为空），`pytest` 会返回 exit code 5（无测试收集）。
- 前端构建使用 Turbopack（Next.js 16 默认）。
