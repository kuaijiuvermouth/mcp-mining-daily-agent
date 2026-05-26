"""统一配置管理模块。"""

from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class ServerConfig:
    """单个 MCP Server 的配置。"""

    name: str
    url: str
    port: int
    health_check_path: str = "/mcp"


@dataclass(frozen=True)
class Config:
    """全局配置，所有配置必须通过环境变量或默认值注入。"""

    # MCP Servers
    news_server_url: str = field(
        default_factory=lambda: os.environ.get(
            "NEWS_SERVER_URL", "http://localhost:8001/mcp"
        )
    )
    market_server_url: str = field(
        default_factory=lambda: os.environ.get(
            "MARKET_SERVER_URL", "http://localhost:8002/mcp"
        )
    )
    geology_server_url: str = field(
        default_factory=lambda: os.environ.get(
            "GEOLOGY_SERVER_URL", "http://localhost:8003/mcp"
        )
    )

    # Agent
    anthropic_api_key: str = field(
        default_factory=lambda: os.environ.get("ANTHROPIC_API_KEY", "")
    )
    model: str = field(
        default_factory=lambda: os.environ.get(
            "MODEL", "claude-sonnet-4-20250514"
        )
    )
    max_iterations: int = field(
        default_factory=lambda: int(os.environ.get("MAX_ITERATIONS", "10"))
    )
    max_tokens: int = field(
        default_factory=lambda: int(os.environ.get("MAX_TOKENS", "4096"))
    )

    # HTTP Server
    http_host: str = field(
        default_factory=lambda: os.environ.get("HTTP_HOST", "0.0.0.0")
    )
    http_port: int = field(
        default_factory=lambda: int(os.environ.get("HTTP_PORT", "8000"))
    )

    @classmethod
    def from_env(cls) -> Config:
        """从环境变量构建配置。"""
        return cls()

    def get_servers(self) -> dict[str, ServerConfig]:
        """返回所有 MCP Server 配置。"""
        return {
            "news": ServerConfig(
                name="mining-news-server",
                url=self.news_server_url,
                port=8001,
            ),
            "market": ServerConfig(
                name="mining-market-server",
                url=self.market_server_url,
                port=8002,
            ),
            "geology": ServerConfig(
                name="mining-geology-server",
                url=self.geology_server_url,
                port=8003,
            ),
        }
