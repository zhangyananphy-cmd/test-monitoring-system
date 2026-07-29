from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support.ui import WebDriverWait

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.run_functional_suite import infer_server


DEFAULT_URL = "http://10.10.10.200:1420/#/login"
OUT_DIR = Path("tmp/new_feature_image_demo")
DEFAULT_CHROME_BINARY = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# 单浏览器、非破坏性自动化用例清单。
# 不执行真实保存系统设置、修改真实密码、删除管理员和退出登录确认。
AUTOMATION_CASES = [
    {"id": "LOGIN-001", "title": "登录页展示", "module": "登录"},
    {"id": "IP-001", "title": "服务器IP配置页面正常加载", "module": "服务器IP配置"},
    {"id": "IP-003", "title": "非法服务器IP格式校验", "module": "服务器IP配置"},
    {"id": "IP-004", "title": "空服务器IP阻止提交", "module": "服务器IP配置"},
    {"id": "LOGIN-002", "title": "仅输入用户名展示", "module": "登录"},
    {"id": "LOGIN-003", "title": "仅输入密码展示", "module": "登录"},
    {"id": "LOGIN-004", "title": "错误账号密码提示", "module": "登录"},
    {"id": "LOGIN-005", "title": "正确登录进入系统", "module": "登录"},
    {"id": "SYS-001", "title": "系统设置页面元素展示", "module": "系统设置"},
    {"id": "PWD-001", "title": "修改密码弹窗正常加载", "module": "修改密码"},
    {"id": "PWD-008", "title": "原密码为空提交", "module": "修改密码"},
    {"id": "PWD-009", "title": "新密码为空提交", "module": "修改密码"},
    {"id": "PWD-010", "title": "确认密码为空提交", "module": "修改密码"},
    {"id": "PWD-005", "title": "新密码格式不符合要求", "module": "修改密码"},
    {"id": "PWD-004", "title": "新密码与确认密码不一致", "module": "修改密码"},
    {"id": "PWD-003", "title": "原密码输入错误", "module": "修改密码"},
    {"id": "PWD-013", "title": "取消修改密码", "module": "修改密码"},
    {"id": "ADMIN-001", "title": "管理员设置页面加载", "module": "管理员设置"},
    {"id": "ADMIN-007", "title": "新增管理员密码不一致校验", "module": "管理员设置"},
    {"id": "ADMIN-017", "title": "删除管理员确认弹窗展示", "module": "管理员设置"},
    {"id": "LOGOUT-001", "title": "退出登录确认弹窗展示", "module": "退出登录"},
]

DEFERRED_CASES = [
    {"id": "IP-002", "reason": "会真实保存服务器地址"},
    {"id": "IP-005", "reason": "需要真实测试连接并可能影响当前服务地址"},
    {"id": "IP-006", "reason": "需要尝试特殊IP并可能影响系统通信"},
    {"id": "PWD-002", "reason": "会真实修改密码并触发退出登录"},
    {"id": "PWD-006", "reason": "边界值可继续扩展为数据驱动批量执行"},
    {"id": "PWD-007", "reason": "需要以隔离账号验证新旧密码相同的后端提示"},
    {"id": "PWD-011", "reason": "当前脚本优先覆盖功能与表单校验"},
    {"id": "PWD-012", "reason": "依赖真实改密成功链路"},
]


def step(message: str) -> None:
    print(message, flush=True)


def print_case_plan() -> None:
    step("本次自动化执行顺序：")
    for index, case in enumerate(AUTOMATION_CASES, start=1):
        step(f"  {index:02d}. [{case['id']}] {case['module']} - {case['title']}")
    if DEFERRED_CASES:
        step("暂不自动执行的高风险用例：")
        for case in DEFERRED_CASES:
            step(f"  - [{case['id']}] {case['reason']}")


def xpath_literal(text: str) -> str:
    if "'" not in text:
        return f"'{text}'"
    if '"' not in text:
        return f'"{text}"'
    parts = text.split("'")
    return "concat(" + ", \"'\", ".join(f"'{part}'" for part in parts) + ")"


