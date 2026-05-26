"""
测试: Market Server 业务逻辑
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "servers" / "market-server"))

from server import get_price, get_price_summary, get_supply_demand


class TestGetPrice:
    """get_price 函数测试。"""

    def test_lithium_spodumene_default(self) -> None:
        """默认查询锂辉石 7 天数据。"""
        result = get_price("lithium_spodumene")
        assert result["commodity"] == "锂辉石精矿 (6% Li2O, CIF China)"
        assert result["unit"] == "USD/t"
        assert result["latest_price"] == 1280
        assert len(result["history"]) == 7

    def test_lithium_carbonate(self) -> None:
        """查询碳酸锂数据。"""
        result = get_price("lithium_carbonate_cn", days=5)
        assert result["unit"] == "CNY/t"
        assert len(result["history"]) == 5

    def test_trend_calculation(self) -> None:
        """趋势计算应正确。"""
        result = get_price("lithium_spodumene", days=10)
        # 1280 > 1209，应为上涨
        assert result["trend"] == "上涨"
        assert result["period_change_pct"] > 0

    def test_invalid_commodity(self) -> None:
        """无效商品应抛出 ValueError。"""
        with pytest.raises(ValueError, match="未知商品"):
            get_price("gold")

    def test_invalid_days(self) -> None:
        """无效天数应抛出 ValueError。"""
        with pytest.raises(ValueError, match="days 必须在 1-90 之间"):
            get_price("lithium_spodumene", days=0)

        with pytest.raises(ValueError, match="days 必须在 1-90 之间"):
            get_price("lithium_spodumene", days=100)

    def test_result_structure(self) -> None:
        """返回结果应包含所有必要字段。"""
        result = get_price("lithium_spodumene")
        required_keys = {
            "commodity", "unit", "latest_price", "latest_date",
            "period_change_pct", "trend", "history",
        }
        assert required_keys.issubset(result.keys())

    def test_history_item_structure(self) -> None:
        """历史数据项应包含 date, price, change_pct。"""
        result = get_price("lithium_spodumene", days=3)
        for item in result["history"]:
            assert "date" in item
            assert "price" in item
            assert "change_pct" in item


class TestGetSupplyDemand:
    """get_supply_demand 函数测试。"""

    def test_lithium_supply_demand(self) -> None:
        """锂供需数据应包含关键字段。"""
        result = get_supply_demand("lithium")
        assert result["2026_supply_forecast_kt_lce"] == 1180
        assert result["2026_demand_forecast_kt_lce"] == 1120
        assert result["surplus_kt_lce"] == 60
        assert len(result["key_supply_risks"]) > 0
        assert len(result["key_demand_drivers"]) > 0

    def test_invalid_commodity(self) -> None:
        """无效商品应抛出 ValueError。"""
        with pytest.raises(ValueError, match="未知商品"):
            get_supply_demand("copper")


class TestGetPriceSummary:
    """get_price_summary 函数测试。"""

    def test_returns_all_commodities(self) -> None:
        """应返回所有跟踪商品。"""
        result = get_price_summary()
        assert len(result) == 3

    def test_summary_item_structure(self) -> None:
        """摘要项应包含所有必要字段。"""
        result = get_price_summary()
        required_keys = {
            "commodity", "code", "unit", "latest_price",
            "daily_change_pct", "weekly_change_pct",
        }
        for item in result:
            assert required_keys.issubset(item.keys())

    def test_weekly_change_calculation(self) -> None:
        """周涨跌幅应为正数（因为模拟数据整体上涨）。"""
        result = get_price_summary()
        for item in result:
            assert item["weekly_change_pct"] > 0
