"""自定义异常。"""

from __future__ import annotations


class MiningAgentError(Exception):
    """所有业务异常的基类。"""

    pass


class ServerConnectionError(MiningAgentError):
    """无法连接到 MCP Server。"""

    def __init__(self, server_name: str, url: str, reason: str = "") -> None:
        self.server_name = server_name
        self.url = url
        self.reason = reason
        msg = f"无法连接到 {server_name} ({url})"
        if reason:
            msg += f": {reason}"
        super().__init__(msg)


class ToolCallError(MiningAgentError):
    """MCP tool 调用失败。"""

    def __init__(self, tool_name: str, server_name: str, reason: str) -> None:
        self.tool_name = tool_name
        self.server_name = server_name
        self.reason = reason
        super().__init__(
            f"调用 {server_name}.{tool_name} 失败: {reason}"
        )


class AgentIterationError(MiningAgentError):
    """Agent 迭代执行异常。"""

    pass


class ConfigError(MiningAgentError):
    """配置错误。"""

    pass


class ValidationError(MiningAgentError):
    """数据验证错误。"""

    pass
