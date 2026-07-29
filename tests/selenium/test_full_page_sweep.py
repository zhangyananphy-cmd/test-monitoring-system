"""Visible, non-destructive route sweep for all management pages."""
from __future__ import annotations

import pytest
from selenium.webdriver.common.by import By

from scripts.run_new_feature_image_demo import assert_text, goto_hash, screenshot
from tests.selenium.test_core_monitoring_smoke import _login_and_open


pytestmark = [pytest.mark.functional, pytest.mark.selenium, pytest.mark.regression]

PAGES = [
    ("PAGE-001", "/overview/focus", "重点关注"),
    ("PAGE-002", "/overview/all", "全部患者"),
    ("PAGE-003", "/overview/warn", "警报提醒"),
    ("PAGE-004", "/monitor", "实时体征"),
    ("PAGE-005", "/patient/info", "患者入院"),
    ("PAGE-006", "/patient/monitor-record", "血糖"),
    ("PAGE-007", "/patient/meal", "用餐记录"),
    ("PAGE-008", "/patient/medicine", "服药记录"),
    ("PAGE-009", "/patient/injection", "注射记录"),
    ("PAGE-010", "/bed/info", "新增床位"),
    ("PAGE-011", "/bed/gateway", "新增网关"),
    ("PAGE-012", "/device/monitor", "网关设备SN"),
    ("PAGE-013", "/system/warn-value", "血糖监测警戒值"),
    ("PAGE-014", "/system/admin-settings", "管理员设置"),
]


@pytest.mark.parametrize(("case_id", "path", "expected_text"), PAGES, ids=[page[0] for page in PAGES])
def test_management_page_sweep(
    selenium_driver,
    selenium_app_base,
    selenium_delay_s,
    selenium_username,
    selenium_password,
    case_id,
    path,
    expected_text,
):
    _login_and_open(
        selenium_driver,
        selenium_app_base,
        selenium_delay_s,
        selenium_username,
        selenium_password,
        path,
    )
    if path not in selenium_driver.current_url:
        raise AssertionError(f"{case_id} 路由跳转异常: {selenium_driver.current_url}")
    assert_text(selenium_driver, expected_text)
    body_text = selenium_driver.execute_script("return document.body.innerText")
    if "无法连接服务" in body_text:
        raise AssertionError(f"{case_id} 页面加载服务失败")
    screenshot(selenium_driver, f"page-sweep-{case_id.lower()}.png")
