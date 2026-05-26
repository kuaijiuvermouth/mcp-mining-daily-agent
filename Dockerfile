# 基础镜像：所有 MCP Server 共用
FROM python:3.11-slim AS base

WORKDIR /app

# 安装公共依赖
RUN pip install --no-cache-dir "mcp[cli]>=1.8.0"

# ─── News Server ─────────────────────────────────────────────
FROM base AS news-server
COPY servers/news-server/server.py .
ENV MCP_PORT=8001
EXPOSE 8001
CMD ["python", "-u", "server.py", "--http"]

# ─── Market Server ───────────────────────────────────────────
FROM base AS market-server
COPY servers/market-server/server.py .
ENV MCP_PORT=8002
EXPOSE 8002
CMD ["python", "-u", "server.py", "--http"]

# ─── Geology Server ─────────────────────────────────────────
FROM base AS geology-server
COPY servers/geology-server/server.py .
ENV MCP_PORT=8003
EXPOSE 8003
CMD ["python", "-u", "server.py", "--http"]

# ─── Agent ───────────────────────────────────────────────────
FROM base AS agent
RUN pip install --no-cache-dir \
    "anthropic>=0.40.0" \
    "httpx>=0.27.0" \
    "fastapi>=0.115.0" \
    "uvicorn>=0.32.0" \
    "pydantic>=2.0.0" \
    "pydantic-settings>=2.0.0"

COPY config.py .
COPY exceptions.py .
COPY agent/main.py .

ENV HTTP_PORT=8000
EXPOSE 8000
CMD ["python", "-u", "main.py", "--serve"]
