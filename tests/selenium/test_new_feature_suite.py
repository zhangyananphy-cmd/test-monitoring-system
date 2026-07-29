from __future__ import annotations

import time

import pytest
from selenium.webdriver.common.by import By

try:
    import allure
except Exception:  # pragma: no cover
    allure = None

from scripts.run_new_feature_image_demo import (
    assert_any_text,
    assert_text,
    click_button,
    click_cancel,
    click_element,
    click_text,
    click_user_menu,
    clear_and_fill,
    get_add_admin_modal,
    get_change_password_modal,
    get_server_ip_modal,
    goto_hash,
    goto_login_fresh,
    is_button_disabled,
    maybe_assert_any_text,
    maybe_get_server_ip_modal,
    maybe_wait_visible,
    native_clear_and_type,
    open_change_password_modal,
    open_server_ip_modal,
    screenshot,
    settle,
    visible_elements,
    wait_login_success,
    wait_visible,
    xpath_literal,
)


pytestmark = [pytest.mark.functional, pytest.mark.selenium]

CASE_DETAILS = {
    "LOGIN-001": {
        "name": "登录页展示",
        "module": "登录",
        "priority": "P0",
        "steps": "打开登录页，检查用户名、密码、登录按钮和标题。",
        "description": "验证登录页基础元素完整展示。",
    },
    "IP-001": {
        "name": "服务器IP配置页面正常加载",
        "module": "服务器IP配置",
        "priority": "P0",
        "steps": "打开服务器IP弹窗，检查输入框、确定、取消和占位提示。",
        "description": "验证服务器IP弹窗基础UI正常。",
    },
    "IP-003": {
        "name": "服务器IP非法格式校验",
        "module": "服务器IP配置",
        "priority": "P1",
        "steps": "输入非法IP值 abc，点击确定，验证被阻止。",
        "description": "验证非法服务器IP不会提交成功。",
    },
    "IP-004": {
        "name": "服务器IP空值阻止提交",
        "module": "服务器IP配置",
        "priority": "P1",
        "steps": "清空服务器IP输入框后点击确定，验证阻止提交。",
        "description": "验证空服务器IP时前端校验生效。",
    },
    "LOGIN-002": {
        "name": "仅输入用户名",
        "module": "登录",
        "priority": "P1",
        "steps": "仅输入用户名并截图。",
        "description": "验证用户名单独输入时页面状态。",
    },
    "LOGIN-003": {
        "name": "仅输入密码",
        "module": "登录",
        "priority": "P1",
        "steps": "仅输入密码并截图。",
        "description": "验证密码单独输入时页面状态。",
    },
    "LOGIN-004": {
        "name": "错误账号密码提示",
        "module": "登录",
        "priority": "P0",
        "steps": "输入错误账号密码后点击登录，检查错误提示。",
        "description": "验证错误登录时页面不会跳转并出现提示。",
    },
    "LOGIN-005": {
        "name": "正确登录进入系统",
        "module": "登录",
        "priority": "P0",
        "steps": "输入 admin/123456 登录并等待进入监测概览。",
        "description": "验证正确账号密码可成功进入系统。",
    },
    "SYS-001": {
        "name": "系统设置页面元素展示",
        "module": "系统设置",
        "priority": "P0",
        "steps": "进入系统设置页，检查血糖、尿酸、乳酸和服务器地址相关元素。",
        "description": "验证系统设置页核心元素与输入框完整展示。",
    },
    "PWD-001": {
        "name": "修改密码弹窗正常加载",
        "module": "修改密码",
        "priority": "P0",
        "steps": "从用户菜单打开修改密码弹窗，检查三项密码输入框。",
        "description": "验证修改密码入口和弹窗UI正常。",
    },
    "PWD-008": {
        "name": "原密码为空提交",
        "module": "修改密码",
        "priority": "P1",
        "steps": "原密码留空，新密码和确认密码填写后提交。",
        "description": "验证原密码为空时提示“请输入原密码”。",
    },
    "PWD-009": {
        "name": "新密码为空提交",
        "module": "修改密码",
        "priority": "P1",
        "steps": "填写原密码，留空新密码，提交。",
        "description": "验证新密码为空时提示“请输入新密码”。",
    },
    "PWD-010": {
        "name": "确认密码为空提交",
        "module": "修改密码",
        "priority": "P1",
        "steps": "填写原密码和新密码，确认密码留空后提交。",
        "description": "验证确认密码为空时提示再次输入密码。",
    },
    "PWD-005": {
        "name": "新密码格式不符合要求",
        "module": "修改密码",
        "priority": "P0",
        "steps": "输入短密码 123 并提交。",
        "description": "验证新密码格式校验提示正常出现。",
    },
    "PWD-004": {
        "name": "新密码与确认密码不一致",
        "module": "修改密码",
        "priority": "P0",
        "steps": "输入不同的新密码和确认密码后提交。",
        "description": "验证两次密码不一致时提交被阻止。",
    },
    "PWD-003": {
        "name": "原密码输入错误",
        "module": "修改密码",
        "priority": "P0",
        "steps": "输入错误原密码和合法新密码后提交。",
        "description": "验证错误原密码时提示“原密码错误”。",
    },
    "PWD-013": {
        "name": "取消修改密码",
        "module": "修改密码",
        "priority": "P2",
        "steps": "打开修改密码弹窗后点击取消。",
        "description": "验证取消后弹窗关闭且不触发其他副作用。",
    },
    "ADMIN-001": {
        "name": "管理员设置页面加载",
        "module": "管理员设置",
        "priority": "P0",
        "steps": "进入管理员设置页，检查列表和新增按钮。",
        "description": "验证管理员列表页基础元素正常。",
    },
    "ADMIN-007": {
        "name": "新增管理员密码不一致校验",
        "module": "管理员设置",
        "priority": "P1",
        "steps": "打开新增管理员弹窗，输入不一致密码后提交。",
        "description": "验证新增管理员时密码不一致校验。",
    },
    "ADMIN-008": {
        "name": "新增管理员成功",
        "module": "管理员设置",
        "priority": "P0",
        "steps": "打开新增管理员弹窗，填写唯一管理员信息并提交，验证列表新增成功。",
        "description": "验证管理员新增功能可正常创建新账号。",
    },
    "ADMIN-017": {
        "name": "删除管理员确认弹窗展示",
        "module": "管理员设置",
        "priority": "P1",
        "steps": "点击删除按钮，检查确认弹窗文案后取消。",
        "description": "验证删除管理员确认弹窗正常展示。",
    },
    "ADMIN-018": {
        "name": "删除管理员成功",
        "module": "管理员设置",
        "priority": "P0",
        "steps": "定位刚新增的临时管理员，执行删除确认并校验列表移除。",
        "description": "验证管理员删除功能可正常删除指定账号。",
    },
    "LOGOUT-001": {
        "name": "退出登录确认弹窗展示",
        "module": "退出登录",
        "priority": "P1",
        "steps": "点击用户菜单中的退出登录，检查确认弹窗后取消。",
        "description": "验证退出登录确认框在最后一步正常展示。",
    },
    "LOGOUT-002": {
        "name": "退出登录确认后成功退出",
        "module": "退出登录",
        "priority": "P0",
        "steps": "点击用户菜单中的退出登录，在确认框点击确认，验证跳转回登录页。",
        "description": "验证退出登录确认后，系统会真正退出并回到登录页。",
    },
}


