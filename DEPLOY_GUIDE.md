/**
 * 功能：MoleAI 部署指南
 * 作用：面向运维人员和开发者的完整部署文档
 * 创建时间：2026-02-26
 * 最后修改：2026-02-26
 */

# MoleAI 部署指南

> 分子生物学 AI 平台 - 完整部署与运维手册

---

## 目录

- [一、环境要求](#一环境要求)
- [二、快速部署（开发环境）](#二快速部署开发环境)
- [三、生产环境部署](#三生产环境部署)
- [四、Docker 部署](#四docker-部署)
- [五、反向代理配置](#五反向代理配置)
- [六、环境变量参考](#六环境变量参考)
- [七、数据库管理](#七数据库管理)
- [八、常见问题排查](#八常见问题排查)
- [九、备份与恢复](#九备份与恢复)
- [十、更新升级](#十更新升级)
- [十一、系统监控](#十一系统监控)

---

## 一、环境要求

### 1.1 硬件要求

| 配置项 | 最低要求 | 推荐配置 |
|--------|---------|---------|
| CPU | 2 核 | 4 核及以上 |
| 内存 | 4 GB | 8 GB 及以上 |
| 磁盘 | 20 GB | 50 GB 及以上（SSD） |
| 网络 | 可访问外网 | 带宽 10 Mbps 以上 |

> 需要访问外网的原因：系统需要调用 NCBI 基因数据库（美国）和 AI 大模型 API。

### 1.2 软件要求

| 软件 | 版本要求 | 用途 |
|------|---------|------|
| Python | >= 3.10 | 后端运行环境 |
| Node.js | >= 18.0 | 前端运行环境 |
| pnpm | >= 8.0 | 前端包管理器 |
| Git | >= 2.0 | 代码版本管理 |

### 1.3 操作系统支持

| 操作系统 | 支持情况 |
|---------|---------|
| Ubuntu 20.04 / 22.04 / 24.04 | 推荐 |
| CentOS 7 / 8 / Stream 9 | 支持 |
| Debian 11 / 12 | 支持 |
| macOS 12+ | 支持（开发环境） |
| Windows 10/11 + WSL2 | 支持 |

---

## 二、快速部署（开发环境）

适用于本地开发和快速体验。

### 2.1 安装基础环境

**Ubuntu / Debian：**

```bash
# 更新系统包
sudo apt update && sudo apt upgrade -y

# 安装 Python 3.10+
sudo apt install -y python3 python3-pip python3-venv

# 安装 Node.js 18+（使用 NodeSource 源）
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt install -y nodejs

# 安装 pnpm
npm install -g pnpm

# 安装 Git
sudo apt install -y git

# 验证安装
python3 --version    # 应输出 Python 3.10+
node --version       # 应输出 v18+
pnpm --version       # 应输出 8+
```

**CentOS / RHEL：**

```bash
# 安装 Python 3.10+
sudo dnf install -y python3 python3-pip

# 安装 Node.js 18+
curl -fsSL https://rpm.nodesource.com/setup_18.x | sudo bash -
sudo dnf install -y nodejs

# 安装 pnpm
npm install -g pnpm

# 安装 Git
sudo dnf install -y git
```

**macOS：**

```bash
# 使用 Homebrew 安装
brew install python@3.12 node pnpm git

# 验证
python3 --version
node --version
pnpm --version
```

**Windows（需要先安装 WSL2）：**

```powershell
# 在 PowerShell（管理员）中执行
wsl --install

# 重启电脑后，在 WSL2 终端中按照 Ubuntu 步骤操作
```

### 2.2 获取项目代码

```bash
# 如果是从 Git 仓库拉取
git clone <仓库地址> MoleAI
cd MoleAI

# 如果是直接拷贝的项目文件夹
cd /path/to/MoleAI
```

### 2.3 部署后端

```bash
# 进入后端目录
cd backend

# 创建 Python 虚拟环境
python3 -m venv .venv

# 激活虚拟环境
# Linux / macOS:
source .venv/bin/activate
# Windows WSL:
source .venv/bin/activate

# 安装依赖（使用国内镜像加速）
pip install -e ".[dev]" -i https://pypi.tuna.tsinghua.edu.cn/simple

# 如果上面的命令失败，尝试单独安装
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
# 或者手动安装核心依赖
pip install fastapi uvicorn sqlalchemy alembic pydantic-settings \
  biopython anthropic chromadb pandas openpyxl python-multipart \
  httpx aiosqlite -i https://pypi.tuna.tsinghua.edu.cn/simple

# 配置环境变量（复制模板）
cp .env.example .env
# 或者，如果没有 .env.example，手动创建
cat > .env << 'EOF'
ANTHROPIC_API_KEY=
NCBI_EMAIL=your-email@example.com
NCBI_API_KEY=
DATABASE_URL=sqlite:///./data/moleai.db
CORS_ORIGINS=["http://localhost:3000"]
EOF

# 创建数据目录
mkdir -p data

# 启动后端服务（开发模式）
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

后端启动成功后，访问 http://localhost:8000/docs 可以看到 API 文档。

### 2.4 部署前端

打开一个新的终端窗口：

```bash
# 进入前端目录
cd frontend

# 安装依赖（使用国内镜像加速）
pnpm install --registry https://registry.npmmirror.com

# 配置 API 地址
cat > .env.local << 'EOF'
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
EOF

# 启动前端服务（开发模式）
pnpm dev
```

前端启动成功后，访问 http://localhost:3000 即可使用系统。

### 2.5 验证部署

```bash
# 检查后端健康状态
curl http://localhost:8000/api/v1/health

# 期望输出类似：
# {"status":"healthy","timestamp":"2026-02-26T10:00:00.000000"}

# 检查前端是否可访问
curl -s -o /dev/null -w "%{http_code}" http://localhost:3000
# 期望输出：200
```

---

## 三、生产环境部署

### 3.1 创建专用用户

```bash
# 创建系统用户（无登录 Shell）
sudo useradd -r -m -s /bin/bash moleai
sudo passwd moleai

# 创建项目目录
sudo mkdir -p /opt/moleai
sudo chown moleai:moleai /opt/moleai

# 切换到 moleai 用户
sudo su - moleai
```

### 3.2 部署后端

```bash
cd /opt/moleai

# 复制项目文件
# 假设代码已上传到服务器的 /tmp/MoleAI
cp -r /tmp/MoleAI/backend .

cd backend

# 创建虚拟环境
python3 -m venv .venv
source .venv/bin/activate

# 安装依赖
pip install -e . -i https://pypi.tuna.tsinghua.edu.cn/simple

# 配置生产环境变量
cat > .env << 'EOF'
# AI 模型配置（通过前台页面配置，此处可留空）
ANTHROPIC_API_KEY=

# NCBI 配置
NCBI_EMAIL=your-email@example.com
NCBI_API_KEY=

# 数据库配置
DATABASE_URL=sqlite:///./data/moleai.db

# CORS 配置（改为生产域名）
CORS_ORIGINS=["http://your-domain.com","https://your-domain.com"]

# 关闭调试模式
DEBUG=false
EOF

# 创建数据目录
mkdir -p data
```

### 3.3 使用 Gunicorn 运行后端

Gunicorn 是生产级 WSGI/ASGI 服务器，比单独使用 Uvicorn 更稳定。

```bash
# 安装 Gunicorn
pip install gunicorn

# 测试启动
gunicorn app.main:app \
  --worker-class uvicorn.workers.UvicornWorker \
  --workers 4 \
  --bind 0.0.0.0:8000 \
  --timeout 120 \
  --access-logfile /opt/moleai/logs/access.log \
  --error-logfile /opt/moleai/logs/error.log

# 创建日志目录
mkdir -p /opt/moleai/logs
```

### 3.4 创建后端 Systemd 服务

```bash
# 创建服务文件（需要 root 权限）
sudo tee /etc/systemd/system/moleai-backend.service << 'EOF'
[Unit]
Description=MoleAI Backend API Server
After=network.target

[Service]
Type=simple
User=moleai
Group=moleai
WorkingDirectory=/opt/moleai/backend
Environment="PATH=/opt/moleai/backend/.venv/bin:/usr/local/bin:/usr/bin"
ExecStart=/opt/moleai/backend/.venv/bin/gunicorn app.main:app \
  --worker-class uvicorn.workers.UvicornWorker \
  --workers 4 \
  --bind 127.0.0.1:8000 \
  --timeout 120 \
  --access-logfile /opt/moleai/logs/access.log \
  --error-logfile /opt/moleai/logs/error.log
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

# 启动并设置开机自启
sudo systemctl daemon-reload
sudo systemctl enable moleai-backend
sudo systemctl start moleai-backend

# 查看运行状态
sudo systemctl status moleai-backend

# 查看日志
sudo journalctl -u moleai-backend -f
```

### 3.5 构建并部署前端

```bash
cd /opt/moleai

# 复制前端代码
cp -r /tmp/MoleAI/frontend .
cd frontend

# 安装依赖
pnpm install --registry https://registry.npmmirror.com

# 配置生产环境 API 地址
cat > .env.local << 'EOF'
NEXT_PUBLIC_API_BASE_URL=http://your-domain.com/api/v1
EOF

# 构建生产版本
pnpm build

# 测试生产版本
pnpm start -- --port 3000
```

### 3.6 创建前端 Systemd 服务

```bash
sudo tee /etc/systemd/system/moleai-frontend.service << 'EOF'
[Unit]
Description=MoleAI Frontend Web Server
After=network.target moleai-backend.service

[Service]
Type=simple
User=moleai
Group=moleai
WorkingDirectory=/opt/moleai/frontend
Environment="NODE_ENV=production"
Environment="PORT=3000"
ExecStart=/usr/bin/pnpm start --port 3000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable moleai-frontend
sudo systemctl start moleai-frontend
sudo systemctl status moleai-frontend
```

### 3.7 服务管理命令速查

```bash
# 启动服务
sudo systemctl start moleai-backend
sudo systemctl start moleai-frontend

# 停止服务
sudo systemctl stop moleai-backend
sudo systemctl stop moleai-frontend

# 重启服务
sudo systemctl restart moleai-backend
sudo systemctl restart moleai-frontend

# 查看状态
sudo systemctl status moleai-backend
sudo systemctl status moleai-frontend

# 查看日志（实时）
sudo journalctl -u moleai-backend -f
sudo journalctl -u moleai-frontend -f

# 查看最近 100 行日志
sudo journalctl -u moleai-backend -n 100
```

---

## 四、Docker 部署

### 4.1 安装 Docker

```bash
# Ubuntu / Debian
curl -fsSL https://get.docker.com | bash

# 将当前用户加入 docker 组（免 sudo）
sudo usermod -aG docker $USER
# 重新登录使生效

# 安装 Docker Compose 插件
sudo apt install -y docker-compose-plugin

# 验证
docker --version
docker compose version
```

### 4.2 创建 Dockerfile（后端）

在项目根目录创建 `backend/Dockerfile`：

```dockerfile
FROM python:3.12-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY pyproject.toml ./

# 安装 Python 依赖
RUN pip install --no-cache-dir -e . \
    -i https://pypi.tuna.tsinghua.edu.cn/simple \
    && pip install gunicorn

# 复制项目代码
COPY . .

# 创建数据目录
RUN mkdir -p data

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["gunicorn", "app.main:app", \
     "--worker-class", "uvicorn.workers.UvicornWorker", \
     "--workers", "4", \
     "--bind", "0.0.0.0:8000", \
     "--timeout", "120"]
```

### 4.3 创建 Dockerfile（前端）

在项目根目录创建 `frontend/Dockerfile`：

```dockerfile
FROM node:18-alpine AS builder

WORKDIR /app

# 安装 pnpm
RUN npm install -g pnpm

# 复制依赖文件
COPY package.json pnpm-lock.yaml ./

# 安装依赖
RUN pnpm install --frozen-lockfile --registry https://registry.npmmirror.com

# 复制项目代码
COPY . .

# 构建
RUN pnpm build

# 生产镜像
FROM node:18-alpine AS runner

WORKDIR /app

RUN npm install -g pnpm

COPY --from=builder /app/.next ./.next
COPY --from=builder /app/public ./public
COPY --from=builder /app/package.json ./
COPY --from=builder /app/pnpm-lock.yaml ./
COPY --from=builder /app/node_modules ./node_modules

EXPOSE 3000

ENV NODE_ENV=production

CMD ["pnpm", "start", "--port", "3000"]
```

### 4.4 创建 docker-compose.yml

在项目根目录创建 `docker-compose.yml`：

```yaml
version: "3.8"

services:
  backend:
    build: ./backend
    container_name: moleai-backend
    ports:
      - "8000:8000"
    volumes:
      - backend-data:/app/data
      - backend-logs:/app/logs
    env_file:
      - ./backend/.env
    restart: always
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/v1/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  frontend:
    build:
      context: ./frontend
      args:
        - NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
    container_name: moleai-frontend
    ports:
      - "3000:3000"
    depends_on:
      backend:
        condition: service_healthy
    restart: always

volumes:
  backend-data:
  backend-logs:
```

### 4.5 Docker 部署命令

```bash
# 构建并启动（后台运行）
docker compose up -d --build

# 查看运行状态
docker compose ps

# 查看日志
docker compose logs -f

# 查看单个服务日志
docker compose logs -f backend
docker compose logs -f frontend

# 停止服务
docker compose down

# 停止并删除数据卷（会清除数据库）
docker compose down -v

# 重新构建某个服务
docker compose build backend
docker compose up -d backend
```

---

## 五、反向代理配置

### 5.1 Nginx 配置

```bash
# 安装 Nginx
sudo apt install -y nginx

# 创建配置文件
sudo tee /etc/nginx/sites-available/moleai << 'EOF'
server {
    listen 80;
    server_name your-domain.com;

    # 前端页面
    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # 后端 API
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # AI 设计接口可能耗时较长
        proxy_read_timeout 300s;
        proxy_connect_timeout 60s;
        proxy_send_timeout 300s;
    }

    # 文件上传大小限制
    client_max_body_size 50M;
}
EOF

# 启用站点配置
sudo ln -s /etc/nginx/sites-available/moleai /etc/nginx/sites-enabled/

# 删除默认配置（可选）
sudo rm -f /etc/nginx/sites-enabled/default

# 测试配置语法
sudo nginx -t

# 重载 Nginx
sudo systemctl reload nginx
```

### 5.2 配置 HTTPS（推荐）

使用 Let's Encrypt 免费 SSL 证书：

```bash
# 安装 Certbot
sudo apt install -y certbot python3-certbot-nginx

# 申请证书（自动配置 Nginx）
sudo certbot --nginx -d your-domain.com

# 证书自动续期测试
sudo certbot renew --dry-run

# 证书自动续期由 systemd timer 管理，无需手动操作
```

配置 HTTPS 后，记得更新后端的 CORS 配置：

```bash
# 编辑后端 .env 文件
CORS_ORIGINS=["https://your-domain.com"]
```

以及前端的 API 地址：

```bash
# 编辑前端 .env.local
NEXT_PUBLIC_API_BASE_URL=https://your-domain.com/api/v1
```

### 5.3 使用 Nginx 时的 API 转发配置

当前端和后端通过 Nginx 统一对外提供服务时，前端的 API 地址应该指向 Nginx 的地址：

```bash
# frontend/.env.local
# 不需要带端口号，Nginx 会转发
NEXT_PUBLIC_API_BASE_URL=/api/v1
```

同时修改后端 CORS 配置为 Nginx 的域名：

```bash
# backend/.env
CORS_ORIGINS=["https://your-domain.com"]
```

---

## 六、环境变量参考

### 6.1 后端环境变量（backend/.env）

| 变量名 | 必填 | 默认值 | 说明 |
|-------|------|--------|------|
| `DATABASE_URL` | 否 | `sqlite:///./data/moleai.db` | 数据库连接字符串 |
| `NCBI_EMAIL` | 是 | `""` | NCBI API 调用所需的邮箱地址 |
| `NCBI_API_KEY` | 否 | `""` | NCBI API Key（可选，有助于提高请求频率上限） |
| `ANTHROPIC_API_KEY` | 否 | `""` | Anthropic Claude API Key（可通过前台配置替代） |
| `CORS_ORIGINS` | 否 | `["http://localhost:3000"]` | 允许跨域访问的来源列表 |
| `DEBUG` | 否 | `true` | 是否开启调试模式（生产环境设为 `false`） |

### 6.2 前端环境变量（frontend/.env.local）

| 变量名 | 必填 | 默认值 | 说明 |
|-------|------|--------|------|
| `NEXT_PUBLIC_API_BASE_URL` | 是 | `http://localhost:8000/api/v1` | 后端 API 地址 |

### 6.3 数据库连接字符串示例

```bash
# SQLite（默认，适合单机部署）
DATABASE_URL=sqlite:///./data/moleai.db

# PostgreSQL（推荐生产环境）
DATABASE_URL=postgresql://user:password@host:5432/moleai

# MySQL
DATABASE_URL=mysql+pymysql://user:password@host:3306/moleai
```

> 切换到 PostgreSQL 或 MySQL 时，需要额外安装驱动：
> ```bash
> # PostgreSQL
> pip install psycopg2-binary
>
> # MySQL
> pip install pymysql
> ```

---

## 七、数据库管理

### 7.1 数据库位置

默认使用 SQLite，数据库文件位于：

```
backend/data/moleai.db
```

### 7.2 数据库表结构

系统自动创建以下数据表：

| 表名 | 用途 |
|------|------|
| `projects` | 项目信息 |
| `sequences` | 序列数据 |
| `primer_sets` | 引物探针组合 |
| `plate_layouts` | 孔板布局 |
| `experiments` | 实验记录 |
| `llm_configs` | AI 模型配置 |

### 7.3 数据库备份

```bash
# SQLite 备份（直接复制文件）
cp backend/data/moleai.db backend/data/moleai_backup_$(date +%Y%m%d).db

# 定时备份（添加到 crontab）
# 每天凌晨 3 点自动备份
crontab -e
# 添加以下行：
0 3 * * * cp /opt/moleai/backend/data/moleai.db /opt/moleai/backups/moleai_$(date +\%Y\%m\%d).db
```

### 7.4 重置数据库

```bash
# 停止服务
sudo systemctl stop moleai-backend

# 删除数据库文件（所有数据将丢失）
rm backend/data/moleai.db

# 重新启动服务（自动创建新数据库）
sudo systemctl start moleai-backend
```

---

## 八、常见问题排查

### 8.1 后端启动失败

**问题：ModuleNotFoundError**

```bash
# 原因：依赖未安装
# 解决：激活虚拟环境并重新安装
cd /opt/moleai/backend
source .venv/bin/activate
pip install -e . -i https://pypi.tuna.tsinghua.edu.cn/simple
```

**问题：Address already in use（端口被占用）**

```bash
# 查看占用端口的进程
lsof -i :8000
# 或
ss -tlnp | grep 8000

# 终止占用进程
kill -9 <PID>

# 或换一个端口启动
uvicorn app.main:app --port 8001
```

**问题：sqlite3.OperationalError: unable to open database file**

```bash
# 原因：data 目录不存在
mkdir -p backend/data

# 检查权限
ls -la backend/data/
chown moleai:moleai backend/data/
```

### 8.2 前端启动失败

**问题：pnpm install 失败**

```bash
# 清理缓存重试
pnpm store prune
rm -rf node_modules
pnpm install --registry https://registry.npmmirror.com
```

**问题：pnpm build 内存不足**

```bash
# 增加 Node.js 内存限制
export NODE_OPTIONS="--max-old-space-size=4096"
pnpm build
```

### 8.3 前后端无法通信

**问题：API 请求返回 CORS 错误**

```bash
# 检查后端 .env 中的 CORS 配置
cat backend/.env | grep CORS

# 确保包含前端的地址
# CORS_ORIGINS=["http://localhost:3000"]
# 如果使用域名：
# CORS_ORIGINS=["https://your-domain.com"]

# 修改后重启后端
sudo systemctl restart moleai-backend
```

**问题：前端请求超时**

```bash
# 检查后端是否运行
curl http://localhost:8000/api/v1/health

# 检查防火墙
sudo ufw status
# 如果防火墙开启，放行必要端口
sudo ufw allow 8000
sudo ufw allow 3000
sudo ufw allow 80
sudo ufw allow 443
```

### 8.4 NCBI 序列获取失败

```bash
# 检查网络连通性
curl -s https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi

# 如果无法访问，可能需要配置代理
# 在 backend/.env 中添加：
# HTTP_PROXY=http://proxy-server:port
# HTTPS_PROXY=http://proxy-server:port
```

### 8.5 AI 模型调用失败

```bash
# 检查是否已配置模型
# 方法 1：通过 API 检查
curl http://localhost:8000/api/v1/llm/configs

# 方法 2：通过前台「模型配置」页面检查

# 常见原因：
# 1. 未配置任何模型 --> 在前台配置页面添加
# 2. API Key 无效 --> 到供应商平台检查
# 3. 余额不足 --> 到供应商平台充值
# 4. 网络无法访问 API --> 检查服务器网络
```

---

## 九、备份与恢复

### 9.1 完整备份

```bash
#!/bin/bash
# 备份脚本：backup.sh

BACKUP_DIR="/opt/moleai/backups"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="${BACKUP_DIR}/moleai_${DATE}.tar.gz"

# 创建备份目录
mkdir -p ${BACKUP_DIR}

# 停止服务（确保数据一致性）
sudo systemctl stop moleai-backend

# 打包备份
tar -czf ${BACKUP_FILE} \
  -C /opt/moleai \
  backend/data/ \
  backend/.env \
  frontend/.env.local

# 重启服务
sudo systemctl start moleai-backend

echo "备份完成: ${BACKUP_FILE}"

# 清理 30 天前的旧备份
find ${BACKUP_DIR} -name "moleai_*.tar.gz" -mtime +30 -delete
```

```bash
# 给脚本添加执行权限
chmod +x backup.sh

# 手动执行备份
./backup.sh

# 添加定时备份（每天凌晨 3 点）
crontab -e
# 添加以下行：
0 3 * * * /opt/moleai/backup.sh >> /opt/moleai/logs/backup.log 2>&1
```

### 9.2 恢复数据

```bash
# 停止服务
sudo systemctl stop moleai-backend
sudo systemctl stop moleai-frontend

# 解压备份文件
tar -xzf /opt/moleai/backups/moleai_20260226_030000.tar.gz -C /opt/moleai

# 重启服务
sudo systemctl start moleai-backend
sudo systemctl start moleai-frontend
```

---

## 十、更新升级

### 10.1 常规更新流程

```bash
# 1. 备份当前数据
/opt/moleai/backup.sh

# 2. 拉取最新代码
cd /opt/moleai
git pull origin main

# 3. 更新后端依赖
cd backend
source .venv/bin/activate
pip install -e . -i https://pypi.tuna.tsinghua.edu.cn/simple

# 4. 更新前端依赖并重新构建
cd ../frontend
pnpm install --registry https://registry.npmmirror.com
pnpm build

# 5. 重启服务
sudo systemctl restart moleai-backend
sudo systemctl restart moleai-frontend

# 6. 验证更新
curl http://localhost:8000/api/v1/health
```

### 10.2 Docker 更新流程

```bash
# 1. 备份数据
docker compose exec backend cp data/moleai.db data/moleai_backup.db

# 2. 拉取最新代码
git pull origin main

# 3. 重新构建并启动
docker compose up -d --build

# 4. 验证
docker compose ps
curl http://localhost:8000/api/v1/health
```

---

## 十一、系统监控

### 11.1 基础监控命令

```bash
# 检查服务状态
sudo systemctl status moleai-backend
sudo systemctl status moleai-frontend

# 检查端口监听
ss -tlnp | grep -E "(8000|3000)"

# 检查进程资源占用
ps aux | grep -E "(uvicorn|gunicorn|node)" | grep -v grep

# 检查磁盘空间（关注数据库大小）
du -sh /opt/moleai/backend/data/
df -h /opt/moleai/

# 检查内存使用
free -h

# 实时日志监控
sudo journalctl -u moleai-backend -f
```

### 11.2 日志文件位置

| 日志 | 路径 | 说明 |
|------|------|------|
| 后端访问日志 | `/opt/moleai/logs/access.log` | HTTP 请求记录 |
| 后端错误日志 | `/opt/moleai/logs/error.log` | 错误和异常信息 |
| Systemd 日志 | `journalctl -u moleai-backend` | 服务管理日志 |
| Nginx 日志 | `/var/log/nginx/access.log` | 反向代理日志 |

### 11.3 健康检查接口

```bash
# 后端健康检查
curl http://localhost:8000/api/v1/health

# 返回示例：
# {
#   "status": "healthy",
#   "timestamp": "2026-02-26T10:00:00.000000"
# }
```

---

## 附录 A：完整部署检查清单

部署完成后，请逐项检查：

- [ ] Python 3.10+ 已安装
- [ ] Node.js 18+ 已安装
- [ ] pnpm 已安装
- [ ] 后端虚拟环境已创建并安装依赖
- [ ] 后端 `.env` 已配置（NCBI_EMAIL 必填）
- [ ] 后端 `data/` 目录已创建且权限正确
- [ ] 前端依赖已安装
- [ ] 前端 `.env.local` 已配置正确的 API 地址
- [ ] 前端已构建（`pnpm build`，生产环境）
- [ ] 后端服务已启动，健康检查通过
- [ ] 前端服务已启动，页面可访问
- [ ] 前后端通信正常（无 CORS 错误）
- [ ] 在前台「模型配置」页面已添加至少一个 AI 模型
- [ ] AI 模型测试连接成功
- [ ] NCBI 序列获取功能正常
- [ ] 防火墙已放行必要端口
- [ ] 备份策略已配置（可选）
- [ ] HTTPS 已配置（推荐）

---

## 附录 B：端口使用说明

| 端口 | 用途 | 备注 |
|------|------|------|
| 3000 | 前端 Web 服务 | Next.js 默认端口 |
| 8000 | 后端 API 服务 | FastAPI/Uvicorn 默认端口 |
| 80 | HTTP（Nginx） | 反向代理，转发到 3000/8000 |
| 443 | HTTPS（Nginx） | SSL 加密访问 |

---

## 附录 C：技术栈版本参考

| 组件 | 版本 | 说明 |
|------|------|------|
| Python | >= 3.10 | 推荐 3.12 |
| FastAPI | >= 0.115.0 | 后端框架 |
| Uvicorn | >= 0.30.0 | ASGI 服务器 |
| SQLAlchemy | >= 2.0 | ORM |
| BioPython | >= 1.84 | 生物信息学库 |
| ChromaDB | >= 0.5.0 | 向量数据库（知识库） |
| Node.js | >= 18.0 | 推荐 18 LTS |
| Next.js | 16.1.6 | 前端框架 |
| React | 19.2.3 | UI 库 |
| TailwindCSS | v4 | CSS 框架 |
| pnpm | >= 8.0 | 包管理器 |

---

> 如有部署问题，请联系系统管理员或开发团队。
