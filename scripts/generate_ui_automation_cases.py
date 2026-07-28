#!/usr/bin/env python3
"""从功能测试用例与 UI 原型追溯关系生成 UI 自动化测试用例工作簿。"""
from __future__ import annotations

from collections import Counter
from datetime import date
from pathlib import Path

import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


PROJECT = Path("/Users/zyn/Projects/监测系统自动化")
SOURCE = Path("/Users/zyn/Projects/多参数监控系统总文件/监测系统功能测试用例-详细版.xlsx")
UI_REQUIREMENTS = Path("/Users/zyn/Projects/多参数监控系统自动化/监测系统")
OUTPUT = PROJECT / "测试用例" / "监测系统_UI自动化测试用例.xlsx"

THIN = Side(style="thin", color="B7C9D6")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
TITLE_FONT = Font(name="微软雅黑", size=15, bold=True, color="1F4E79")
HEADER_FONT = Font(name="微软雅黑", size=10, bold=True, color="FFFFFF")
NORMAL_FONT = Font(name="微软雅黑", size=9)
BOLD_FONT = Font(name="微软雅黑", size=10, bold=True)
HEADER_FILL = PatternFill("solid", fgColor="4472C4")
SUBTITLE_FILL = PatternFill("solid", fgColor="D9EAF7")
P0_FILL = PatternFill("solid", fgColor="FFC7CE")
P1_FILL = PatternFill("solid", fgColor="FFEB9C")
P2_FILL = PatternFill("solid", fgColor="C6EFCE")
SPECIAL_FILL = PatternFill("solid", fgColor="E7E6E6")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)


def style_cell(cell, *, header: bool = False, center: bool = False) -> None:
    cell.border = BORDER
    cell.font = HEADER_FONT if header else NORMAL_FONT
    cell.alignment = CENTER if (header or center) else LEFT
    if header:
        cell.fill = HEADER_FILL


def automation_method(test_type: str, title: str) -> tuple[str, str, str]:
    """Return automation layer, suite and a concise execution technique."""
    special = "性能测试" in test_type or "兼容性测试" in test_type
    if special:
        if "性能" in test_type:
            return "专项自动化", "专项", "JMeter/k6 或长稳任务；不纳入每次 UI 回归"
        return "跨浏览器自动化", "专项", "Playwright/Selenium 参数化浏览器矩阵执行"
    if any(word in title for word in ("WebSocket", "实时", "报警", "网络", "500", "超时", "断线", "数据一致", "并发")):
        return "E2E + API/Mock", "回归", "UI 操作 + API/Mock 构造状态，轮询等待最终业务结果"
    if "安全测试" in test_type:
        return "E2E + API 校验", "回归", "UI 输入边界值，并校验前后端拒绝及提示"
    if "数据验证" in test_type:
        return "E2E + API/DB", "回归", "UI 结果与测试 API/只读数据查询交叉断言"
    if "边界值" in test_type:
        return "数据驱动 E2E", "回归", "pytest 参数化边界数据，逐项校验字段错误提示"
    return "UI E2E", "冒烟" if "P0" else "回归", "Selenium + pytest；优先 data-testid，其次语义化定位"


def data_tag(module: str, submodule: str, title: str) -> str:
    text = f"{module} {submodule} {title}"
    if any(word in text for word in ("入院", "患者", "床位")):
        return "患者/床位 fixture"
    if any(word in text for word in ("网关", "设备", "佩戴", "监测")):
        return "设备/网关 fixture"
    if any(word in text for word in ("血糖", "尿酸", "乳酸", "体征", "警戒", "报警")):
        return "体征数据 fixture"
    if "权限" in text or "角色" in text:
        return "多角色账号 fixture"
    return "管理员账号 fixture"


def cleanup(title: str) -> str:
    if any(word in title for word in ("新增", "入院", "佩戴", "绑定", "开始监测")):
        return "删除/解绑本用例创建的数据，恢复初始状态"
    if any(word in title for word in ("修改", "保存", "警戒", "参数")):
        return "恢复修改前值；使用独立 fixture 隔离数据"
    return "fixture 自动回收；不依赖其他用例产生的数据"