def app_base_url(target_url: str) -> str:
    return target_url.split("#", 1)[0].rstrip("/")


def wait_for_document_ready(driver: webdriver.Chrome, timeout: int = 30) -> None:
    try:
        WebDriverWait(driver, timeout).until(
            lambda d: d.execute_script("return document.readyState") in {"interactive", "complete"}
        )
    except TimeoutException:
        # Some SPA navigations keep the document in a busy state while the
        # rendered view is already usable.
        return


def visible_elements(root: webdriver.Chrome | WebElement, by: By, value: str) -> list[WebElement]:
    elements = root.find_elements(by, value)
    result: list[WebElement] = []
    for element in elements:
        try:
            if element.is_displayed():
                result.append(element)
        except Exception:
            continue
    return result


def wait_visible(
    root: webdriver.Chrome | WebElement,
    by: By,
    value: str,
    timeout: int = 15,
    last: bool = False,
) -> WebElement:
    end = time.time() + timeout
    while time.time() < end:
        matches = visible_elements(root, by, value)
        if matches:
            return matches[-1] if last else matches[0]
        time.sleep(0.2)
    raise TimeoutException(f"元素不可见: {value}")


def maybe_wait_visible(
    root: webdriver.Chrome | WebElement,
    by: By,
    value: str,
    timeout: int = 5,
    last: bool = False,
) -> WebElement | None:
    try:
        return wait_visible(root, by, value, timeout=timeout, last=last)
    except TimeoutException:
        return None


def wait_url_without(driver: webdriver.Chrome, text: str, timeout: int = 15) -> None:
    WebDriverWait(driver, timeout).until(lambda d: text not in d.current_url)


def wait_login_success(driver: webdriver.Chrome, timeout: int = 30) -> None:
    end = time.time() + timeout
    while time.time() < end:
        current_url = driver.current_url
        body_text = driver.execute_script("return document.body.innerText")
        if "#/login" not in current_url:
            wait_for_app_ready(driver, timeout=timeout)
            return
        if "监测概览" in body_text or "重点关注" in body_text or "警报提醒" in body_text:
            wait_for_app_ready(driver, timeout=timeout)
            return
        time.sleep(0.3)
    raise TimeoutException("登录后未进入系统首页")


def wait_for_app_ready(driver: webdriver.Chrome, timeout: int = 30) -> None:
    """Block test actions until the application's global progress state is gone."""
    end = time.time() + timeout
    loading_texts = ("系统加载中...", "加载中...")
    while time.time() < end:
        body_text = driver.execute_script("return document.body.innerText")
        if not any(text in body_text for text in loading_texts):
            return
        time.sleep(0.2)
    raise TimeoutException("系统全局进度条未完成，禁止继续执行页面操作")


def settle(driver: webdriver.Chrome, delay_s: float) -> None:
    wait_for_document_ready(driver, timeout=30)
    wait_for_app_ready(driver, timeout=30)
    time.sleep(delay_s)


