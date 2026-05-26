"""
矿权日报 Agent — 客户端编排层
使用 ReAct 模式调用 3 个 MCP Server，生成矿权日报 Markdown。
"""

from __future__ import annotations

import asyncio
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from anthropic import AsyncAnthropic
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

# 项目内部模块
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import Config
from exceptions import (
    AgentIterationError,
    ConfigError,
    ServerConnectionError,
    ToolCallError,
)

# ─── 日志配置 ────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)-25s | %(levelname)-8s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    stream=sys.stdout,
)
logger = logging.getLogger("mining-agent")


# ─── 系统提示词 ──────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """你是一个矿权日报生成 Agent。你的任务是根据用户的请求，
调用可用工具收集信息，然后生成一份结构化的 Markdown 日报。

日报格式要求:
1. 标题 + 日期
2. 新闻摘要 (3-5 条关键新闻，每条标注来源和链接)
3. 储量数据 (相关项目的资源量概况)
4. 价格走势 (相关商品近期价格变化，含涨跌幅)
5. 风险提示 (政策风险、供应风险等)
6. 引用源链接 (所有引用的 URL 汇总)

请先调用工具收集数据，然后整合生成日报。每条信息都要标注来源。"""


# ─── MCP 连接管理 ────────────────────────────────────────────────────────────

class MCPConnection:
    """管理单个 MCP Server 连接的生命周期。"""

    def __init__(self, name: str, url: str) -> None:
        self.name = name
        self.url = url
        self.session: ClientSession | None = None
        self._client_ctx: Any = None

    async def connect(self) -> ClientSession:
        """建立连接。"""
        logger.info("连接 MCP Server: %s (%s)", self.name, self.url)
        try:
            self._client_ctx = streamablehttp_client(self.url)
            read, write, _ = await self._client_ctx.__aenter__()
            self.session = ClientSession(read, write)
            await self.session.__aenter__()
            await self.session.initialize()
            logger.info("已连接: %s", self.name)
            return self.session
        except Exception as e:
            raise ServerConnectionError(self.name, self.url, str(e)) from e

    async def disconnect(self) -> None:
        """断开连接。"""
        if self.session is not None:
            try:
                await self.session.__aexit__(None, None, None)
            except Exception:
                logger.debug("断开 session 时出错: %s", self.name)
        if self._client_ctx is not None:
            try:
                await self._client_ctx.__aexit__(None, None, None)
            except Exception:
                logger.debug("断开 client_ctx 时出错: %s", self.name)
        logger.info("已断开: %s", self.name)


# ─── 工具发现与调用 ──────────────────────────────────────────────────────────

ToolMap = dict[
    str, tuple[ClientSession, str, str]
]  # tool_name -> (session, real_name, server_name)


async def discover_tools(
    connections: dict[str, MCPConnection],
) -> tuple[list[dict[str, Any]], ToolMap]:
    """从所有 MCP Server 发现可用工具，转换为 Claude tool 格式。"""
    all_tools: list[dict[str, Any]] = []
    tool_map: ToolMap = {}

    for server_name, conn in connections.items():
        if conn.session is None:
            continue
        result = await conn.session.list_tools()
        for tool in result.tools:
            qualified_name = f"{server_name}__{tool.name}"
            tool_def = {
                "name": qualified_name,
                "description": tool.description or "",
                "input_schema": tool.inputSchema,
            }
            all_tools.append(tool_def)
            tool_map[qualified_name] = (conn.session, tool.name, server_name)

    logger.info("发现 %d 个工具: %s", len(all_tools), [t["name"] for t in all_tools])
    return all_tools, tool_map


async def call_tool(tool_map: ToolMap, tool_name: str, arguments: dict[str, Any]) -> str:
    """调用 MCP tool 并返回结果。"""
    if tool_name not in tool_map:
        raise ToolCallError(tool_name, "unknown", f"工具 {tool_name} 不存在")

    session, real_name, server_name = tool_map[tool_name]
    args_str = json.dumps(arguments, ensure_ascii=False)
    logger.info("调用工具: %s.%s(%s)", server_name, real_name, args_str)

    try:
        result = await session.call_tool(real_name, arguments=arguments)
    except Exception as e:
        raise ToolCallError(real_name, server_name, str(e)) from e

    texts: list[str] = []
    for content in result.content:
        if hasattr(content, "text"):
            texts.append(content.text)

    response_text = "\n".join(texts)
    logger.info("工具 %s.%s 返回 %d 字符", server_name, real_name, len(response_text))
    return response_text


# ─── Agent 主循环 ────────────────────────────────────────────────────────────

async def run_agent(user_input: str, config: Config) -> str:
    """
    ReAct Agent 主循环:
    1. 连接所有 MCP Server
    2. 发现可用工具
    3. Claude 决策 → 调用工具 → 循环直到生成最终报告
    """
    if not config.anthropic_api_key:
        raise ConfigError("ANTHROPIC_API_KEY 未设置")

    # 建立连接
    connections: dict[str, MCPConnection] = {}
    server_configs = config.get_servers()

    for name, srv_cfg in server_configs.items():
        connections[name] = MCPConnection(name=name, url=srv_cfg.url)

    try:
        # 并行连接所有 Server
        connect_tasks = [conn.connect() for conn in connections.values()]
        await asyncio.gather(*connect_tasks)

        # 发现工具
        tools, tool_map = await discover_tools(connections)

        if not tools:
            raise AgentIterationError("未发现任何可用工具")

        # 初始化 Claude 对话
        client = AsyncAnthropic(api_key=config.anthropic_api_key)
        messages: list[dict[str, Any]] = [{"role": "user", "content": user_input}]

        # ReAct 循环
        for iteration in range(config.max_iterations):
            logger.info("Agent 迭代 %d/%d", iteration + 1, config.max_iterations)

            response = await client.messages.create(
                model=config.model,
                max_tokens=config.max_tokens,
                system=SYSTEM_PROMPT,
                tools=tools,
                messages=messages,
            )

            # 检查是否有 tool_use
            tool_uses = [b for b in response.content if b.type == "tool_use"]

            if not tool_uses:
                # 没有工具调用，提取最终文本
                final_text = ""
                for block in response.content:
                    if hasattr(block, "text"):
                        final_text += block.text
                logger.info("Agent 完成，共 %d 轮迭代", iteration + 1)
                return final_text

            # 执行工具调用
            assistant_msg: dict[str, Any] = {"role": "assistant", "content": response.content}
            messages.append(assistant_msg)

            tool_results: list[dict[str, Any]] = []
            for tool_use in tool_uses:
                try:
                    result = await call_tool(tool_map, tool_use.name, tool_use.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": tool_use.id,
                        "content": result,
                    })
                except ToolCallError as e:
                    logger.warning("工具调用失败: %s", e)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": tool_use.id,
                        "content": f"Error: {e}",
                        "is_error": True,
                    })

            messages.append({"role": "user", "content": tool_results})

        raise AgentIterationError(
            f"Agent 达到最大迭代次数 ({config.max_iterations})，未能生成完整报告"
        )

    finally:
        # 并行断开所有连接
        disconnect_tasks = [conn.disconnect() for conn in connections.values()]
        await asyncio.gather(*disconnect_tasks, return_exceptions=True)


# ─── FastAPI HTTP 入口 ───────────────────────────────────────────────────────

import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="矿权日报 Agent", version="1.0.0")


class QueryRequest(BaseModel):
    """日报生成请求。"""

    query: str = "给我生成一份关于 Pilbara 锂矿的今日简报"


class QueryResponse(BaseModel):
    """日报生成响应。"""

    report: str
    generated_at: str
    iterations: int = 0


@app.post("/generate", response_model=QueryResponse)
async def generate_report(req: QueryRequest) -> QueryResponse:
    """生成矿权日报。"""
    config = Config.from_env()
    try:
        report = await run_agent(req.query, config)
        return QueryResponse(
            report=report,
            generated_at=datetime.now().isoformat(),
        )
    except ConfigError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    except ServerConnectionError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except AgentIterationError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.get("/health")
async def health() -> dict[str, Any]:
    """健康检查。"""
    config = Config.from_env()
    return {
        "status": "ok",
        "model": config.model,
        "servers": {name: srv.url for name, srv in config.get_servers().items()},
    }


# ─── CLI 入口 ────────────────────────────────────────────────────────────────

async def main() -> None:
    """入口：支持 CLI 和 HTTP 服务两种模式。"""
    config = Config.from_env()

    if "--serve" in sys.argv:
        # HTTP 服务模式
        logger.info("启动 Agent HTTP 服务: %s:%d", config.http_host, config.http_port)
        uv_config = uvicorn.Config(
            app,
            host=config.http_host,
            port=config.http_port,
            log_level="info",
        )
        server = uvicorn.Server(uv_config)
        await server.serve()
        return

    # CLI 模式
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    user_input = " ".join(args) if args else "给我生成一份关于 Pilbara 锂矿的今日简报"

    logger.info("收到请求: %s", user_input)

    try:
        report = await run_agent(user_input, config)
    except (ConfigError, ServerConnectionError, AgentIterationError) as e:
        logger.error("Agent 执行失败: %s", e)
        sys.exit(1)

    print("\n" + "=" * 60)
    print(report)
    print("=" * 60)

    # 保存到文件
    output_file = Path(f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md")
    output_file.write_text(report, encoding="utf-8")
    logger.info("日报已保存至: %s", output_file)


if __name__ == "__main__":
    asyncio.run(main())
