"""
测试: News Server 业务逻辑
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# 将 server 目录加入 path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "servers" / "news-server"))

from server import get_latest_headlines, get_policy_updates, search_news


class TestSearchNews:
    """search_news 函数测试。"""

    def test_search_by_topic_pilbara(self) -> None:
        """搜索 Pilbara 相关新闻应返回结果。"""
        results = search_news(topic="Pilbara", days=30)
        assert len(results) > 0
        for item in results:
            text = f"{item['title']} {item['summary']} {item['region']}".lower()
            assert "pilbara" in text

    def test_search_by_topic_lithium(self) -> None:
        """搜索 lithium 应返回所有锂相关新闻。"""
        results = search_news(topic="lithium", days=30)
        assert len(results) >= 5

    def test_search_with_region_filter(self) -> None:
        """地区过滤应生效。"""
        results = search_news(topic="lithium", region="Pilbara", days=30)
        for item in results:
            assert "Pilbara" in item["region"]

    def test_search_no_results(self) -> None:
        """搜索不存在的主题应返回空列表。"""
        results = search_news(topic="nonexistent_xyz_topic", days=30)
        assert results == []

    def test_search_invalid_days(self) -> None:
        """无效的 days 参数应抛出 ValueError。"""
        with pytest.raises(ValueError, match="days 必须在 1-365 之间"):
            search_news(topic="lithium", days=0)

        with pytest.raises(ValueError, match="days 必须在 1-365 之间"):
            search_news(topic="lithium", days=400)

    def test_search_result_structure(self) -> None:
        """返回结果应包含所有必要字段。"""
        results = search_news(topic="Pilbara", days=30)
        assert len(results) > 0
        required_keys = {"id", "title", "source", "url", "date", "region", "commodity", "summary"}
        for item in results:
            assert required_keys.issubset(item.keys())


class TestGetPolicyUpdates:
    """get_policy_updates 函数测试。"""

    def test_australia_policy(self) -> None:
        """澳洲政策新闻应包含政策关键词。"""
        results = get_policy_updates(region="Australia", days=30)
        assert len(results) > 0
        policy_keywords = ["政策", "政府", "审查", "许可", "国有化", "法规"]
        for item in results:
            text = f"{item['title']} {item['summary']}".lower()
            assert any(kw in text for kw in policy_keywords)

    def test_invalid_days(self) -> None:
        """无效的 days 参数应抛出 ValueError。"""
        with pytest.raises(ValueError):
            get_policy_updates(region="Australia", days=-1)


class TestGetLatestHeadlines:
    """get_latest_headlines 函数测试。"""

    def test_default_count(self) -> None:
        """默认返回 5 条。"""
        results = get_latest_headlines()
        assert len(results) == 5

    def test_custom_count(self) -> None:
        """自定义条数。"""
        results = get_latest_headlines(count=3)
        assert len(results) == 3

    def test_sorted_by_date_desc(self) -> None:
        """结果应按日期倒序排列。"""
        results = get_latest_headlines(count=10)
        dates = [item["date"] for item in results]
        assert dates == sorted(dates, reverse=True)

    def test_invalid_count(self) -> None:
        """无效的 count 应抛出 ValueError。"""
        with pytest.raises(ValueError, match="count 必须在 1-50 之间"):
            get_latest_headlines(count=0)

        with pytest.raises(ValueError, match="count 必须在 1-50 之间"):
            get_latest_headlines(count=100)
