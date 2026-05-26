"""
MCP Server: Mining News Service
提供矿业新闻采集能力，支持按主题、地区、时间范围查询。
"""

from __future__ import annotations

import json
import logging
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from mcp.server.fastmcp import FastMCP

# ─── 日志配置 ────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)-25s | %(levelname)-8s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    stream=sys.stdout,
)
logger = logging.getLogger("mining-news-server")


# ─── 数据模型 ────────────────────────────────────────────────────────────────

@dataclass
class NewsItem:
    """单条新闻。"""

    id: str
    title: str
    source: str
    url: str
    date: str
    region: str
    commodity: str
    summary: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "source": self.source,
            "url": self.url,
            "date": self.date,
            "region": self.region,
            "commodity": self.commodity,
            "summary": self.summary,
        }


# ─── 数据层 ─────────────────────────────────────────────────────────────────

NEWS_DB: list[NewsItem] = [
    NewsItem(
        id="news-001",
        title="Pilbara Minerals 锂矿扩产计划获批",
        source="Mining Weekly",
        url="https://www.miningweekly.com/article/pilbara-expansion-2026",
        date="2026-05-25",
        region="Pilbara",
        commodity="lithium",
        summary="Pilbara Minerals 宣布其 Pilgangoora 锂矿扩产项目获得西澳政府环境审批，预计年产能将从 68 万吨提升至 100 万吨锂辉石精矿。",
    ),
    NewsItem(
        id="news-002",
        title="澳洲政府拟对关键矿产出口实施新审查机制",
        source="Reuters",
        url="https://www.reuters.com/business/australia-critical-minerals-export-review-2026",
        date="2026-05-24",
        region="Australia",
        commodity="lithium",
        summary="澳大利亚联邦政府正在考虑对锂、稀土等关键矿产出口实施国家安全审查，可能影响对华出口。",
    ),
    NewsItem(
        id="news-003",
        title="锂辉石现货价格连续第三周上涨",
        source="Fastmarkets",
        url="https://www.fastmarkets.com/lithium-spodumene-price-update",
        date="2026-05-23",
        region="Global",
        commodity="lithium",
        summary="6% Li2O 锂辉石 CIF 中国报价升至 1280 美元/吨，较上周上涨 3.2%，受下游正极材料补库需求驱动。",
    ),
    NewsItem(
        id="news-004",
        title="Pilbara 地区发现新锂矿化带",
        source="Australian Mining",
        url="https://www.australianmining.com.au/pilbara-new-lithium-zone",
        date="2026-05-22",
        region="Pilbara",
        commodity="lithium",
        summary="勘探公司 Global Lithium Resources 在 Pilbara 东部 Archer 项目钻探发现 42m @ 1.4% Li2O 的高品位锂矿化带。",
    ),
    NewsItem(
        id="news-005",
        title="中国碳酸锂期货主力合约突破 10 万元/吨",
        source="上海有色网",
        url="https://www.smm.cn/lithium-carbonate-futures",
        date="2026-05-21",
        region="China",
        commodity="lithium",
        summary="广期所碳酸锂主力合约 LC2507 盘中突破 10 万元/吨关口，创近 3 个月新高，市场看多情绪升温。",
    ),
    NewsItem(
        id="news-006",
        title="Pilbara Minerals Q3 产量超预期",
        source="AFR",
        url="https://www.afr.com/companies/mining/pilbara-minerals-q3-production",
        date="2026-05-20",
        region="Pilbara",
        commodity="lithium",
        summary="Pilbara Minerals 公布 2026 财年 Q3 运营报告，锂辉石精矿产量达 17.8 万吨，同比增长 22%，超出市场预期。",
    ),
    NewsItem(
        id="news-007",
        title="西澳矿业用水许可政策收紧",
        source="WA Government Gazette",
        url="https://www.wa.gov.au/mining-water-licence-update",
        date="2026-05-19",
        region="Pilbara",
        commodity="lithium",
        summary="西澳水资源管理局发布新规，Pilbara 地区新矿项目用水许可审批周期延长至 18 个月，可能影响在建项目进度。",
    ),
    NewsItem(
        id="news-008",
        title="智利锂矿国有化进程加速，全球供应格局生变",
        source="Bloomberg",
        url="https://www.bloomberg.com/news/chile-lithium-nationalization",
        date="2026-05-18",
        region="Chile",
        commodity="lithium",
        summary="智利政府与 SQM 达成国有化过渡协议，2027 年起国家锂业公司将持有 Atacama 盐湖 51% 权益，市场担忧供应收缩。",
    ),
    NewsItem(
        id="news-009",
        title="电池级氢氧化锂需求预测上调",
        source="Wood Mackenzie",
        url="https://www.woodmac.com/lithium-hydroxide-demand-forecast",
        date="2026-05-17",
        region="Global",
        commodity="lithium",
        summary="Wood Mackenzie 将 2026 年全球电池级氢氧化锂需求预测上调 8% 至 62 万吨 LCE，主要受欧洲 EV 渗透率超预期驱动。",
    ),
    NewsItem(
        id="news-010",
        title="Pilbara 港口基础设施升级招标启动",
        source="Infrastructure Magazine",
        url="https://www.infrastructuremagazine.com.au/pilbara-port-upgrade",
        date="2026-05-16",
        region="Pilbara",
        commodity="lithium",
        summary="Port Hedland 港口管理局启动 5 亿澳元扩建招标，新增锂矿散货专用泊位，预计 2028 年投入使用。",
    ),
]