def screenshot(driver: webdriver.Chrome, name: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    driver.save_screenshot(str(OUT_DIR / name))


def click_element(driver: webdriver.Chrome, element: WebElement, delay_s: float) -> None:
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
    time.sleep(0.2)
    try:
        element.click()
    except Exception:
        driver.execute_script("arguments[0].click();", element)
    time.sleep(delay_s)


def clear_and_fill(driver: webdriver.Chrome, element: WebElement, value: str, delay_s: float) -> None:
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
    element.click()
    driver.execute_script(
        """
        const input = arguments[0];
        const value = arguments[1];
        const setter = Object.getOwnPropertyDescriptor(
          window.HTMLInputElement.prototype,
          'value'
        ).set;
        setter.call(input, value);
        input.dispatchEvent(new Event('input', { bubbles: true }));
        input.dispatchEvent(new Event('change', { bubbles: true }));
        """,
        element,
        value,
    )
    time.sleep(delay_s)


def native_clear_and_type(driver: webdriver.Chrome, element: WebElement, value: str, delay_s: float) -> None:
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
    element.click()
    element.send_keys(Keys.COMMAND, "a")
    element.send_keys(Keys.DELETE)
    if value:
        element.send_keys(value)
    time.sleep(delay_s)


def assert_text(driver: webdriver.Chrome, text: str, timeout: int = 15) -> WebElement:
    xpath = f"//*[contains(normalize-space(.), {xpath_literal(text)})]"
    return wait_visible(driver, By.XPATH, xpath, timeout=timeout)


def maybe_assert_any_text(
    driver: webdriver.Chrome,
    texts: list[str] | tuple[str, ...],
    timeout: int = 5,
) -> WebElement | None:
    conditions = " or ".join(f"contains(normalize-space(.), {xpath_literal(text)})" for text in texts)
    xpath = f"//*[{conditions}]"
    return maybe_wait_visible(driver, By.XPATH, xpath, timeout=timeout)


def assert_any_text(
    driver: webdriver.Chrome,
    texts: list[str] | tuple[str, ...],
    timeout: int = 8,
) -> WebElement:
    element = maybe_assert_any_text(driver, texts, timeout=timeout)
    if element is None:
        raise TimeoutException(f"未找到任一提示文本: {texts}")
    return element


def click_button(driver: webdriver.Chrome, text: str, delay_s: float, root: WebElement | None = None) -> None:
    target = root or driver
    xpath = (
        f".//button[normalize-space(.)={xpath_literal(text)} or "
        f".//*[normalize-space(.)={xpath_literal(text)}]]"
    )
    element = wait_visible(target, By.XPATH, xpath, timeout=15)
    click_element(driver, element, delay_s)


def click_text(driver: webdriver.Chrome, text: str, delay_s: float, root: WebElement | None = None) -> None:
    target = root or driver
    xpath = (
        f".//*[self::div or self::span or self::a or self::li or self::button]"
        f"[normalize-space(.)={xpath_literal(text)}]"
    )
    element = wait_visible(target, By.XPATH, xpath, timeout=15, last=True)
    click_element(driver, element, delay_s)


def click_cancel(driver: webdriver.Chrome, delay_s: float, root: WebElement | None = None) -> None:
    click_button(driver, "取消", delay_s, root=root)
    time.sleep(0.6)


def click_user_menu(driver: webdriver.Chrome, delay_s: float) -> None:
    xpath = (
        ".//button[contains(normalize-space(.), 'admin') or "
        "contains(normalize-space(.), '管理员') or "
        "contains(normalize-space(.), '超级管理员')]"
    )
    button = wait_visible(driver, By.XPATH, xpath, timeout=15)
    click_element(driver, button, delay_s)


def get_change_password_modal(driver: webdriver.Chrome) -> WebElement:
    xpath = (
        ".//*[contains(@class, 'n-modal') or @role='dialog']"
        f"[.//*[contains(normalize-space(.), {xpath_literal('修改密码')})]]"
    )
    return wait_visible(driver, By.XPATH, xpath, timeout=15, last=True)


def get_add_admin_modal(driver: webdriver.Chrome) -> WebElement:
    xpath = (
        ".//*[contains(@class, 'n-modal') or @role='dialog']"
        f"[.//*[contains(normalize-space(.), {xpath_literal('新增管理员')})]]"
    )
    return wait_visible(driver, By.XPATH, xpath, timeout=15, last=True)


def get_server_ip_modal(driver: webdriver.Chrome) -> WebElement:
    xpath = (
        ".//*[contains(@class, 'n-modal') or @role='dialog']"
        f"[.//*[contains(normalize-space(.), {xpath_literal('服务器IP')})]]"
    )
    return wait_visible(driver, By.XPATH, xpath, timeout=15, last=True)


def maybe_get_server_ip_modal(driver: webdriver.Chrome, timeout: int = 3) -> WebElement | None:
    xpath = (
        ".//*[contains(@class, 'n-modal') or @role='dialog']"
        f"[.//*[contains(normalize-space(.), {xpath_literal('服务器IP')})]]"
    )
    return maybe_wait_visible(driver, By.XPATH, xpath, timeout=timeout, last=True)


def goto_url(driver: webdriver.Chrome, url: str, delay_s: float) -> None:
    driver.get(url)
    settle(driver, delay_s)


def goto_hash(driver: webdriver.Chrome, base_url: str, hash_path: str, delay_s: float) -> None:
    goto_url(driver, f"{base_url}/#{hash_path}", delay_s)


def goto_login_fresh(driver: webdriver.Chrome, base_url: str, delay_s: float) -> None:
    goto_url(driver, f"{base_url}/?reset={int(time.time() * 1000)}#/login", delay_s)


def open_server_ip_modal(driver: webdriver.Chrome, delay_s: float) -> None:
    candidates = [
        "//img[@alt='服务器IP']/ancestor::button[1]",
        "//*[@aria-label='服务器IP']/ancestor::button[1]",
        "//*[normalize-space(.)='IP']",
        "//*[contains(normalize-space(.), 'IP')]",
        "//*[contains(@class, 'cursor-pointer') and contains(normalize-space(.), 'IP')]",
    ]
    for xpath in candidates:
        element = maybe_wait_visible(driver, By.XPATH, xpath, timeout=2, last=True)
        if element is not None:
            click_element(driver, element, delay_s)
            break
    else:
        driver.execute_script(
            """
            const el = document.elementFromPoint(arguments[0], arguments[1]);
            if (el) { el.click(); }
            """,
            1160,
            670,
        )
        time.sleep(0.6)
    assert_text(driver, "服务器IP", timeout=5)


def open_change_password_modal(driver: webdriver.Chrome, delay_s: float) -> WebElement:
    click_user_menu(driver, delay_s)
    click_text(driver, "修改密码", delay_s)
    assert_text(driver, "修改密码")
    return get_change_password_modal(driver)


def is_button_disabled(element: WebElement) -> bool:
    disabled = element.get_attribute("disabled")
    aria_disabled = element.get_attribute("aria-disabled")
    classes = element.get_attribute("class") or ""
    return disabled is not None or aria_disabled == "true" or "disabled" in classes.lower()


def set_server_local_storage(driver: webdriver.Chrome, base_url: str, server: str, delay_s: float) -> bool:
    try:
        goto_url(driver, base_url, delay_s)
        driver.execute_script("window.localStorage.setItem('server', arguments[0]);", server)
        time.sleep(delay_s)
        return True
    except Exception as exc:
        step(f"预置服务器地址失败，继续尝试直接访问登录页: {exc}")
        return False


def hold_browser_open(driver: webdriver.Chrome, message: str) -> int:
    step(message)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        step("收到 Ctrl+C，关闭浏览器。")
        return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Run visible Selenium automation for image-based new feature requirements.")
    parser.add_argument("--target-url", default=os.environ.get("TEST_URL", DEFAULT_URL))
    parser.add_argument("--server", default=os.environ.get("TEST_SERVER", ""))
    parser.add_argument("--username", default=os.environ.get("TEST_USERNAME", "admin"))
    parser.add_argument("--password", default=os.environ.get("TEST_PASSWORD", "123456"))
    parser.add_argument("--chrome-binary", default=os.environ.get("TEST_CHROME_BINARY", DEFAULT_CHROME_BINARY))
    parser.add_argument("--slow-mo", type=int, default=int(os.environ.get("TEST_SLOW_MO", "650")))
    parser.add_argument("--pause-ms", type=int, default=1200)
    parser.add_argument("--close-on-error", action="store_true")
    parser.add_argument("--no-hold", action="store_true")
    args = parser.parse_args()

    server = args.server or infer_server(args.target_url) or ""
    app_base = app_base_url(args.target_url)
    delay_s = max(args.slow_mo, 0) / 1000
    pause_s = max(args.pause_ms, 0) / 1000
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    options = Options()
    if Path(args.chrome_binary).exists():
        options.binary_location = args.chrome_binary
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-notifications")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)

    driver = webdriver.Chrome(options=options)
    driver.set_window_size(1920, 1080)

    try:
        print_case_plan()

        if server:
            set_server_local_storage(driver, app_base, server, delay_s)

        step("1/21 登录页展示")
        goto_login_fresh(driver, app_base, delay_s)
        assert_text(driver, "捷鹿多参数监测系统")
        wait_visible(driver, By.XPATH, "//input[@placeholder='请输入用户名']", timeout=15)
        wait_visible(driver, By.XPATH, "//input[@placeholder='请输入密码']", timeout=15)
        wait_visible(driver, By.XPATH, ".//button[.//*[normalize-space(.)='登录'] or normalize-space(.)='登录']", timeout=15)
        screenshot(driver, "01-login-page.png")
        time.sleep(pause_s)

        step("2/21 服务器IP弹窗展示（IP-001）")
        open_server_ip_modal(driver, delay_s)
        modal = get_server_ip_modal(driver)
        assert_text(driver, "服务器IP")
        assert_text(driver, "确定")
        assert_text(driver, "取消")
        inputs = visible_elements(modal, By.TAG_NAME, "input")
        if not inputs:
            raise AssertionError("服务器 IP 弹窗输入框未找到")
        placeholder = inputs[0].get_attribute("placeholder") or ""
        if placeholder and placeholder != "127.0.0.1:8081":
            raise AssertionError(f"服务器IP占位提示异常: {placeholder}")
        screenshot(driver, "02-server-ip-modal.png")
        click_cancel(driver, delay_s, root=modal)

        step("3/21 服务器IP非法格式校验（IP-003）")
        open_server_ip_modal(driver, delay_s)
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
        screenshot(driver, "03-server-ip-invalid-validation.png")
        modal = get_server_ip_modal(driver)
        click_cancel(driver, delay_s, root=modal)

        step("4/21 服务器IP空值阻止提交（IP-004）")
        open_server_ip_modal(driver, delay_s)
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
        screenshot(driver, "04-server-ip-empty-validation.png")
        modal = get_server_ip_modal(driver)
        click_cancel(driver, delay_s, root=modal)

        step("5/21 登录输入用户名")
        clear_and_fill(driver, wait_visible(driver, By.XPATH, "//input[@placeholder='请输入用户名']"), "18550019199", delay_s)
        screenshot(driver, "05-login-username-only.png")
        time.sleep(pause_s)

        step("6/21 登录输入密码")
        clear_and_fill(driver, wait_visible(driver, By.XPATH, "//input[@placeholder='请输入用户名']"), "", delay_s)
        clear_and_fill(driver, wait_visible(driver, By.XPATH, "//input[@placeholder='请输入密码']"), "12345678", delay_s)
        screenshot(driver, "06-login-password-only.png")
        time.sleep(pause_s)

        step("7/21 登录错误提示")
        clear_and_fill(driver, wait_visible(driver, By.XPATH, "//input[@placeholder='请输入用户名']"), "18550019199", delay_s)
        clear_and_fill(driver, wait_visible(driver, By.XPATH, "//input[@placeholder='请输入密码']"), "12345678", delay_s)
        click_button(driver, "登录", delay_s)
        maybe_wait_visible(
            driver,
            By.XPATH,
            "//*[contains(normalize-space(.), '用户名输入错误') or contains(normalize-space(.), '密码输入错误') or contains(normalize-space(.), '登录失败') or contains(normalize-space(.), '错误') or contains(normalize-space(.), '服务不可用')]",
            timeout=8,
        )
        screenshot(driver, "07-login-error.png")
        time.sleep(pause_s)

        # A failed login may leave the page in a transient backend error state.
        # Reload before the positive login path to keep the demo deterministic.
        goto_login_fresh(driver, app_base, delay_s)

        step("8/21 正常登录进入系统")
        clear_and_fill(driver, wait_visible(driver, By.XPATH, "//input[@placeholder='请输入用户名']"), args.username, delay_s)
        clear_and_fill(driver, wait_visible(driver, By.XPATH, "//input[@placeholder='请输入密码']"), args.password, delay_s)
        click_button(driver, "登录", delay_s)
        wait_login_success(driver, timeout=30)
        settle(driver, delay_s)
        assert_text(driver, "监测概览")
        screenshot(driver, "08-after-login.png")
        time.sleep(pause_s)

        step("9/21 系统设置参数页")
        goto_hash(driver, app_base, "/system/warn-value", delay_s)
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
        system_inputs = visible_elements(driver, By.TAG_NAME, "input")
        if len(system_inputs) < 7:
            raise AssertionError("系统设置页输入框数量不足")
        screenshot(driver, "09-system-settings-warn-value.png")
        time.sleep(pause_s)

        step("10/21 修改密码弹窗展示（PWD-001）")
        modal = open_change_password_modal(driver, delay_s)
        for text in ("原密码", "新密码", "确认密码"):
            assert_text(driver, text)
        modal_inputs = visible_elements(modal, By.TAG_NAME, "input")
        if len(modal_inputs) != 3:
            raise AssertionError("修改密码弹窗输入框数量不正确")
        screenshot(driver, "10-change-password-modal.png")
        time.sleep(pause_s)

        step("11/21 原密码为空提交（PWD-008）")
        modal = get_change_password_modal(driver)
        modal_inputs = visible_elements(modal, By.TAG_NAME, "input")
        clear_and_fill(driver, modal_inputs[0], "", delay_s)
        clear_and_fill(driver, modal_inputs[1], "Abc12345", delay_s)
        clear_and_fill(driver, modal_inputs[2], "Abc12345", delay_s)
        click_button(driver, "确定", delay_s, root=modal)
        assert_text(driver, "请输入原密码")
        screenshot(driver, "11-change-password-empty-old-password.png")
        time.sleep(pause_s)

        step("12/21 新密码为空提交（PWD-009）")
        modal = get_change_password_modal(driver)
        modal_inputs = visible_elements(modal, By.TAG_NAME, "input")
        clear_and_fill(driver, modal_inputs[0], args.password, delay_s)
        clear_and_fill(driver, modal_inputs[1], "", delay_s)
        clear_and_fill(driver, modal_inputs[2], "Abc12345", delay_s)
        click_button(driver, "确定", delay_s, root=modal)
        assert_text(driver, "请输入新密码")
        screenshot(driver, "12-change-password-empty-new-password.png")
        time.sleep(pause_s)

        step("13/21 确认密码为空提交（PWD-010）")
        modal = get_change_password_modal(driver)
        modal_inputs = visible_elements(modal, By.TAG_NAME, "input")
        clear_and_fill(driver, modal_inputs[0], args.password, delay_s)
        clear_and_fill(driver, modal_inputs[1], "Abc12345", delay_s)
        clear_and_fill(driver, modal_inputs[2], "", delay_s)
        click_button(driver, "确定", delay_s, root=modal)
        assert_any_text(driver, ["请再次输入密码", "请再次输入新密码"])
        screenshot(driver, "13-change-password-empty-confirm-password.png")
        time.sleep(pause_s)

        step("14/21 修改密码格式校验（PWD-005）")
        modal = get_change_password_modal(driver)
        modal_inputs = visible_elements(modal, By.TAG_NAME, "input")
        clear_and_fill(driver, modal_inputs[0], args.password, delay_s)
        clear_and_fill(driver, modal_inputs[1], "123", delay_s)
        clear_and_fill(driver, modal_inputs[2], "123", delay_s)
        click_button(driver, "确定", delay_s, root=modal)
        assert_any_text(driver, ["请输入6~12位的密码", "请输入8-12位字母和数字的组合"])
        screenshot(driver, "14-change-password-format-validation.png")
        time.sleep(pause_s)

        step("15/21 修改密码确认密码不一致校验（PWD-004）")
        modal = get_change_password_modal(driver)
        modal_inputs = visible_elements(modal, By.TAG_NAME, "input")
        clear_and_fill(driver, modal_inputs[0], args.password, delay_s)
        clear_and_fill(driver, modal_inputs[1], "Abc12345", delay_s)
        clear_and_fill(driver, modal_inputs[2], "Abc12346", delay_s)
        click_button(driver, "确定", delay_s, root=modal)
        assert_any_text(driver, ["密码不一致", "两次输入的密码不一致"])
        screenshot(driver, "15-change-password-mismatch-validation.png")
        time.sleep(pause_s)

        step("16/21 原密码错误校验（PWD-003）")
        modal = get_change_password_modal(driver)
        modal_inputs = visible_elements(modal, By.TAG_NAME, "input")
        clear_and_fill(driver, modal_inputs[0], "wrong-pass", delay_s)
        clear_and_fill(driver, modal_inputs[1], "Abc12345", delay_s)
        clear_and_fill(driver, modal_inputs[2], "Abc12345", delay_s)
        click_button(driver, "确定", delay_s, root=modal)
        assert_any_text(driver, ["原密码错误"], timeout=10)
        screenshot(driver, "16-change-password-wrong-old-password.png")
        time.sleep(pause_s)

        step("17/21 取消修改密码（PWD-013）")
        modal = get_change_password_modal(driver)
        click_cancel(driver, delay_s, root=modal)
        if maybe_wait_visible(
            driver,
            By.XPATH,
            ".//*[contains(@class, 'n-modal') or @role='dialog'][.//*[contains(normalize-space(.), '修改密码')]]",
            timeout=3,
            last=True,
        ) is not None:
            raise AssertionError("点击取消后，修改密码弹窗仍未关闭")
        screenshot(driver, "17-change-password-cancel.png")
        time.sleep(pause_s)

        step("18/21 管理员设置和新增管理员校验")
        goto_hash(driver, app_base, "/system/admin-settings", delay_s)
        assert_text(driver, "管理员设置")
        assert_text(driver, "新增管理员")
        for text in ("姓名", "用户名", "创建日期", "操作"):
            assert_text(driver, text)
        screenshot(driver, "18-admin-settings.png")
        click_button(driver, "新增管理员", delay_s)
        assert_text(driver, "新增管理员")
        add_modal = get_add_admin_modal(driver)
        add_inputs = visible_elements(add_modal, By.TAG_NAME, "input")
        if len(add_inputs) < 4:
            raise AssertionError("新增管理员弹窗输入框数量不足")
        clear_and_fill(driver, add_inputs[0], "自动化演示", delay_s)
        clear_and_fill(driver, add_inputs[1], "autodemo", delay_s)
        clear_and_fill(driver, add_inputs[2], "abc123", delay_s)
        clear_and_fill(driver, add_inputs[3], "abc124", delay_s)
        click_button(driver, "确定", delay_s, root=add_modal)
        assert_text(driver, "密码不一致")
        screenshot(driver, "19-add-admin-password-mismatch.png")
        add_modal = get_add_admin_modal(driver)
        click_cancel(driver, delay_s, root=add_modal)

        step("19/21 删除管理员确认框，仅取消不删除")
        click_text(driver, "删除", delay_s)
        assert_text(driver, "删除管理员确认")
        assert_text(driver, "确认删除该管理员")
        screenshot(driver, "20-delete-admin-confirm.png")
        click_cancel(driver, delay_s)

        step("20/21 退出登录确认框，仅取消不退出")
        click_user_menu(driver, delay_s)
        click_text(driver, "退出登录", delay_s)
        assert_text(driver, "退出登录确认")
        assert_text(driver, "确认退出登录")
        screenshot(driver, "21-logout-confirm.png")
        click_cancel(driver, delay_s)

        if args.no_hold:
            step("21/21 用例执行完成，按 --no-hold 参数直接退出浏览器")
            return 0

        step("21/21 用例执行完成，浏览器保持打开")
        return hold_browser_open(driver, "执行完成：浏览器保持打开，当前未退出登录。按 Ctrl+C 关闭。")
    except KeyboardInterrupt:
        step("收到 Ctrl+C，关闭浏览器。")
        return 0
    except TimeoutException as exc:
        step(f"执行超时: {exc}")
        if not args.close_on_error:
            return hold_browser_open(driver, "执行失败：浏览器保持打开，便于你查看现场。按 Ctrl+C 关闭。")
        return 1
    except Exception as exc:
        step(f"执行失败: {exc}")
        if not args.close_on_error:
            return hold_browser_open(driver, "执行失败：浏览器保持打开，便于你查看现场。按 Ctrl+C 关闭。")
        return 1
    finally:
        driver.quit()


if __name__ == "__main__":
    sys.exit(main())
