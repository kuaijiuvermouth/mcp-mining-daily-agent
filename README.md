# 矿权日报 Agent

基于 MCP (Model Context Protocol) 协议的多源矿业信息聚合与日报生成系统。通过 3 个独立 MCP Server 提供数据能力，1 个 Agent Client 以 ReAct 模式编排调用，自动生成结构化矿权日报。

## 系统架构

```
┌──────────────────────────────────────────────────────────────┐
│                        用户输入                                │
│   "给我生成一份关于 Pilbara 锂矿的今日简报"                     │
└──────────────────────────┬───────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────┐
│                    Agent Client (ReAct)                        │
│                                                              │
│  ┌─────────┐    ┌──────────────┐    ┌─────────────────┐     │
│  │ Claude  │───▶│ 工具发现/调用 │───▶│ 整合生成 Markdown│     │
│  │ 决策引擎 │◀───│  (MCP Client) │◀───│     日报        │     │
│  └─────────┘    └──────────────┘    └─────────────────┘     │
│                                                              │
│  HTTP: POST /generate    CLI: python main.py "..."           │
└────────┬──────────────────────┬──────────────────┬───────────┘
         │                      │                  │
    MCP Protocol           MCP Protocol       MCP Protocol
   (Streamable HTTP)      (Streamable HTTP)  (Streamable HTTP)
         │                      │                  │
┌────────▼────────┐  ┌─────────▼─────────┐  ┌────▼───────────┐
│  News Server    │  │  Market Server    │  │ Geology Server │
│  :8001/mcp      │  │  :8002/mcp        │  │ :8003/mcp      │
│                 │  │                   │  │                │
│ ● search_news   │  │ ● get_price       │  │ ● get_project  │
│ ● policy_updates│  │ ● supply_demand   │  │ ● search_proj  │
│ ● headlines     │  │ ● price_summary   │  │ ● region_sum   │
└─────────────────┘  └───────────────────┘  └────────────────┘
```

## 工作流程

### 1. 启动阶段

```
docker-compose up --build
```

启动顺序由 `depends_on` + `healthcheck` 保证：

1. 三个 MCP Server 各自启动，监听 HTTP 端口
2. 健康检查通过后（`/mcp` 端点可达），Agent 容器启动
3. Agent 以 FastAPI 模式监听 `0.0.0.0:8000`

### 2. 请求处理流程

```
POST /generate {"query": "给我生成一份关于 Pilbara 锂矿的今日简报"}
```

Agent 收到请求后执行以下 ReAct 循环：

```
┌─────────────────────────────────────────────────────┐
│ Step 1: 连接 MCP Servers                             │
│   ├── 并行建立 3 个 Streamable HTTP 连接              │
│   └── 调用 list_tools() 发现 9 个可用工具             │
├─────────────────────────────────────────────────────┤
│ Step 2: ReAct 循环 (最多 10 轮)                      │
│                                                     │
│   Iteration 1:                                      │
│   ├── Claude 分析请求 → 决定调用 news__search_news   │
│   ├── 执行工具 → 返回 Pilbara 相关新闻               │
│   └── 结果追加到对话上下文                            │
│                                                     │
│   Iteration 2:                                      │
│   ├── Claude 决定调用 market__get_price              │
│   ├── 执行工具 → 返回锂辉石价格走势                   │
│   └── 结果追加到对话上下文                            │
│                                                     │
│   Iteration 3:                                      │
│   ├── Claude 决定调用 geology__search_projects       │
│   ├── 执行工具 → 返回 Pilbara 项目储量数据            │
│   └── 结果追加到对话上下文                            │
│                                                     │
│   Iteration 4:                                      │
│   ├── Claude 判断数据充足 → 不再调用工具              │
│   └── 输出最终 Markdown 日报                         │
├─────────────────────────────────────────────────────┤
│ Step 3: 返回结果                                     │
│   └── {"report": "# Pilbara 锂矿日报...", ...}      │
└─────────────────────────────────────────────────────┘
```

### 3. 输出示例

```markdown
# Pilbara 锂矿日报 — 2026-05-26

## 新闻摘要
1. **Pilbara Minerals 锂矿扩产计划获批** — 年产能将从 68 万吨提升至 100 万吨
   [来源: Mining Weekly](https://www.miningweekly.com/...)
2. **Pilbara 地区发现新锂矿化带** — 42m @ 1.4% Li2O 高品位矿化
   [来源: Australian Mining](https://www.australianmining.com.au/...)
...

## 储量数据
| 项目 | 总资源量 | 平均品位 | 年产能 |
|------|---------|---------|--------|
| Pilgangoora | 212.5 Mt | 1.19% Li2O | 680 kt |
| Wodgina | 229.0 Mt | 1.30% Li2O | 450 kt |

## 价格走势
- 锂辉石精矿: 1,280 USD/t (周涨 4.5%)
- 碳酸锂(中国): 102,500 CNY/t (周涨 5.2%)

## 风险提示
- 澳洲政府拟对关键矿产出口实施新审查机制
- 西澳矿业用水许可政策收紧，审批周期延长至 18 个月

## 引用源
[完整 URL 列表]
```

## 项目结构

