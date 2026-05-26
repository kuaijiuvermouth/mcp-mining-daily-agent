"""
MCP Server: Mining Market Data Service
提供矿产品价格、走势、供需数据查询能力。
"""

from __future__ import annotations

import json
import logging
import sys
from dataclasses import dataclass
from typing import Any

from mcp.server.fastmcp import FastMCP

# ─── 日志配置 ────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)-25s | %(levelname)-8s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    stream=sys.stdout,
)
logger = logging.getLogger("mining-market-server")


# ─── 数据模型 ────────────────────────────────────────────────────────────────

@dataclass
class PricePoint:
    """单个价格数据点。"""

    date: str
    price: float
    change_pct: float


@dataclass
class PriceSeries:
    """价格序列。"""

    name: str
    unit: str
    data: list[PricePoint]

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "unit": self.unit,
            "data": [
                {"date": p.date, "price": p.price, "change_pct": p.change_pct}
                for p in self.data
            ],
        }


# ─── 数据层 ─────────────────────────────────────────────────────────────────

def _make_series(
    name: str,
    unit: str,
    raw: list[tuple[str, float, float]],
) -> PriceSeries:
    return PriceSeries(
        name=name,
        unit=unit,
        data=[PricePoint(date=d, price=p, change_pct=c) for d, p, c in raw],
    )


PRICE_HISTORY: dict[str, PriceSeries] = {
    "lithium_spodumene": _make_series(
        name="锂辉石精矿 (6% Li2O, CIF China)",
        unit="USD/t",
        raw=[
            ("2026-05-25", 1280, 1.1),
            ("2026-05-24", 1266, 0.8),
            ("2026-05-23", 1256, 1.3),
            ("2026-05-22", 1240, 0.5),
            ("2026-05-21", 1234, -0.2),
            ("2026-05-20", 1236, 0.9),
            ("2026-05-19", 1225, 0.4),
            ("2026-05-18", 1220, -0.3),
            ("2026-05-17", 1224, 1.2),
            ("2026-05-16", 1209, 0.6),
        ],
    ),
    "lithium_carbonate_cn": _make_series(
        name="碳酸锂 (电池级, 中国现货)",
        unit="CNY/t",
        raw=[
            ("2026-05-25", 102500, 0.7),
            ("2026-05-24", 101800, 1.2),
            ("2026-05-23", 100600, 0.9),
            ("2026-05-22", 99700, 0.5),
            ("2026-05-21", 99200, 1.5),
            ("2026-05-20", 97730, 0.3),
            ("2026-05-19", 97440, -0.1),
            ("2026-05-18", 97540, 0.8),
            ("2026-05-17", 96760, 0.4),
            ("2026-05-16", 96370, 0.2),
        ],
    ),
    "lithium_hydroxide": _make_series(
        name="氢氧化锂 (电池级, CIF 日韩)",
        unit="USD/t",
        raw=[
            ("2026-05-25", 14200, 0.9),
            ("2026-05-24", 14075, 0.6),
            ("2026-05-23", 13990, 1.1),
            ("2026-05-22", 13838, 0.4),
            ("2026-05-21", 13783, 0.7),
            ("2026-05-20", 13687, 0.3),
            ("2026-05-19", 13646, -0.2),
            ("2026-05-18", 13673, 0.5),
            ("2026-05-17", 13605, 0.8),
            ("2026-05-16", 13497, 0.4),
        ],
    ),
}

SUPPLY_DEMAND: dict[str, dict[str, Any]] = {
    "lithium": {
        "2026_supply_forecast_kt_lce": 1180,
        "2026_demand_forecast_kt_lce": 1120,
        "surplus_kt_lce": 60,
        "yoy_demand_growth_pct": 22,
        "yoy_supply_growth_pct": 18,
        "key_supply_risks": [
            "智利 SQM 国有化过渡期产量不确定性",
            "澳洲 Greenbushes 矿山维护停产 (Q3)",
            "非洲新产能爬坡低于预期",
        ],
        "key_demand_drivers": [
            "欧洲 EV 渗透率超预期 (Q1 达 28%)",
            "中国储能装机量同比 +45%",
            "北美 IRA 补贴拉动本土电池产能",
        ],
    },
}

