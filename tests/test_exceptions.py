"""
测试: 自定义异常
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from exceptions import (
    AgentIterationError,
    ConfigError,
    MiningAgentError,
    ServerConnectionError,
    ToolCallError,
    ValidationError,
)


class TestExceptionHierarchy:
    """异常继承关系测试。"""

    def test_base_exception(self) -> None:
        """所有自定义异常应继承 MiningAgentError。"""
        assert issubclass(ServerConnectionError, MiningAgentError)
        assert issubclass(ToolCallError, MiningAgentError)
        assert issubclass(AgentIterationError, MiningAgentError)
        assert issubclass(ConfigError, MiningAgentError)
        assert issubclass(ValidationError, MiningAgentError)

    def test_mining_agent_error_is_exception(self) -> None:
        """MiningAgentError 应继承 Exception。"""
        assert issubclass(MiningAgentError, Exception)


class TestServerConnectionError:
    """ServerConnectionError 测试。"""

    def test_message_without_reason(self) -> None:
        """无 reason 时的错误消息。"""
        err = ServerConnectionError("news-server", "http://localhost:8001/mcp")
        assert "news-server" in str(err)
        assert "http://localhost:8001/mcp" in str(err)

    def test_message_with_reason(self) -> None:
        """有 reason 时的错误消息。"""
        err = ServerConnectionError(
            "news-server", "http://localhost:8001/mcp", "Connection refused",
        )
        assert "Connection refused" in str(err)

    def test_attributes(self) -> None:
        """属性应正确设置。"""
        err = ServerConnectionError("news-server", "http://localhost:8001/mcp", "timeout")
        assert err.server_name == "news-server"
        assert err.url == "http://localhost:8001/mcp"
        assert err.reason == "timeout"


class TestToolCallError:
    """ToolCallError 测试。"""

    def test_message(self) -> None:
        """错误消息应包含工具名和服务名。"""
        err = ToolCallError("search_news", "news-server", "invalid argument")
        assert "search_news" in str(err)
        assert "news-server" in str(err)
        assert "invalid argument" in str(err)

    def test_attributes(self) -> None:
        """属性应正确设置。"""
        err = ToolCallError("get_price", "market-server", "timeout")
        assert err.tool_name == "get_price"
        assert err.server_name == "market-server"
        assert err.reason == "timeout"