```
mining-daily-agent/
├── pyproject.toml            # 项目元数据、依赖、工具链配置
├── Dockerfile                # 多阶段构建 (base → 4 targets)
├── docker-compose.yml        # 服务编排
├── mcp-config.json           # Claude Desktop / Cursor 接入配置
├── .env.example              # 环境变量模板
├── .gitignore
├── config.py                 # 统一配置管理
├── exceptions.py             # 自定义异常层级
├── agent/
│   └── main.py               # Agent 编排 + FastAPI HTTP 入口
├── servers/
│   ├── news-server/
│   │   └── server.py         # MCP Server: 矿业新闻
│   ├── market-server/
│   │   └── server.py         # MCP Server: 价格行情
│   └── geology-server/
│       └── server.py         # MCP Server: 储量地质
└── tests/
    ├── test_config.py
    ├── test_exceptions.py
    ├── test_news_server.py
    ├── test_market_server.py
    └── test_geology_server.py
```

## 快速启动

### 前置条件

- Docker & Docker Compose v2.20+
- Anthropic API Key

### 一键启动

```bash
# 1. 配置环境变量
cp .env.example .env
# 编辑 .env，填入 ANTHROPIC_API_KEY

# 2. 启动全部服务
docker-compose up --build

# 3. 调用 Agent 生成日报
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{"query": "给我生成一份关于 Pilbara 锂矿的今日简报"}'
```

### 本地开发

```bash
# 安装依赖
pip install -e ".[dev]"

# 启动 MCP Servers
python servers/news-server/server.py --http &
python servers/market-server/server.py --http &
python servers/geology-server/server.py --http &

# CLI 模式运行 Agent
export ANTHROPIC_API_KEY=your-key
python agent/main.py "给我生成一份关于 Pilbara 锂矿的今日简报"
```

### 接入 Claude Desktop / Cursor

将 `mcp-config.json` 内容复制到对应配置文件：

- Windows: `%APPDATA%\Claude\claude_desktop_config.json`
- macOS: `~/.config/claude/claude_desktop_config.json`

## 工程规范

### 代码质量

| 维度 | 工具 | 配置 |
|------|------|------|
| Lint | ruff | 启用 E/W/F/I/N/UP/B/A/S/T20/LOG/RET/SIM/TCH/ARG/PTH 规则集 |
| 类型检查 | mypy | strict 模式，disallow_untyped_defs |
| 测试 | pytest | asyncio_mode=auto，coverage 报告 |
| 格式化 | ruff format | line-length=100，target Python 3.11 |

### 运行检查

```bash
# Lint
ruff check .

# 格式化
ruff format .

# 类型检查
mypy .

# 测试
pytest
```

### 异常处理

自定义异常层级，区分不同故障场景：

```
MiningAgentError (基类)
├── ServerConnectionError    # MCP Server 连接失败
├── ToolCallError            # 工具调用失败
├── AgentIterationError      # Agent 迭代超限
├── ConfigError              # 配置缺失或无效
└── ValidationError          # 数据验证失败
```

### 日志

所有模块使用 `logging` 标准库，统一格式：

```
2026-05-26 10:30:15 | mining-agent            | INFO     | 连接 MCP Server: news (http://news-server:8001/mcp)
2026-05-26 10:30:15 | mining-agent            | INFO     | 调用工具: news.search_news({"topic": "Pilbara"})
2026-05-26 10:30:16 | mining-agent            | INFO     | 工具 news.search_news 返回 1024 字符
```

### 配置管理

所有配置通过环境变量注入，`Config` dataclass 提供类型安全的访问：

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `ANTHROPIC_API_KEY` | (必填) | Claude API 密钥 |
| `MODEL` | `claude-sonnet-4-20250514` | 使用的模型 |
| `NEWS_SERVER_URL` | `http://localhost:8001/mcp` | 新闻服务地址 |
| `MARKET_SERVER_URL` | `http://localhost:8002/mcp` | 行情服务地址 |
| `GEOLOGY_SERVER_URL` | `http://localhost:8003/mcp` | 地质服务地址 |
| `MAX_ITERATIONS` | `10` | Agent 最大迭代轮数 |
| `MAX_TOKENS` | `4096` | 单次 Claude 响应最大 token |
| `HTTP_HOST` | `0.0.0.0` | Agent HTTP 监听地址 |
| `HTTP_PORT` | `8000` | Agent HTTP 监听端口 |

### Docker 构建

采用多阶段构建，共享 `base` 镜像层减少重复：

```dockerfile
base (python:3.11-slim + mcp)
├── news-server
├── market-server
├── geology-server
└── agent (+ anthropic, fastapi, uvicorn)
```

### MCP 协议实现

每个 Server 使用 `FastMCP` 框架，支持双模式传输：

- **stdio**: 本地开发、Claude Desktop 直连
- **streamable-http**: Docker 容器间通信、生产部署

工具通过 `@mcp.tool()` 装饰器注册，自动生成 JSON Schema 供 Claude 调用。

## 扩展指南

### 接入真实数据源

当前使用模拟数据。替换为真实 API 只需修改各 Server 的数据获取逻辑：

| Server | 可接入数据源 |
|--------|-------------|
| news-server | NewsAPI, Google News RSS, Mining Weekly RSS |
| market-server | Fastmarkets API, SMM API, LME |
| geology-server | S&P Global Market Intelligence, 公司公告 PDF |

Server 的 MCP 工具接口保持不变，Agent 编排层无需修改。

### 新增 MCP Server

1. 在 `servers/` 下创建新目录和 `server.py`
2. 在 `Dockerfile` 中添加新的构建 target
3. 在 `docker-compose.yml` 中添加服务定义
4. 在 `config.py` 中添加对应 URL 配置
5. 更新 `mcp-config.json`

### 切换 Agent 编排方案

当前使用自写 ReAct 循环。可替换为：

- **LangGraph**: 更复杂的状态机编排
- **CrewAI**: 多 Agent 协作
- **AutoGen**: 对话式 Agent 框架

只需替换 `agent/main.py` 中的 `run_agent()` 函数实现。
