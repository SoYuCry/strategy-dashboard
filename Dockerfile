# 使用官方 Python 镜像
FROM python:3.11-slim-bookworm

# 安装 uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONUNBUFFERED=1 \
    TZ=Asia/Shanghai \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    UV_LINK_MODE=copy \
    # 显式指定 Playwright 浏览器下载路径，防止路径偏移
    PLAYWRIGHT_BROWSERS_PATH=/app/pw-browsers

# --- 1. 更换 Debian 国内源 (解决网络超时) ---
RUN sed -i 's/deb.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list.d/debian.sources || \
    sed -i 's/deb.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list

# --- 2. 安装 Playwright 所需的系统依赖库 ---
RUN apt-get update && apt-get install -y --no-install-recommends \
    libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 \
    libxkbcommon0 libxcomposite1 libxdamage1 libxrandr2 \
    libgbm1 libasound2 libpango-1.0-0 xvfb && \
    rm -rf /var/lib/apt/lists/*

# 复制依赖配置文件
COPY pyproject.toml uv.lock* README.md* ./

# 保底创建 README
RUN touch README.md

# --- 3. 安装 Python 依赖 ---
RUN uv sync --frozen --no-cache --no-install-project

# --- 4. 强制安装浏览器到指定目录 ---
RUN uv run playwright install chromium

# 复制项目源代码
COPY . .

# 再次同步项目
RUN uv sync --frozen

EXPOSE 8085

# 启动运行
CMD ["uv", "run", "python", "-m", "strategy_dashboard.main"]