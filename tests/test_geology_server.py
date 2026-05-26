"""
测试: Geology Server 业务逻辑
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "servers" / "geology-server"))

from server import get_project_info, get_region_summary, search_projects


class TestGetProjectInfo:
    """get_project_info 函数测试。"""

    def test_exact_match(self) -> None:
        """精确匹配项目代码。"""
        result = get_project_info("pilgangoora")
        assert result["project_name"] == "Pilgangoora Lithium-Tantalum Project"
        assert result["owner"] == "Pilbara Minerals Ltd"
        assert result["total_resource_mt"] == 212.5

    def test_case_insensitive(self) -> None:
        """大小写不敏感。"""
        result = get_project_info("Pilgangoora")
        assert "error" not in result

    def test_fuzzy_match(self) -> None:
        """模糊匹配项目名称。"""
        result = get_project_info("Wodgina")
        assert result["project_name"] == "Wodgina Lithium Project"

    def test_not_found(self) -> None:
        """未找到项目应返回错误信息。"""
        result = get_project_info("nonexistent_project")
        assert "error" in result
        assert "available_projects" in result

    def test_resources_structure(self) -> None:
        """资源量数据结构应正确。"""
        result = get_project_info("pilgangoora")
        resources = result["resources"]
        assert "measured" in resources
        assert "indicated" in resources
        assert "inferred" in resources

        measured = resources["measured"]
        assert "mt" in measured
        assert "grade_li2o_pct" in measured
        assert "contained_li2o_mt" in measured

    def test_exploration_project_no_measured(self) -> None:
        """勘探阶段项目可能没有 measured 资源。"""
        result = get_project_info("archer")
        assert result["resources"]["measured"] is None
        assert result["mine_life_years"] is None


class TestSearchProjects:
    """search_projects 函数测试。"""

    def test_pilbara_lithium(self) -> None:
        """搜索 Pilbara 锂矿项目。"""
        results = search_projects(region="Pilbara", commodity="lithium")
        assert len(results) >= 2
        for item in results:
            assert "Pilbara" in item["name"] or "code" in item

    def test_all_western_australia(self) -> None:
        """搜索西澳所有锂矿。"""
        results = search_projects(region="Western Australia", commodity="lithium")
        assert len(results) >= 3

    def test_no_results(self) -> None:
        """搜索不存在的地区应返回空列表。"""
        results = search_projects(region="Antarctica", commodity="lithium")
        assert results == []

    def test_result_structure(self) -> None:
        """结果应包含摘要字段。"""
        results = search_projects(region="Pilbara")
        assert len(results) > 0
        required_keys = {
            "code", "name", "owner", "stage",
            "total_resource_mt", "average_grade_li2o_pct", "annual_production_kt",
        }
        for item in results:
            assert required_keys.issubset(item.keys())


class TestGetRegionSummary:
    """get_region_summary 函数测试。"""

    def test_pilbara_summary(self) -> None:
        """Pilbara 地区统计。"""
        result = get_region_summary("Pilbara")
        assert result["region"] == "Pilbara"
        assert result["project_count"] >= 2
        assert result["total_resource_mt"] > 0
        assert result["total_annual_production_kt"] > 0

    def test_empty_region(self) -> None:
        """不存在的地区应返回零值。"""
        result = get_region_summary("Mars")
        assert result["project_count"] == 0
        assert result["total_resource_mt"] == 0.0

    def test_summary_text(self) -> None:
        """摘要文本应包含关键数据。"""
        result = get_region_summary("Pilbara")
        assert "Pilbara" in result["summary"]
        assert "Mt" in result["summary"]