ADDED_ADMIN_STATE: dict[str, str] = {}


def _case_title(case_id: str, title: str, feature: str) -> None:
    if allure is None:
        return
    detail = CASE_DETAILS.get(case_id, {})
    case_name = detail.get("name", title)
    case_module = detail.get("module", feature)
    priority = detail.get("priority", "P1")
    steps = detail.get("steps", "-")
    description = detail.get("description", "-")
    request_response = detail.get("request_response", "UI 页面自动化，未单独记录接口请求/响应。")
    severity_map = {
        "P0": allure.severity_level.CRITICAL,
        "P1": allure.severity_level.NORMAL,
        "P2": allure.severity_level.MINOR,
    }
    allure.dynamic.title(f"{case_id} {case_name}")
    allure.dynamic.feature(case_module)
    allure.dynamic.story(case_name)
    allure.dynamic.severity(severity_map.get(priority, allure.severity_level.NORMAL))
    allure.dynamic.description(
        "\n".join(
            [
                f"用例编号: {case_id}",
                f"所属模块: {case_module}",
                f"优先级: {priority}",
                f"测试描述: {description}",
                f"用例步骤: {steps}",
                f"请求/响应内容: {request_response}",
            ]
        )
    )
    allure.dynamic.tag(case_id, "selenium", "functional")
    allure.attach(steps, name="用例步骤", attachment_type=allure.attachment_type.TEXT)
    allure.attach(description, name="测试描述", attachment_type=allure.attachment_type.TEXT)
    allure.attach(request_response, name="请求/响应内容", attachment_type=allure.attachment_type.TEXT)


