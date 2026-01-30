# 使用官方 Python 镜像
FROM python:3.11-slim-bookworm

# 安装 uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONUNBUFFERED=1
ENV TZ=Asia/Shanghai
# 告诉 uv 这是一个独立应用
ENV UV_PROJECT_ENVIRONMENT=/app/.venv

# 复制依赖配置文件
COPY pyproject.toml uv.lock* README.md* ./

# 安装 Python 依赖
RUN uv sync --frozen --no-cache --no-install-project

# 安装 Playwright 浏览器内核及系统依赖
# 使用 uvx 直接运行 playwright，跳过本地项目的安装逻辑
RUN uvx playwright install chromium --with-deps

# 复制项目所有源代码
COPY . .

# 暴露端口
EXPOSE 8085

# 启动运行
CMD ["uv", "run", "python", "-m", "strategy_dashboard.main"]