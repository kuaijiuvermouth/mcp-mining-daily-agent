"""
MCP Server: Geology & Reserves Data Service
提供矿权储量、勘探数据、项目信息查询能力。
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
logger = logging.getLogger("mining-geology-server")


# ─── 数据模型 ────────────────────────────────────────────────────────────────

@dataclass
class ResourceCategory:
    """资源量分类 (Measured / Indicated / Inferred)。"""

    mt: float
    grade_li2o_pct: float
    contained_li2o_mt: float


@dataclass
class MiningProject:
    """矿业项目。"""

    project_name: str
    owner: str
    location: str
    commodity: str
    stage: str
    resources: dict[str, ResourceCategory | None]
    total_resource_mt: float
    average_grade_li2o_pct: float
    mine_life_years: int | None
    annual_production_kt: int | None
    last_updated: str
    report_reference: str

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "project_name": self.project_name,
            "owner": self.owner,
            "location": self.location,
            "commodity": self.commodity,
            "stage": self.stage,
            "resources": {},
            "total_resource_mt": self.total_resource_mt,
            "average_grade_li2o_pct": self.average_grade_li2o_pct,
            "mine_life_years": self.mine_life_years,
            "annual_production_kt": self.annual_production_kt,
            "last_updated": self.last_updated,
            "report_reference": self.report_reference,
        }
        for key, res in self.resources.items():
            if res is not None:
                result["resources"][key] = {
                    "mt": res.mt,
                    "grade_li2o_pct": res.grade_li2o_pct,
                    "contained_li2o_mt": res.contained_li2o_mt,
                }
            else:
                result["resources"][key] = None
        return result


# ─── 数据层 ─────────────────────────────────────────────────────────────────

PROJECTS_DB: dict[str, MiningProject] = {
    "pilgangoora": MiningProject(
        project_name="Pilgangoora Lithium-Tantalum Project",
        owner="Pilbara Minerals Ltd",
        location="Pilbara, Western Australia",
        commodity="Lithium (Spodumene)",
        stage="Operating",
        resources={
            "measured": ResourceCategory(mt=26.8, grade_li2o_pct=1.28, contained_li2o_mt=0.343),
            "indicated": ResourceCategory(mt=118.3, grade_li2o_pct=1.21, contained_li2o_mt=1.431),
            "inferred": ResourceCategory(mt=67.4, grade_li2o_pct=1.08, contained_li2o_mt=0.728),
        },
        total_resource_mt=212.5,
        average_grade_li2o_pct=1.19,
        mine_life_years=26,
        annual_production_kt=680,
        last_updated="2026-03-15",
        report_reference="NI 43-101 Technical Report, March 2026",
    ),
    "wodgina": MiningProject(
        project_name="Wodgina Lithium Project",
        owner="Mineral Resources Ltd / Albemarle JV",
        location="Pilbara, Western Australia",
        commodity="Lithium (Spodumene)",
        stage="Operating",
        resources={
            "measured": ResourceCategory(mt=31.2, grade_li2o_pct=1.41, contained_li2o_mt=0.440),
            "indicated": ResourceCategory(mt=142.7, grade_li2o_pct=1.33, contained_li2o_mt=1.898),
            "inferred": ResourceCategory(mt=55.1, grade_li2o_pct=1.15, contained_li2o_mt=0.634),
        },
        total_resource_mt=229.0,
        average_grade_li2o_pct=1.30,
        mine_life_years=30,
        annual_production_kt=450,
        last_updated="2025-12-01",
        report_reference="JORC Resource Statement, December 2025",
    ),
    "greenbushes": MiningProject(
        project_name="Greenbushes Lithium Mine",
        owner="Tianqi Lithium / IGO Ltd JV",
        location="Southwest Western Australia",
        commodity="Lithium (Spodumene)",
        stage="Operating",
        resources={
            "measured": ResourceCategory(mt=55.4, grade_li2o_pct=2.01, contained_li2o_mt=1.114),
            "indicated": ResourceCategory(mt=94.6, grade_li2o_pct=1.82, contained_li2o_mt=1.722),
            "inferred": ResourceCategory(mt=38.2, grade_li2o_pct=1.55, contained_li2o_mt=0.592),
        },
        total_resource_mt=188.2,
        average_grade_li2o_pct=1.82,
        mine_life_years=22,
        annual_production_kt=1600,
        last_updated="2026-01-20",
        report_reference="JORC Resource Statement, January 2026",
    ),
    "archer": MiningProject(
        project_name="Archer Lithium Project",
        owner="Global Lithium Resources",
        location="East Pilbara, Western Australia",
        commodity="Lithium (Spodumene)",
        stage="Exploration / Resource Definition",
        resources={
            "measured": None,
            "indicated": ResourceCategory(mt=18.5, grade_li2o_pct=1.35, contained_li2o_mt=0.250),
            "inferred": ResourceCategory(mt=42.3, grade_li2o_pct=1.18, contained_li2o_mt=0.499),
        },
        total_resource_mt=60.8,
        average_grade_li2o_pct=1.23,
        mine_life_years=None,
        annual_production_kt=None,
        last_updated="2026-05-22",
        report_reference="Maiden Resource Estimate, May 2026",
    ),
}


# ─── 业务逻辑 ────────────────────────────────────────────────────────────────

def get_project_info(project: str) -> dict[str, Any]:
    """
    获取矿业项目详细信息。

    Args:
        project: 项目名称或代码

    Returns:
        项目详细信息
    """
    logger.info("get_project_info: project=%s", project)

    key = project.lower().replace(" ", "")

    # 精确匹配
    if key in PROJECTS_DB:
        logger.info("get_project_info: 精确匹配到 %s", key)
        return PROJECTS_DB[key].to_dict()

    # 模糊匹配
    for k, proj in PROJECTS_DB.items():
        if project.lower() in proj.project_name.lower() or project.lower() in k:
            logger.info("get_project_info: 模糊匹配到 %s", k)
            return proj.to_dict()

    logger.warning("get_project_info: 未找到项目 %s", project)
    return {
        "error": f"未找到项目: {project}",
        "available_projects": list(PROJECTS_DB.keys()),
    }


def search_projects(region: str = "Pilbara", commodity: str = "lithium") -> list[dict[str, Any]]:
    """
    按地区和矿种搜索项目列表。

    Args:
        region: 地区关键词
        commodity: 矿种关键词

    Returns:
        匹配的项目摘要列表
    """
    logger.info("search_projects: region=%s, commodity=%s", region, commodity)
    results: list[dict[str, Any]] = []
    region_lower = region.lower()
    commodity_lower = commodity.lower()

    for key, proj in PROJECTS_DB.items():
        if region_lower not in proj.location.lower():
            continue
        if commodity_lower not in proj.commodity.lower():
            continue

        results.append({
            "code": key,
            "name": proj.project_name,
            "owner": proj.owner,
            "stage": proj.stage,
            "total_resource_mt": proj.total_resource_mt,
            "average_grade_li2o_pct": proj.average_grade_li2o_pct,
            "annual_production_kt": proj.annual_production_kt,
        })

    logger.info("search_projects: 返回 %d 个项目", len(results))
    return results


def get_region_summary(region: str = "Pilbara") -> dict[str, Any]:
    """
    获取某地区的矿业概况统计。

    Args:
        region: 地区名称

    Returns:
        地区矿业统计
    """
    logger.info("get_region_summary: region=%s", region)
    region_lower = region.lower()
    project_names: list[str] = []
    total_resource: float = 0.0
    total_production: int = 0

    for proj in PROJECTS_DB.values():
        if region_lower not in proj.location.lower():
            continue
        project_names.append(proj.project_name)
        total_resource += proj.total_resource_mt
        if proj.annual_production_kt is not None:
            total_production += proj.annual_production_kt

    summary: dict[str, Any] = {
        "region": region,
        "project_count": len(project_names),
        "projects": project_names,
        "total_resource_mt": round(total_resource, 1),
        "total_annual_production_kt": total_production,
        "dominant_commodity": "Lithium (Spodumene)",
        "summary": (
            f"{region} 地区共有 {len(project_names)} 个锂矿项目，"
            f"总资源量 {total_resource:.1f} Mt，"
            f"年产能合计 {total_production} kt 锂辉石精矿。"
        ),
    }

    logger.info("get_region_summary: 统计 %d 个项目", len(project_names))
    return summary


# ─── MCP Server ─────────────────────────────────────────────────────────────

mcp = FastMCP("mining-geology-server")


@mcp.tool()
def get_project_info_tool(project: str) -> str:
    """获取矿业项目详细信息（储量、品位、产能等）。"""
    try:
        result = get_project_info(project)
        return json.dumps(result, ensure_ascii=False, indent=2)
    except (ValueError, TypeError) as e:
        logger.error("get_project_info_tool 失败: %s", e)
        return json.dumps({"error": str(e)})


@mcp.tool()
def search_projects_tool(region: str = "Pilbara", commodity: str = "lithium") -> str:
    """按地区和矿种搜索项目列表。"""
    try:
        result = search_projects(region, commodity)
        return json.dumps(result, ensure_ascii=False, indent=2)
    except (ValueError, TypeError) as e:
        logger.error("search_projects_tool 失败: %s", e)
        return json.dumps({"error": str(e)})


@mcp.tool()
def get_region_summary_tool(region: str = "Pilbara") -> str:
    """获取某地区的矿业概况统计。"""
    try:
        result = get_region_summary(region)
        return json.dumps(result, ensure_ascii=False, indent=2)
    except (ValueError, TypeError) as e:
        logger.error("get_region_summary_tool 失败: %s", e)
        return json.dumps({"error": str(e)})


# ─── 入口 ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import os as _os

    transport = "streamable-http" if "--http" in sys.argv else "stdio"
    port = int(_os.environ.get("MCP_PORT", "8003"))

    if transport == "streamable-http":
        logger.info("启动 geology-server，监听 %s:%d", "0.0.0.0", port)
        mcp.run(transport="streamable-http", host="0.0.0.0", port=port, path="/mcp")
    else:
        logger.info("启动 geology-server，stdio 模式")
        mcp.run(transport="stdio")