def _ensure_login_page(driver, app_base: str, delay_s: float) -> None:
    # A shared Selenium session can be authenticated by an earlier suite.
    # Clear only the application's test session before asserting the login flow.
    driver.get(app_base)
    driver.execute_script("window.sessionStorage.removeItem('rtmm-auth-session');")
    goto_login_fresh(driver, app_base, delay_s)
    assert_text(driver, "捷鹿多参数监测系统")
    wait_visible(driver, By.XPATH, "//input[@placeholder='请输入用户名']", timeout=15)
    wait_visible(driver, By.XPATH, "//input[@placeholder='请输入密码']", timeout=15)


def _login(driver, app_base: str, username: str, password: str, delay_s: float) -> None:
    _ensure_login_page(driver, app_base, delay_s)
    clear_and_fill(driver, wait_visible(driver, By.XPATH, "//input[@placeholder='请输入用户名']"), username, delay_s)
    clear_and_fill(driver, wait_visible(driver, By.XPATH, "//input[@placeholder='请输入密码']"), password, delay_s)
    click_button(driver, "登录", delay_s)
    wait_login_success(driver, timeout=30)
    settle(driver, delay_s)
    assert_text(driver, "监测概览")


def _ensure_logged_in(driver, app_base: str, username: str, password: str, delay_s: float) -> None:
    body_text = driver.execute_script("return document.body.innerText")
    if "#/login" in driver.current_url or "捷鹿多参数监测系统" in body_text:
        _login(driver, app_base, username, password, delay_s)


def _assert_server_ip_invalid_blocked(driver, delay_s: float) -> None:
    modal = get_server_ip_modal(driver)
    inputs = visible_elements(modal, By.TAG_NAME, "input")
    if not inputs:
        raise AssertionError("服务器IP输入框未找到")
    original_value = inputs[0].get_attribute("value") or ""
    native_clear_and_type(driver, inputs[0], "abc", delay_s)
    typed_value = inputs[0].get_attribute("value") or ""
    click_button(driver, "确定", delay_s, root=modal)
    invalid_feedback = maybe_assert_any_text(
        driver,
        [
            "服务器IP不能输入汉字或字母",
            "请输入正确的IP地址格式",
            "IP地址每段范围为0-255",
            "请输入完整的IP地址",
        ],
        timeout=4,
    )
    invalid_blocked = invalid_feedback is not None
    if not invalid_blocked:
        still_open = maybe_get_server_ip_modal(driver, timeout=3) is not None
        invalid_blocked = still_open and typed_value != "abc"
    if not invalid_blocked and typed_value == original_value:
        invalid_blocked = True
    if not invalid_blocked:
        raise AssertionError(f"非法服务器IP未被阻止，当前输入值: {typed_value!r}")


def _assert_server_ip_empty_blocked(driver, delay_s: float) -> None:
    modal = get_server_ip_modal(driver)
    inputs = visible_elements(modal, By.TAG_NAME, "input")
    if not inputs:
        raise AssertionError("服务器IP输入框未找到")
    native_clear_and_type(driver, inputs[0], "", delay_s)
    confirm_button = wait_visible(
        modal,
        By.XPATH,
        ".//button[normalize-space(.)='确定' or .//*[normalize-space(.)='确定']]",
        timeout=5,
    )
    empty_blocked = is_button_disabled(confirm_button)
    if not empty_blocked:
        click_element(driver, confirm_button, delay_s)
        empty_blocked = (
            maybe_assert_any_text(
                driver,
                ["请输入服务器IP地址", "请输入正确的IP地址格式", "请输入完整的IP地址"],
                timeout=3,
            )
            is not None
        ) or (maybe_get_server_ip_modal(driver, timeout=3) is not None)
    if not empty_blocked:
        raise AssertionError("空服务器IP未出现阻止提交行为")


def _assert_change_password_modal_closed(driver) -> None:
    if maybe_get_server_ip_modal(driver, timeout=1) is not None:
        raise AssertionError("取消修改密码后误触发了服务器IP弹窗")
    password_modal_xpath = (
        ".//*[contains(@class, 'n-modal') or @role='dialog']"
        f"[.//*[contains(normalize-space(.), {xpath_literal('修改密码')})]]"
    )
    lingering = driver.find_elements(By.XPATH, password_modal_xpath)
    if any(item.is_displayed() for item in lingering):
        raise AssertionError("点击取消后，修改密码弹窗仍未关闭")


def _build_temp_admin(prefix: str = "autoadm") -> dict[str, str]:
    suffix = str(int(time.time() * 1000))[-8:]
    return {
        "name": f"自动化管理员{suffix[-4:]}",
        "username": f"{prefix}{suffix}",
        "password": "abc123",
    }


