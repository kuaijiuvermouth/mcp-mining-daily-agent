# 矿权日报 Agent — 快速启动指南

## 前置条件

- Docker & Docker Compose (v2.20+)
- Anthropic API Key (用于 Agent 调用 Claude)

## 5 分钟启动

```bash
# 1. 克隆项目
git clone <repo-url> && cd mining-daily-agent

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env，填入你的 ANTHROPIC_API_KEY

# 3. 一键启动所有服务
docker-compose up --build

# 4. 等待所有服务 healthy (约 30 秒)
# 看到 "agent-1 | [Agent] 收到请求:" 即表示运行成功

# 5. 或者通过 HTTP 调用 Agent
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{"query": "给我生成一份关于 Pilbara 锂矿的今日简报"}'
```

## 项目结构

```
mining-daily-agent/
├── docker-compose.yml          # 一键编排
├── mcp-config.json             # Claude Desktop / Cursor 配置
├── .env.example                # 环境变量模板
├── servers/
│   ├── news-server/            # MCP Server 1: 矿业新闻
│   │   ├── server.py
│   │   ├── requirements.txt
│   │   └── Dockerfile
│   ├── market-server/          # MCP Server 2: 价格行情
│   │   ├── server.py
│   │   ├── requirements.txt
│   │   └── Dockerfile
│   └── geology-server/         # MCP Server 3: 储量地质
│       ├── server.py
│       ├── requirements.txt
│       └── Dockerfile
└── agent/
    ├── main.py                 # Agent 编排 (ReAct 模式)
    ├── requirements.txt
    └── Dockerfile
```

## 架构说明

```
┌─────────────────────────────────────────────────────┐
│                   Agent Client                       │
│         (ReAct Loop + Claude API)                    │
│                                                     │
│  用户输入 → Claude 决策 → 调用工具 → 整合生成日报    │
└────────┬──────────────┬──────────────┬──────────────┘
         │              │              │
    MCP Protocol   MCP Protocol   MCP Protocol
    (Streamable HTTP)
         │              │              │
┌────────▼───┐  ┌───────▼────┐  ┌─────▼──────────┐
│ News Server │  │Market Server│  │Geology Server  │
│  :8001/mcp  │  │  :8002/mcp  │  │  :8003/mcp     │
│             │  │             │  │                │
│ - 新闻搜索  │  │ - 价格查询  │  │ - 储量查询     │
│ - 政策动态  │  │ - 供需数据  │  │ - 项目信息     │
│ - 头条获取  │  │ - 价格摘要  │  │ - 地区概况     │
└─────────────┘  └─────────────┘  └────────────────┘
```

## 接入 Claude Desktop / Cursor

将 `mcp-config.json` 的内容复制到:
- **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`
- **macOS**: `~/.config/claude/claude_desktop_config.json`

或在 Cursor 设置中添加 MCP Server 配置。

## 本地开发 (不用 Docker)

```bash
# 安装依赖 (需要 Python 3.11+)
pip install "mcp[cli]" anthropic httpx

# 分别启动 3 个 server
python servers/news-server/server.py --http &
python servers/market-server/server.py --http &
python servers/geology-server/server.py --http &

# 运行 Agent
export ANTHROPIC_API_KEY=your-key-here
python agent/main.py "给我生成一份关于 Pilbara 锂矿的今日简报"
```

## 自定义查询示例

```bash
# 锂矿日报
python agent/main.py "给我生成一份关于 Pilbara 锂矿的今日简报"

# 特定主题
python agent/main.py "最近一周澳洲锂矿政策有什么变化？"

# 价格分析
python agent/main.py "帮我分析近期碳酸锂价格走势和供需情况"
```