def main() -> None:
    source_ws = openpyxl.load_workbook(SOURCE, data_only=True)["测试用例"]
    rows = []
    for source_row in source_ws.iter_rows(min_row=5, values_only=True):
        if not source_row[1]:
            continue
        _, case_id, module, submodule, scenario, precondition, steps, expected, priority, test_type, screenshot, _ = source_row
        layer, suite, technique = automation_method(str(test_type), str(scenario))
        screenshot = str(screenshot or "")
        requirement = screenshot if screenshot and (UI_REQUIREMENTS / screenshot).exists() else "功能用例需求项（无对应原型图）"
        rows.append({
            "source_id": str(case_id), "auto_id": f"AUTO-{case_id}", "module": str(module),
            "submodule": str(submodule), "scenario": str(scenario), "precondition": str(precondition or ""),
            "steps": str(steps or ""), "expected": str(expected or ""), "priority": str(priority),
            "type": str(test_type), "screenshot": screenshot, "requirement": requirement,
            "layer": layer, "suite": suite, "technique": technique,
            "data": data_tag(str(module), str(submodule), str(scenario)), "cleanup": cleanup(str(scenario)),
        })

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "自动化用例"
    headers = ["序号", "自动化用例编号", "关联功能用例", "测试模块", "子模块", "测试场景", "优先级", "测试类型", "自动化分层", "建议套件", "前置数据", "自动化步骤", "稳定断言", "清理策略", "原型需求/截图", "实施状态"]
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
    ws.cell(1, 1, "患者体征监测系统 — UI 自动化测试用例")
    ws.cell(1, 1).font = TITLE_FONT; ws.cell(1, 1).alignment = CENTER
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(headers))
    ws.cell(2, 1, f"基于 UI 原型目录与《监测系统功能测试用例-详细版》生成 | 有效用例：{len(rows)} | 生成日期：{date.today().isoformat()}")
    ws.cell(2, 1).fill = SUBTITLE_FILL; ws.cell(2, 1).font = BOLD_FONT; ws.cell(2, 1).alignment = CENTER
    for col, header in enumerate(headers, 1):
        cell = ws.cell(4, col, header); style_cell(cell, header=True)
    for index, item in enumerate(rows, 1):
        values = [index, item["auto_id"], item["source_id"], item["module"], item["submodule"], item["scenario"], item["priority"], item["type"], item["layer"], item["suite"], item["data"], f"{item['steps']}\n\n执行方式：{item['technique']}", item["expected"], item["cleanup"], item["requirement"], "待实现"]
        row_num = index + 4
        for col, value in enumerate(values, 1):
            cell = ws.cell(row_num, col, value); style_cell(cell, center=col in (1, 2, 3, 7, 8, 9, 10, 16))
        ws.cell(row_num, 7).fill = {"P0": P0_FILL, "P1": P1_FILL, "P2": P2_FILL}.get(item["priority"], SPECIAL_FILL)
        if item["suite"] == "专项":
            ws.cell(row_num, 10).fill = SPECIAL_FILL
        ws.row_dimensions[row_num].height = 78
    widths = [7, 17, 15, 12, 18, 38, 8, 12, 18, 10, 20, 55, 55, 27, 38, 11]
    for col, width in enumerate(widths, 1): ws.column_dimensions[get_column_letter(col)].width = width
    ws.row_dimensions[1].height = 28; ws.row_dimensions[2].height = 22; ws.row_dimensions[4].height = 30
    ws.freeze_panes = "A5"; ws.auto_filter.ref = f"A4:P{len(rows) + 4}"

    trace = wb.create_sheet("需求追溯")
    trace_headers = ["自动化用例编号", "功能用例编号", "模块", "测试场景", "UI 原型需求/截图", "需求可追溯性"]
    for col, header in enumerate(trace_headers, 1): style_cell(trace.cell(1, col, header), header=True)
    for row_num, item in enumerate(rows, 2):
        values = [item["auto_id"], item["source_id"], item["module"], item["scenario"], item["requirement"], "已关联原型" if item["screenshot"] else "需产品补充原型/验收规则"]
        for col, value in enumerate(values, 1): style_cell(trace.cell(row_num, col, value), center=col in (1, 2, 6))
    for col, width in enumerate([18, 16, 14, 46, 45, 24], 1): trace.column_dimensions[get_column_letter(col)].width = width
    trace.freeze_panes = "A2"; trace.auto_filter.ref = f"A1:F{len(rows) + 1}"

    stat = wb.create_sheet("覆盖统计")
    stat.merge_cells("A1:D1"); stat.cell(1, 1, "自动化覆盖与执行策略")
    stat.cell(1, 1).font = TITLE_FONT; stat.cell(1, 1).alignment = CENTER
    stat_rows = [
        ("有效功能用例", len(rows), "源表标题/统计写 219 条，但实际有效数据为 218 条", "需回填源表统计"),
        ("P0 冒烟候选", sum(x["priority"] == "P0" for x in rows), "建议每次部署执行", "UI E2E 优先"),
        ("P1 回归候选", sum(x["priority"] == "P1" for x in rows), "建议每日/合并前执行", "含数据驱动与 API/Mock"),
        ("P2 专项/扩展", sum(x["priority"] == "P2" for x in rows), "夜间或发布前执行", "含性能、兼容性、长稳"),
        ("已关联 UI 原型", sum(bool(x["screenshot"]) for x in rows), "原型文件存在且可追溯", "用于视觉/文案验收"),
        ("需补充原型", sum(not bool(x["screenshot"]) for x in rows), "功能用例存在但没有关联截图", "以产品验收规则为准"),
    ]
    for col, header in enumerate(["统计项", "数量", "说明", "执行建议"], 1): style_cell(stat.cell(3, col, header), header=True)
    for row_num, values in enumerate(stat_rows, 4):
        for col, value in enumerate(values, 1): style_cell(stat.cell(row_num, col, value), center=col == 2)
    stat.cell(11, 1, "模块"); stat.cell(11, 2, "用例数"); stat.cell(11, 3, "P0"); stat.cell(11, 4, "建议自动化入口")
    for col in range(1, 5): style_cell(stat.cell(11, col), header=True)
    modules = Counter(x["module"] for x in rows)
    for row_num, (module, count) in enumerate(modules.items(), 12):
        values = [module, count, sum(x["module"] == module and x["priority"] == "P0" for x in rows), "按模块 Page Object / fixture 拆分"]
        for col, value in enumerate(values, 1): style_cell(stat.cell(row_num, col, value), center=col in (2, 3))
    for col, width in enumerate([24, 12, 12, 48], 1): stat.column_dimensions[get_column_letter(col)].width = width

    env = wb.create_sheet("自动化约定")
    env.merge_cells("A1:B1"); env.cell(1, 1, "自动化实施约定")
    env.cell(1, 1).font = TITLE_FONT; env.cell(1, 1).alignment = CENTER
    for col, header in enumerate(["项目", "约定"], 1): style_cell(env.cell(3, col, header), header=True)
    agreements = [
        ("框架", "沿用当前项目 Selenium + pytest；可在需跨浏览器/网络拦截处补充 Playwright。"),
        ("定位规范", "开发提供 data-testid；禁止依赖不稳定的绝对 XPath、坐标或随机文本。"),
        ("测试数据", "使用 API/数据库 fixture 创建患者、床位、网关、设备和体征数据；禁止依赖生产数据。"),
        ("异步断言", "WebSocket、轮询和接口刷新采用显式等待并断言最终业务状态，避免固定 sleep。"),
        ("清理", "新增、绑定、修改类用例在 teardown 恢复数据；用例之间必须可独立重复运行。"),
        ("专项项", "性能、24h 长稳、浏览器兼容性不并入快速 UI 回归，分别接入专项流水线。"),
        ("源数据说明", "源参考表实际有效用例 218 条；工作簿按 218 条生成，保留功能用例编号以便回溯。"),
    ]
    for row_num, values in enumerate(agreements, 4):
        for col, value in enumerate(values, 1): style_cell(env.cell(row_num, col, value))
        env.row_dimensions[row_num].height = 32
    env.column_dimensions["A"].width = 20; env.column_dimensions["B"].width = 100

    wb.save(OUTPUT)
    print(f"Generated: {OUTPUT}")
    print(f"Cases: {len(rows)} | P0={sum(x['priority'] == 'P0' for x in rows)} | P1={sum(x['priority'] == 'P1' for x in rows)} | P2={sum(x['priority'] == 'P2' for x in rows)}")


if __name__ == "__main__":
    main()