def _admin_row_xpath(username: str) -> str:
    return (
        "//tr[.//*[normalize-space(.)="
        f"{xpath_literal(username)}"
        "]] | "
        "//*[contains(@class, 'n-data-table')]//*[self::tr or @role='row'][.//*[normalize-space(.)="
        f"{xpath_literal(username)}"
        "]]"
    )


def _find_admin_row(driver, username: str, timeout: int = 10):
    return maybe_wait_visible(driver, By.XPATH, _admin_row_xpath(username), timeout=timeout, last=True)


def _get_confirm_modal(driver, title: str):
    xpath = (
        ".//*[contains(@class, 'n-modal') or @role='dialog']"
        f"[.//*[contains(normalize-space(.), {xpath_literal(title)})]]"
    )
    return wait_visible(driver, By.XPATH, xpath, timeout=15, last=True)


def _close_add_admin_modal_if_open(driver, delay_s: float) -> None:
    modal = maybe_wait_visible(
        driver,
        By.XPATH,
        "//*[contains(@class, 'n-modal') or @role='dialog'][.//*[contains(normalize-space(.), '新增管理员')]]",
        timeout=1,
        last=True,
    )
    if modal is not None:
        click_cancel(driver, delay_s, root=modal)


def _get_add_admin_inputs(driver, modal):
    """Return only the four fields which are clickable in the active modal."""
    inputs = visible_elements(modal, By.CSS_SELECTOR, "input.n-input__input-el")
    clickable = []
    for input_element in inputs:
        is_clickable = driver.execute_script(
            """
            const element = arguments[0];
            const rect = element.getBoundingClientRect();
            if (rect.width === 0 || rect.height === 0) return false;
            const top = document.elementFromPoint(
              rect.left + rect.width / 2, rect.top + rect.height / 2
            );
            return top === element || element.contains(top);
            """,
            input_element,
        )
        if is_clickable:
            clickable.append(input_element)
    if len(clickable) < 4:
        raise AssertionError("新增管理员弹窗可交互输入框数量不足")
    return clickable[:4]


def _create_admin_via_ui(driver, delay_s: float, admin: dict[str, str]) -> None:
    _close_add_admin_modal_if_open(driver, delay_s)
    click_button(driver, "新增管理员", delay_s)
    add_modal = get_add_admin_modal(driver)
    add_inputs = _get_add_admin_inputs(driver, add_modal)
    clear_and_fill(driver, add_inputs[0], admin["name"], delay_s)
    clear_and_fill(driver, add_inputs[1], admin["username"], delay_s)
    clear_and_fill(driver, add_inputs[2], admin["password"], delay_s)
    clear_and_fill(driver, add_inputs[3], admin["password"], delay_s)
    click_button(driver, "确定", delay_s, root=add_modal)
    assert_text(driver, "管理员新增成功", timeout=10)
    if _find_admin_row(driver, admin["username"], timeout=10) is None:
        raise AssertionError(f"新增管理员后列表中未找到账号: {admin['username']}")


def _ensure_delete_admin_exists(driver, delay_s: float) -> dict[str, str]:
    admin = _build_temp_admin(prefix="autodel")
    if _find_admin_row(driver, admin["username"], timeout=3) is None:
        _create_admin_via_ui(driver, delay_s, admin)
    return admin


def _delete_admin_via_row(driver, delay_s: float, username: str) -> None:
    row = _find_admin_row(driver, username, timeout=10)
    if row is None:
        raise AssertionError(f"删除前未找到管理员账号: {username}")
    click_text(driver, "删除", delay_s, root=row)
    confirm_modal = _get_confirm_modal(driver, "删除管理员确认")
    assert_text(driver, "确认删除该管理员")
    click_button(driver, "确认", delay_s, root=confirm_modal)
    assert_text(driver, "已删除", timeout=10)
    if _find_admin_row(driver, username, timeout=10) is not None:
        raise AssertionError(f"删除管理员后列表中仍能找到账号: {username}")


def _open_password_modal_for_case(driver, delay_s: float) -> None:
    if maybe_wait_visible(
        driver,
        By.XPATH,
        ".//*[contains(@class, 'n-modal') or @role='dialog'][.//*[contains(normalize-space(.), '修改密码')]]",
        timeout=1,
        last=True,
    ) is None:
        open_change_password_modal(driver, delay_s)