# 政策关键词列表
_POLICY_KEYWORDS: list[str] = [
    "政策", "政府", "审查", "许可", "国有化", "法规",
    "policy", "government", "licence", "regulation",
]


# ─── 业务逻辑 ────────────────────────────────────────────────────────────────

def _parse_date(date_str: str) -> datetime:
    """解析日期字符串。"""
    try:
        return datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError as e:
        raise ValueError(f"无效日期格式: {date_str}，应为 YYYY-MM-DD") from e


def search_news(topic: str, region: str = "", days: int = 7) -> list[dict[str, Any]]:
    """
    搜索矿业新闻。

    Args:
        topic: 搜索主题关键词，如 "lithium", "锂矿", "Pilbara"
        region: 地区过滤，如 "Pilbara", "Australia", "Global"
        days: 查询最近多少天的新闻，默认7天

    Returns:
        匹配的新闻列表
    """
    logger.info("search_news: topic=%s, region=%s, days=%d", topic, region, days)

    if days < 1 or days > 365:
        raise ValueError("days 必须在 1-365 之间")

    cutoff = datetime.now() - timedelta(days=days)
    results: list[dict[str, Any]] = []
    topic_lower = topic.lower()

    for news in NEWS_DB:
        news_date = _parse_date(news.date)
        if news_date < cutoff:
            continue

        # 关键词匹配
        text = f"{news.title} {news.summary} {news.commodity} {news.region}".lower()
        if topic_lower not in text:
            continue

        # 地区过滤
        if region and region.lower() not in news.region.lower():
            continue

        results.append(news.to_dict())

    logger.info("search_news: 返回 %d 条结果", len(results))
    return results


def get_policy_updates(region: str = "Australia", days: int = 7) -> list[dict[str, Any]]:
    """
    获取矿业政策动态。

    Args:
        region: 地区，如 "Australia", "China", "Chile"
        days: 查询最近多少天

    Returns:
        匹配的政策新闻列表
    """
    logger.info("get_policy_updates: region=%s, days=%d", region, days)

    if days < 1 or days > 365:
        raise ValueError("days 必须在 1-365 之间")

    cutoff = datetime.now() - timedelta(days=days)
    results: list[dict[str, Any]] = []
    region_lower = region.lower()

    for news in NEWS_DB:
        news_date = _parse_date(news.date)
        if news_date < cutoff:
            continue

        text = f"{news.title} {news.summary}".lower()
        if not any(kw in text for kw in _POLICY_KEYWORDS):
            continue

        if region_lower not in news.region.lower() and region_lower != "global":
            continue

        results.append(news.to_dict())

    logger.info("get_policy_updates: 返回 %d 条结果", len(results))
    return results


def get_latest_headlines(count: int = 5) -> list[dict[str, Any]]:
    """
    获取最新矿业头条新闻。

    Args:
        count: 返回条数，默认5条

    Returns:
        按日期倒序的新闻列表
    """
    logger.info("get_latest_headlines: count=%d", count)

    if count < 1 or count > 50:
        raise ValueError("count 必须在 1-50 之间")

    sorted_news = sorted(NEWS_DB, key=lambda n: n.date, reverse=True)
    results = [n.to_dict() for n in sorted_news[:count]]

    logger.info("get_latest_headlines: 返回 %d 条结果", len(results))
    return results


# ─── MCP Server ─────────────────────────────────────────────────────────────

mcp = FastMCP("mining-news-server")


@mcp.tool()
def search_news_tool(
    topic: str,
    region: str = "",
    days: int = 7,
) -> str:
    """搜索矿业新闻。"""
    try:
        results = search_news(topic, region, days)
        return json.dumps(results, ensure_ascii=False, indent=2)
    except (ValueError, TypeError) as e:
        logger.error("search_news_tool 失败: %s", e)
        return json.dumps({"error": str(e)})


@mcp.tool()
def get_policy_updates_tool(region: str = "Australia", days: int = 7) -> str:
    """获取矿业政策动态。"""
    try:
        results = get_policy_updates(region, days)
        return json.dumps(results, ensure_ascii=False, indent=2)
    except (ValueError, TypeError) as e:
        logger.error("get_policy_updates_tool 失败: %s", e)
        return json.dumps({"error": str(e)})


@mcp.tool()
def get_latest_headlines_tool(count: int = 5) -> str:
    """获取最新矿业头条新闻。"""
    try:
        results = get_latest_headlines(count)
        return json.dumps(results, ensure_ascii=False, indent=2)
    except (ValueError, TypeError) as e:
        logger.error("get_latest_headlines_tool 失败: %s", e)
        return json.dumps({"error": str(e)})


# ─── 入口 ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import os as _os

    transport = "streamable-http" if "--http" in sys.argv else "stdio"
    port = int(_os.environ.get("MCP_PORT", "8001"))

    if transport == "streamable-http":
        logger.info("启动 news-server，监听 %s:%d", "0.0.0.0", port)
        mcp.run(transport="streamable-http", host="0.0.0.0", port=port, path="/mcp")
    else:
        logger.info("启动 news-server，stdio 模式")
        mcp.run(transport="stdio")
