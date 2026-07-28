"""Non-destructive P0 smoke coverage for the core monitoring modules."""
from __future__ import annotations

import pytest
from selenium.webdriver.common.by import By

from scripts.run_new_feature_image_demo import (
    assert_text,
    clear_and_fill,
    click_button,
    goto_hash,
    goto_login_fresh,
    screenshot,
    visible_elements,
    wait_login_success,
    wait_visible,
)


pytestmark = [pytest.mark.functional, pytest.mark.selenium]


def _open_route(driver, app_base: str, delay_s: float, path: str) -> None:
    goto_hash(driver, app_base, path, delay_s)
    if path not in driver.current_url:
        raise AssertionError(f"路由未打开: 期望 {path}，实际 {driver.current_url}")


def _login_and_open(
    selenium_driver,
    selenium_app_base: str,
    selenium_delay_s: float,
    selenium_username: str,
    selenium_password: str,
    path: str,
) -> None:
    body_text = selenium_driver.execute_script("return document.body.innerText")
    if "#/login" in selenium_driver.current_url or "捷鹿多参数监测系统" in body_text:
        goto_login_fresh(selenium_driver, selenium_app_base, selenium_delay_s)
        clear_and_fill(
            selenium_driver,
            wait_visible(selenium_driver, By.XPATH, "//input[@placeholder='请输入用户名']"),
            selenium_username,
            selenium_delay_s,
        )
        clear_and_fill(
            selenium_driver,
            wait_visible(selenium_driver, By.XPATH, "//input[@placeholder='请输入密码']"),
            selenium_password,
            selenium_delay_s,
        )
        click_button(selenium_driver, "登录", selenium_delay_s)
        wait_login_success(selenium_driver)
    _open_route(selenium_driver, selenium_app_base, selenium_delay_s, path)


@pytest.mark.case_id("HP-001")
def test_all_patients_page_loads(
    selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password
):
    """AUTO-HP-001: 全部患者页面加载并提供筛选与列表计数。"""
    _login_and_open(
        selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password, "/overview/all"
    )
    assert_text(selenium_driver, "全部患者")
    assert_text(selenium_driver, "选择病区")
    assert_text(selenium_driver, "共")
    if not visible_elements(selenium_driver, By.XPATH, "//input[@placeholder='请输入姓名/床号']"):
        raise AssertionError("全部患者页缺少姓名/床号搜索框")
    screenshot(selenium_driver, "core-hp-001-overview-all.png")


@pytest.mark.case_id("HP-014")
def test_focus_patients_page_loads(
    selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password
):
    """AUTO-HP-014: 重点关注患者页面加载并提供筛选与列表计数。"""
    _login_and_open(
        selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password, "/overview/focus"
    )
    assert_text(selenium_driver, "重点关注")
    assert_text(selenium_driver, "选择病区")
    assert_text(selenium_driver, "共")
    if not visible_elements(selenium_driver, By.XPATH, "//input[@placeholder='请输入姓名/床号']"):
        raise AssertionError("重点关注页缺少姓名/床号搜索框")
    screenshot(selenium_driver, "core-hp-014-overview-focus.png")


@pytest.mark.case_id("CW-001")
def test_bed_management_page_loads(
    selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password
):
    """AUTO-CW-001: 床位管理页面展示病区层级及新增床位入口。"""
    _login_and_open(
        selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password, "/bed/info"
    )
    assert_text(selenium_driver, "病区列表")
    assert_text(selenium_driver, "新增床位")
    assert_text(selenium_driver, "所属病区")
    screenshot(selenium_driver, "core-cw-001-bed-info.png")


@pytest.mark.case_id("WG-001")
def test_gateway_management_page_loads(
    selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password
):
    """AUTO-WG-001: 网关管理页面展示列表与新增网关入口。"""
    _login_and_open(
        selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password, "/bed/gateway"
    )
    assert_text(selenium_driver, "新增网关")
    assert_text(selenium_driver, "网关设备SN号")
    screenshot(selenium_driver, "core-wg-001-bed-gateway.png")


@pytest.mark.case_id("SB-001")
def test_monitoring_devices_page_loads(
    selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password
):
    """AUTO-SB-001: 监测设备管理页面展示设备信息字段。"""
    _login_and_open(
        selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password, "/device/monitor"
    )
    for text in ("网关设备SN", "设备类型", "传感器序列号", "设备状态", "监测开始时间"):
        assert_text(selenium_driver, text)
    screenshot(selenium_driver, "core-sb-001-device-monitor.png")