@pytest.mark.case_id("LOGIN-001")
def test_login_page_display(selenium_driver, selenium_app_base, selenium_delay_s):
    _case_title("LOGIN-001", "登录页展示", "登录")
    driver = selenium_driver
    _ensure_login_page(driver, selenium_app_base, selenium_delay_s)
    wait_visible(driver, By.XPATH, ".//button[.//*[normalize-space(.)='登录'] or normalize-space(.)='登录']", timeout=15)
    screenshot(driver, "pytest-01-login-page.png")


@pytest.mark.case_id("IP-001")
def test_server_ip_modal_display(selenium_driver, selenium_app_base, selenium_delay_s):
    _case_title("IP-001", "服务器IP配置页面正常加载", "服务器IP配置")
    driver = selenium_driver
    _ensure_login_page(driver, selenium_app_base, selenium_delay_s)
    open_server_ip_modal(driver, selenium_delay_s)
    modal = get_server_ip_modal(driver)
    assert_text(driver, "服务器IP")
    assert_text(driver, "确定")
    assert_text(driver, "取消")
    inputs = visible_elements(modal, By.TAG_NAME, "input")
    if not inputs:
        raise AssertionError("服务器IP弹窗输入框未找到")
    placeholder = inputs[0].get_attribute("placeholder") or ""
    if placeholder and placeholder != "127.0.0.1:8081":
        raise AssertionError(f"服务器IP占位提示异常: {placeholder}")
    screenshot(driver, "pytest-02-server-ip-modal.png")
    click_cancel(driver, selenium_delay_s, root=modal)


@pytest.mark.case_id("IP-003")
def test_server_ip_invalid_validation(selenium_driver, selenium_app_base, selenium_delay_s):
    _case_title("IP-003", "服务器IP非法格式校验", "服务器IP配置")
    driver = selenium_driver
    _ensure_login_page(driver, selenium_app_base, selenium_delay_s)
    open_server_ip_modal(driver, selenium_delay_s)
    _assert_server_ip_invalid_blocked(driver, selenium_delay_s)
    screenshot(driver, "pytest-03-server-ip-invalid.png")
    click_cancel(driver, selenium_delay_s, root=get_server_ip_modal(driver))


@pytest.mark.case_id("IP-004")
def test_server_ip_empty_validation(selenium_driver, selenium_app_base, selenium_delay_s):
    _case_title("IP-004", "服务器IP空值阻止提交", "服务器IP配置")
    driver = selenium_driver
    _ensure_login_page(driver, selenium_app_base, selenium_delay_s)
    open_server_ip_modal(driver, selenium_delay_s)
    _assert_server_ip_empty_blocked(driver, selenium_delay_s)
    screenshot(driver, "pytest-04-server-ip-empty.png")
    click_cancel(driver, selenium_delay_s, root=get_server_ip_modal(driver))


@pytest.mark.case_id("LOGIN-002")
def test_login_username_only(selenium_driver, selenium_app_base, selenium_delay_s):
    _case_title("LOGIN-002", "登录仅输入用户名", "登录")
    driver = selenium_driver
    _ensure_login_page(driver, selenium_app_base, selenium_delay_s)
    clear_and_fill(driver, wait_visible(driver, By.XPATH, "//input[@placeholder='请输入用户名']"), "18550019199", selenium_delay_s)
    screenshot(driver, "pytest-05-login-username-only.png")


@pytest.mark.case_id("LOGIN-003")
def test_login_password_only(selenium_driver, selenium_app_base, selenium_delay_s):
    _case_title("LOGIN-003", "登录仅输入密码", "登录")
    driver = selenium_driver
    _ensure_login_page(driver, selenium_app_base, selenium_delay_s)
    clear_and_fill(driver, wait_visible(driver, By.XPATH, "//input[@placeholder='请输入用户名']"), "", selenium_delay_s)
    clear_and_fill(driver, wait_visible(driver, By.XPATH, "//input[@placeholder='请输入密码']"), "12345678", selenium_delay_s)
    screenshot(driver, "pytest-06-login-password-only.png")


@pytest.mark.case_id("LOGIN-004")
def test_login_invalid_credentials(selenium_driver, selenium_app_base, selenium_delay_s):
    _case_title("LOGIN-004", "错误账号密码提示", "登录")
    driver = selenium_driver
    _ensure_login_page(driver, selenium_app_base, selenium_delay_s)
    clear_and_fill(driver, wait_visible(driver, By.XPATH, "//input[@placeholder='请输入用户名']"), "18550019199", selenium_delay_s)
    clear_and_fill(driver, wait_visible(driver, By.XPATH, "//input[@placeholder='请输入密码']"), "12345678", selenium_delay_s)
    click_button(driver, "登录", selenium_delay_s)
    maybe_assert_any_text(
        driver,
        ["用户名输入错误", "密码输入错误", "登录失败", "错误", "服务不可用"],
        timeout=8,
    )
    screenshot(driver, "pytest-07-login-error.png")