VALID_COMMODITIES: frozenset[str] = frozenset(PRICE_HISTORY.keys())


# ─── 业务逻辑 ────────────────────────────────────────────────────────────────

def get_price(commodity: str, days: int = 7) -> dict[str, Any]:
    """
    获取矿产品价格走势。

    Args:
        commodity: 商品代码
        days: 返回最近多少天数据

    Returns:
        价格走势数据
    """
    logger.info("get_price: commodity=%s, days=%d", commodity, days)

    if commodity not in VALID_COMMODITIES:
        raise ValueError(f"未知商品: {commodity}，可选: {list(VALID_COMMODITIES)}")

    if days < 1 or days > 90:
        raise ValueError("days 必须在 1-90 之间")

    series = PRICE_HISTORY[commodity]
    idx = min(days - 1, len(series.data) - 1)
    base_price = series.data[idx].price
    latest_price = series.data[0].price
    period_change = round((latest_price - base_price) / base_price * 100, 2)

    return {
        "commodity": series.name,
        "unit": series.unit,
        "latest_price": latest_price,
        "latest_date": series.data[0].date,
        "period_change_pct": period_change,
        "trend": "上涨" if period_change > 0 else "下跌",
        "history": [
            {"date": p.date, "price": p.price, "change_pct": p.change_pct}
            for p in series.data[:days]
        ],
    }


def get_supply_demand(commodity: str = "lithium") -> dict[str, Any]:
    """获取矿产品供需平衡数据。"""
    logger.info("get_supply_demand: commodity=%s", commodity)

    if commodity not in SUPPLY_DEMAND:
        raise ValueError(f"未知商品: {commodity}")

    return SUPPLY_DEMAND[commodity]


def get_price_summary() -> list[dict[str, Any]]:
    """获取所有跟踪商品的最新价格摘要。"""
    logger.info("get_price_summary")
    summary: list[dict[str, Any]] = []

    for key, series in PRICE_HISTORY.items():
        latest = series.data[0]
        week_ago = series.data[min(6, len(series.data) - 1)]
        weekly_change = round(
            (latest.price - week_ago.price) / week_ago.price * 100, 2,
        )
        summary.append({
            "commodity": series.name,
            "code": key,
            "unit": series.unit,
            "latest_price": latest.price,
            "daily_change_pct": latest.change_pct,
            "weekly_change_pct": weekly_change,
        })

    logger.info("get_price_summary: 返回 %d 个商品", len(summary))
    return summary


# ─── MCP Server ─────────────────────────────────────────────────────────────

mcp = FastMCP("mining-market-server")


@mcp.tool()
def get_price_tool(commodity: str = "lithium_spodumene", days: int = 7) -> str:
    """获取矿产品价格走势。"""
    try:
        result = get_price(commodity, days)
        return json.dumps(result, ensure_ascii=False, indent=2)
    except (ValueError, TypeError) as e:
        logger.error("get_price_tool 失败: %s", e)
        return json.dumps({"error": str(e)})


@mcp.tool()
def get_supply_demand_tool(commodity: str = "lithium") -> str:
    """获取矿产品供需平衡数据。"""
    try:
        result = get_supply_demand(commodity)
        return json.dumps(result, ensure_ascii=False, indent=2)
    except (ValueError, TypeError) as e:
        logger.error("get_supply_demand_tool 失败: %s", e)
        return json.dumps({"error": str(e)})


@mcp.tool()
def get_price_summary_tool() -> str:
    """获取所有跟踪商品的最新价格摘要。"""
    try:
        result = get_price_summary()
        return json.dumps(result, ensure_ascii=False, indent=2)
    except (ValueError, TypeError) as e:
        logger.error("get_price_summary_tool 失败: %s", e)
        return json.dumps({"error": str(e)})


# ─── 入口 ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import os as _os

    transport = "streamable-http" if "--http" in sys.argv else "stdio"
    port = int(_os.environ.get("MCP_PORT", "8002"))

    if transport == "streamable-http":
        logger.info("启动 market-server，监听 %s:%d", "0.0.0.0", port)
        mcp.run(transport="streamable-http", host="0.0.0.0", port=port, path="/mcp")
    else:
        logger.info("启动 market-server，stdio 模式")
        mcp.run(transport="stdio")