@pytest.mark.case_id("XT-001")
def test_warning_value_settings_page_loads(
    selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password
):
    """AUTO-XT-001: 参数设置页面展示当前监测阈值及服务器地址。"""
    _login_and_open(
        selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password, "/system/warn-value"
    )
    for text in ("血糖监测警戒值", "尿酸监测警戒值", "乳酸监测警戒值", "服务器地址"):
        assert_text(selenium_driver, text)
    if len(visible_elements(selenium_driver, By.TAG_NAME, "input")) < 7:
        raise AssertionError("参数设置页输入框数量不足")
    screenshot(selenium_driver, "core-xt-001-system-settings.png")


@pytest.mark.case_id("JB-021")
def test_patient_information_page_loads(
    selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password
):
    """AUTO-JB-021: 患者基本信息页面展示查询与入院入口。"""
    _login_and_open(
        selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password, "/patient/info"
    )
    for text in ("患者入院", "患者姓名", "病区 / 床号"):
        assert_text(selenium_driver, text)
    screenshot(selenium_driver, "core-jb-021-patient-info.png")


@pytest.mark.case_id("JC-005")
def test_patient_monitor_record_page_loads(
    selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password
):
    """AUTO-JC-005: 监测记录页展示血糖、尿酸、乳酸数据分类。"""
    _login_and_open(
        selenium_driver,
        selenium_app_base,
        selenium_delay_s,
        selenium_username,
        selenium_password,
        "/patient/monitor-record",
    )
    for text in ("血糖", "尿酸", "乳酸", "开始日期", "结束日期"):
        assert_text(selenium_driver, text)
    screenshot(selenium_driver, "core-jc-005-monitor-record.png")


@pytest.mark.case_id("HP-009")
def test_alert_reminder_page_loads(
    selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password
):
    """AUTO-HP-009: 警报提醒页面正常加载并显示告警状态。"""
    _login_and_open(
        selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password, "/overview/warn"
    )
    assert_text(selenium_driver, "警报提醒")
    screenshot(selenium_driver, "core-hp-009-overview-warn.png")


def _open_admit_modal(
    selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password
):
    _login_and_open(
        selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password, "/patient/info"
    )
    click_button(selenium_driver, "患者入院", selenium_delay_s)
    return wait_visible(
        selenium_driver,
        By.XPATH,
        "//*[contains(@class, 'n-modal') or @role='dialog'][.//*[contains(normalize-space(.), '患者入院')]]",
        timeout=10,
        last=True,
    )


@pytest.mark.case_id("JB-003")
def test_admit_patient_name_is_required(
    selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password
):
    """AUTO-JB-003: 入院时未填写患者姓名应被阻止。"""
    modal = _open_admit_modal(
        selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password
    )
    inputs = visible_elements(modal, By.TAG_NAME, "input")
    if not inputs:
        raise AssertionError("患者入院弹窗未找到身份证号输入框")
    clear_and_fill(selenium_driver, inputs[0], "110101199001011230", selenium_delay_s)
    click_button(selenium_driver, "确定", selenium_delay_s, root=modal)
    assert_text(selenium_driver, "请输入患者姓名")
    screenshot(selenium_driver, "core-jb-003-admit-required-name.png")


@pytest.mark.case_id("JB-006")
def test_admit_patient_bed_is_required(
    selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password
):
    """AUTO-JB-006: 填写合法身份证号后未选择床号应被阻止。"""
    modal = _open_admit_modal(
        selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password
    )
    inputs = visible_elements(modal, By.TAG_NAME, "input")
    if len(inputs) < 2:
        raise AssertionError("患者入院弹窗输入框数量不足")
    clear_and_fill(selenium_driver, inputs[0], "110101199001011230", selenium_delay_s)
    clear_and_fill(selenium_driver, inputs[1], "自动化患者", selenium_delay_s)
    click_button(selenium_driver, "确定", selenium_delay_s, root=modal)
    if not modal.is_displayed():
        raise AssertionError("未选择床号时入院弹窗被关闭，疑似发生了意外提交")
    if "入院成功" in selenium_driver.execute_script("return document.body.innerText"):
        raise AssertionError("未选择床号时不应允许患者入院成功")
    screenshot(selenium_driver, "core-jb-006-admit-required-bed.png")