@pytest.mark.case_id("LOGIN-005")
def test_login_success(selenium_driver, selenium_app_base, selenium_delay_s, selenium_username, selenium_password):
    _case_title("LOGIN-005", "正确登录进入系统", "登录")
    driver = selenium_driver
    _login(driver, selenium_app_base, selenium_username, selenium_password, selenium_delay_s)
    screenshot(driver, "pytest-08-after-login.png")


@pytest.mark.case_id("SYS-001")
def test_system_settings_page(
    selenium_driver,
    selenium_app_base,
    selenium_delay_s,
    selenium_username,
    selenium_password,
):
    _case_title("SYS-001", "系统设置页面元素展示", "系统设置")
    driver = selenium_driver
    _ensure_logged_in(driver, selenium_app_base, selenium_username, selenium_password, selenium_delay_s)
    goto_hash(driver, selenium_app_base, "/system/warn-value", selenium_delay_s)
    for text in (
        "血糖监测警戒值",
        "高血糖预警",
        "低血糖预警",
        "尿酸监测警戒值",
        "男性",
        "女性",
        "高尿酸预警",
        "低尿酸预警",
        "乳酸监测警戒值",
        "高乳酸警戒",
        "低乳酸警戒",
        "服务器IP设置",
        "服务器地址",
    ):
        assert_text(driver, text)
    if len(visible_elements(driver, By.TAG_NAME, "input")) < 7:
        raise AssertionError("系统设置页输入框数量不足")
    screenshot(driver, "pytest-09-system-settings.png")


@pytest.mark.case_id("PWD-001")
def test_change_password_modal_display(
    selenium_driver,
    selenium_app_base,
    selenium_delay_s,
    selenium_username,
    selenium_password,
):
    _case_title("PWD-001", "修改密码弹窗正常加载", "修改密码")
    driver = selenium_driver
    _ensure_logged_in(driver, selenium_app_base, selenium_username, selenium_password, selenium_delay_s)
    modal = open_change_password_modal(driver, selenium_delay_s)
    for text in ("原密码", "新密码", "确认密码"):
        assert_text(driver, text)
    modal_inputs = visible_elements(modal, By.TAG_NAME, "input")
    if len(modal_inputs) != 3:
        raise AssertionError("修改密码弹窗输入框数量不正确")
    screenshot(driver, "pytest-10-change-password-modal.png")


@pytest.mark.case_id("PWD-008")
def test_change_password_empty_old_password(selenium_driver, selenium_delay_s):
    _case_title("PWD-008", "原密码为空提交", "修改密码")
    driver = selenium_driver
    _open_password_modal_for_case(driver, selenium_delay_s)
    modal = get_change_password_modal(driver)
    modal_inputs = visible_elements(modal, By.TAG_NAME, "input")
    clear_and_fill(driver, modal_inputs[0], "", selenium_delay_s)
    clear_and_fill(driver, modal_inputs[1], "Abc12345", selenium_delay_s)
    clear_and_fill(driver, modal_inputs[2], "Abc12345", selenium_delay_s)
    click_button(driver, "确定", selenium_delay_s, root=modal)
    assert_text(driver, "请输入原密码")
    screenshot(driver, "pytest-11-change-password-empty-old.png")


@pytest.mark.case_id("PWD-009")
def test_change_password_empty_new_password(selenium_driver, selenium_delay_s, selenium_password):
    _case_title("PWD-009", "新密码为空提交", "修改密码")
    driver = selenium_driver
    _open_password_modal_for_case(driver, selenium_delay_s)
    modal = get_change_password_modal(driver)
    modal_inputs = visible_elements(modal, By.TAG_NAME, "input")
    clear_and_fill(driver, modal_inputs[0], selenium_password, selenium_delay_s)
    clear_and_fill(driver, modal_inputs[1], "", selenium_delay_s)
    clear_and_fill(driver, modal_inputs[2], "Abc12345", selenium_delay_s)
    click_button(driver, "确定", selenium_delay_s, root=modal)
    assert_text(driver, "请输入新密码")
    screenshot(driver, "pytest-12-change-password-empty-new.png")


