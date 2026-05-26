"""
测试: Config 配置管理
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import Config, ServerConfig


class TestConfig:
    """Config 类测试。"""

    def test_default_values(self) -> None:
        """默认值应正确。"""
        with patch.dict(os.environ, {}, clear=True):
            config = Config.from_env()
            assert config.news_server_url == "http://localhost:8001/mcp"
            assert config.market_server_url == "http://localhost:8002/mcp"
            assert config.geology_server_url == "http://localhost:8003/mcp"
            assert config.model == "claude-sonnet-4-20250514"
            assert config.max_iterations == 10
            assert config.max_tokens == 4096
            assert config.http_host == "0.0.0.0"
            assert config.http_port == 8000

    def test_env_override(self) -> None:
        """环境变量应覆盖默认值。"""
        env = {
            "NEWS_SERVER_URL": "http://custom:9001/mcp",
            "MODEL": "claude-opus-4-20250514",
            "MAX_ITERATIONS": "5",
            "HTTP_PORT": "9000",
        }
        with patch.dict(os.environ, env, clear=True):
            config = Config.from_env()
            assert config.news_server_url == "http://custom:9001/mcp"
            assert config.model == "claude-opus-4-20250514"
            assert config.max_iterations == 5
            assert config.http_port == 9000

    def test_get_servers(self) -> None:
        """get_servers 应返回 3 个 ServerConfig。"""
        with patch.dict(os.environ, {}, clear=True):
            config = Config.from_env()
            servers = config.get_servers()
            assert len(servers) == 3
            assert "news" in servers
            assert "market" in servers
            assert "geology" in servers

    def test_server_config_structure(self) -> None:
        """ServerConfig 应包含正确字段。"""
        with patch.dict(os.environ, {}, clear=True):
            config = Config.from_env()
            servers = config.get_servers()
            news = servers["news"]
            assert isinstance(news, ServerConfig)
            assert news.name == "mining-news-server"
            assert news.port == 8001
            assert news.health_check_path == "/mcp"

    def test_frozen_config(self) -> None:
        """Config 应为不可变。"""
        from dataclasses import FrozenInstanceError

        with patch.dict(os.environ, {}, clear=True):
            config = Config.from_env()
            with pytest.raises(FrozenInstanceError):
                config.model = "other-model"  # type: ignore[misc]