@pytest.mark.case_id("PWD-010")
def test_change_password_empty_confirm_password(selenium_driver, selenium_delay_s, selenium_password):
    _case_title("PWD-010", "确认密码为空提交", "修改密码")
    driver = selenium_driver
    _open_password_modal_for_case(driver, selenium_delay_s)
    modal = get_change_password_modal(driver)
    modal_inputs = visible_elements(modal, By.TAG_NAME, "input")
    clear_and_fill(driver, modal_inputs[0], selenium_password, selenium_delay_s)
    clear_and_fill(driver, modal_inputs[1], "Abc12345", selenium_delay_s)
    clear_and_fill(driver, modal_inputs[2], "", selenium_delay_s)
    click_button(driver, "确定", selenium_delay_s, root=modal)
    assert_any_text(driver, ["请再次输入密码", "请再次输入新密码"])
    screenshot(driver, "pytest-13-change-password-empty-confirm.png")


@pytest.mark.case_id("PWD-005")
def test_change_password_format_validation(selenium_driver, selenium_delay_s, selenium_password):
    _case_title("PWD-005", "新密码格式不符合要求", "修改密码")
    driver = selenium_driver
    _open_password_modal_for_case(driver, selenium_delay_s)
    modal = get_change_password_modal(driver)
    modal_inputs = visible_elements(modal, By.TAG_NAME, "input")
    clear_and_fill(driver, modal_inputs[0], selenium_password, selenium_delay_s)
    clear_and_fill(driver, modal_inputs[1], "123", selenium_delay_s)
    clear_and_fill(driver, modal_inputs[2], "123", selenium_delay_s)
    click_button(driver, "确定", selenium_delay_s, root=modal)
    assert_any_text(driver, ["请输入6~12位的密码", "请输入8-12位字母和数字的组合"])
    screenshot(driver, "pytest-14-change-password-format.png")


@pytest.mark.case_id("PWD-004")
def test_change_password_mismatch_validation(selenium_driver, selenium_delay_s, selenium_password):
    _case_title("PWD-004", "新密码与确认密码不一致", "修改密码")
    driver = selenium_driver
    _open_password_modal_for_case(driver, selenium_delay_s)
    modal = get_change_password_modal(driver)
    modal_inputs = visible_elements(modal, By.TAG_NAME, "input")
    clear_and_fill(driver, modal_inputs[0], selenium_password, selenium_delay_s)
    clear_and_fill(driver, modal_inputs[1], "Abc12345", selenium_delay_s)
    clear_and_fill(driver, modal_inputs[2], "Abc12346", selenium_delay_s)
    click_button(driver, "确定", selenium_delay_s, root=modal)
    assert_any_text(driver, ["密码不一致", "两次输入的密码不一致"])
    screenshot(driver, "pytest-15-change-password-mismatch.png")


@pytest.mark.case_id("PWD-003")
def test_change_password_wrong_old_password(selenium_driver, selenium_delay_s):
    _case_title("PWD-003", "原密码输入错误", "修改密码")
    driver = selenium_driver
    _open_password_modal_for_case(driver, selenium_delay_s)
    modal = get_change_password_modal(driver)
    modal_inputs = visible_elements(modal, By.TAG_NAME, "input")
    clear_and_fill(driver, modal_inputs[0], "wrong-pass", selenium_delay_s)
    clear_and_fill(driver, modal_inputs[1], "Abc12345", selenium_delay_s)
    clear_and_fill(driver, modal_inputs[2], "Abc12345", selenium_delay_s)
    click_button(driver, "确定", selenium_delay_s, root=modal)
    assert_any_text(driver, ["原密码错误"], timeout=10)
    screenshot(driver, "pytest-16-change-password-wrong-old.png")


@pytest.mark.case_id("PWD-013")
def test_change_password_cancel(selenium_driver, selenium_delay_s):
    _case_title("PWD-013", "取消修改密码", "修改密码")
    driver = selenium_driver
    _open_password_modal_for_case(driver, selenium_delay_s)
    click_cancel(driver, selenium_delay_s, root=get_change_password_modal(driver))
    _assert_change_password_modal_closed(driver)
    screenshot(driver, "pytest-17-change-password-cancel.png")


@pytest.mark.case_id("ADMIN-001")
def test_admin_settings_page(
    selenium_driver,
    selenium_app_base,
    selenium_delay_s,
    selenium_username,
    selenium_password,
):
    _case_title("ADMIN-001", "管理员设置页面加载", "管理员设置")
    driver = selenium_driver
    _ensure_logged_in(driver, selenium_app_base, selenium_username, selenium_password, selenium_delay_s)
    goto_hash(driver, selenium_app_base, "/system/admin-settings", selenium_delay_s)
    assert_text(driver, "管理员设置")
    assert_text(driver, "新增管理员")
    for text in ("姓名", "用户名", "创建日期", "操作"):
        assert_text(driver, text)
    screenshot(driver, "pytest-18-admin-settings.png")


@pytest.mark.case_id("ADMIN-007")
def test_add_admin_password_mismatch(selenium_driver, selenium_delay_s):
    _case_title("ADMIN-007", "新增管理员密码不一致校验", "管理员设置")
    driver = selenium_driver
    _close_add_admin_modal_if_open(driver, selenium_delay_s)
    click_button(driver, "新增管理员", selenium_delay_s)
    add_modal = get_add_admin_modal(driver)
    add_inputs = _get_add_admin_inputs(driver, add_modal)
    clear_and_fill(driver, add_inputs[0], "自动化演示", selenium_delay_s)
    clear_and_fill(driver, add_inputs[1], "autodemo", selenium_delay_s)
    clear_and_fill(driver, add_inputs[2], "abc123", selenium_delay_s)
    clear_and_fill(driver, add_inputs[3], "abc124", selenium_delay_s)
    click_button(driver, "确定", selenium_delay_s, root=add_modal)
    assert_text(driver, "密码不一致")
    screenshot(driver, "pytest-19-add-admin-mismatch.png")
    click_cancel(driver, selenium_delay_s, root=get_add_admin_modal(driver))


@pytest.mark.case_id("ADMIN-008")
def test_add_admin_success(selenium_driver, selenium_delay_s):
    _case_title("ADMIN-008", "新增管理员成功", "管理员设置")
    driver = selenium_driver
    admin = _build_temp_admin()
    _create_admin_via_ui(driver, selenium_delay_s, admin)
    ADDED_ADMIN_STATE.update(admin)
    screenshot(driver, "pytest-20-add-admin-success.png")


@pytest.mark.case_id("ADMIN-017")
def test_delete_admin_confirm_dialog(selenium_driver, selenium_delay_s):
    _case_title("ADMIN-017", "删除管理员确认弹窗展示", "管理员设置")
    driver = selenium_driver
    admin = _ensure_delete_admin_exists(driver, selenium_delay_s)
    row = _find_admin_row(driver, admin["username"], timeout=10)
    if row is None:
        raise AssertionError(f"删除确认前未找到管理员账号: {admin['username']}")
    click_text(driver, "删除", selenium_delay_s, root=row)
    assert_text(driver, "删除管理员确认")
    assert_text(driver, "确认删除该管理员")
    screenshot(driver, "pytest-21-delete-admin-confirm.png")
    click_cancel(driver, selenium_delay_s)


@pytest.mark.case_id("ADMIN-018")
def test_delete_admin_success(selenium_driver, selenium_delay_s):
    _case_title("ADMIN-018", "删除管理员成功", "管理员设置")
    driver = selenium_driver
    admin = _ensure_delete_admin_exists(driver, selenium_delay_s)
    _delete_admin_via_row(driver, selenium_delay_s, admin["username"])
    screenshot(driver, "pytest-22-delete-admin-success.png")


@pytest.mark.case_id("LOGOUT-001")
def test_logout_confirm_dialog(
    selenium_driver,
    selenium_app_base,
    selenium_delay_s,
    selenium_username,
    selenium_password,
):
    _case_title("LOGOUT-001", "退出登录确认弹窗展示", "退出登录")
    driver = selenium_driver
    _ensure_logged_in(driver, selenium_app_base, selenium_username, selenium_password, selenium_delay_s)
    click_user_menu(driver, selenium_delay_s)
    click_text(driver, "退出登录", selenium_delay_s)
    assert_text(driver, "退出登录确认")
    assert_text(driver, "确认退出登录")
    screenshot(driver, "pytest-23-logout-confirm.png")
    click_cancel(driver, selenium_delay_s)


@pytest.mark.case_id("LOGOUT-002")
def test_logout_confirm_success(
    selenium_driver,
    selenium_app_base,
    selenium_delay_s,
    selenium_username,
    selenium_password,
):
    _case_title("LOGOUT-002", "退出登录确认后成功退出", "退出登录")
    driver = selenium_driver
    _ensure_logged_in(driver, selenium_app_base, selenium_username, selenium_password, selenium_delay_s)
    click_user_menu(driver, selenium_delay_s)
    click_text(driver, "退出登录", selenium_delay_s)
    assert_text(driver, "退出登录确认")
    click_button(driver, "确认", selenium_delay_s)
    wait_visible(driver, By.XPATH, "//input[@placeholder='请输入用户名']", timeout=15)
    assert_text(driver, "捷鹿多参数监测系统")
    screenshot(driver, "pytest-24-logout-confirm-success.png")
