from pathlib import Path
import json
import os
import re
import sys
import time
from typing import Any, Optional
from urllib.parse import urlparse

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import expect, sync_playwright


DEFAULT_URL = "http://10.10.10.200:1420/#/login"
OUT_DIR = Path("tmp/functional_suite")


def infer_server(target_url: str) -> Optional[str]:
    parsed = urlparse(target_url)
    if not parsed.hostname:
        return None
    return f"{parsed.hostname}:8081"


def write_report(report: dict[str, Any]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def log_case(report: dict[str, Any], case_id: str, status: str, detail: str = "") -> None:
    entry = {"case_id": case_id, "status": status}
    if detail:
        entry["detail"] = detail
    report["cases"].append(entry)


def login_page_assertions(page, report: dict[str, Any]) -> None:
    expect(page).to_have_title("捷鹿多参数监测系统")
    expect(page.get_by_text("捷鹿多参数监测系统")).to_be_visible()
    expect(page.get_by_placeholder("请输入用户名")).to_be_visible()
    expect(page.get_by_placeholder("请输入密码")).to_be_visible()
    expect(page.get_by_role("button", name="登录")).to_be_visible()
    expect(page.locator("input[type=password]")).to_be_visible()
    expect(page.get_by_role("button", name="登录")).to_be_disabled()
    log_case(report, "LOGIN-001", "passed", "login UI visible")
    log_case(report, "LOGIN-003", "passed", "username input visible and editable")
    log_case(report, "LOGIN-004", "passed", "password input masked")


def login(page, username: str, password: str, report: dict[str, Any]) -> None:
    page.get_by_placeholder("请输入用户名").fill(username)
    page.get_by_placeholder("请输入密码").fill(password)
    expect(page.get_by_role("button", name="登录")).to_be_enabled()
    page.get_by_role("button", name="登录").click()
    try:
        page.wait_for_url(lambda url: "#/login" not in url, timeout=15000)
    except PlaywrightTimeoutError as exc:
        raise AssertionError("login did not leave the login page") from exc
    page.wait_for_load_state("networkidle", timeout=30000)
    log_case(report, "LOGIN-002", "passed", "login succeeded")

    session = page.evaluate("() => sessionStorage.getItem('rtmm-auth-session')")
    if not session:
        raise AssertionError("sessionStorage rtmm-auth-session missing after login")
    log_case(report, "LOGIN-013", "passed", "session token persisted")

    expect(page.get_by_text(username)).to_be_visible()


def wait_for_overview_page(page, heading: str, timeout_ms: int = 30000) -> dict[str, Any]:
    deadline = time.monotonic() + timeout_ms / 1000
    last_body = ""
    while time.monotonic() < deadline:
        body_text = page.locator("body").inner_text()
        last_body = body_text
        if "系统加载中..." not in body_text and "加载中..." not in body_text:
            return {
                "body": body_text,
                "count": extract_total_count(body_text),
                "heading": heading,
            }
        page.wait_for_timeout(1000)
    raise AssertionError(f"{heading} page did not finish loading: {last_body[:500]}")


def extract_total_count(text: str) -> Optional[int]:
    match = re.search(r"共\s*(\d+)\s*条", text)
    if not match:
        return None
    return int(match.group(1))


def assert_focus_listing_page(page, report: dict[str, Any]) -> None:
    expect(page.get_by_placeholder("请输入姓名/床号")).to_be_visible()
    expect(page.get_by_text("选择病区", exact=True)).to_be_visible()
    expect(page.get_by_role("button", name="床位号")).to_be_visible()

    state = wait_for_overview_page(page, "重点关注")
    if "重点关注" not in state["body"]:
        raise AssertionError("focus page heading missing")
    total = state["count"]
    if total is None:
        raise AssertionError("focus page total count missing")
    if total <= 0:
        raise AssertionError("focus page total count is not positive")
    if page.locator("text=GLU").count() == 0:
        raise AssertionError("focus page cards not rendered")
    if page.locator("text=UA").count() == 0:
        raise AssertionError("focus page cards not rendered")
    if page.locator("text=LAC").count() == 0:
        raise AssertionError("focus page cards not rendered")
    log_case(report, "HP-014", "passed", f"focus cards rendered, total={total}")


def assert_focus_page(page, report: dict[str, Any]) -> None:
    assert_focus_listing_page(page, report)
    open_first_focus_card(page, report)


def assert_all_patients_page(page, report: dict[str, Any]) -> None:
    expect(page.get_by_placeholder("请输入姓名/床号")).to_be_visible()
    expect(page.get_by_text("选择病区", exact=True)).to_be_visible()
    expect(page.get_by_role("button", name="床位号")).to_be_visible()

    state = wait_for_overview_page(page, "全部患者")
    if "全部患者" not in state["body"]:
        raise AssertionError("all patients page heading missing")
    total = state["count"]
    if total is None:
        raise AssertionError("all patients page total count missing")
    if total <= 0:
        raise AssertionError("all patients page total count is not positive")
    if page.locator("text=GLU").count() == 0:
        raise AssertionError("all patients cards not rendered")
    log_case(report, "HP-001", "passed", f"all patient cards rendered, total={total}")


def open_first_focus_card(page, report: dict[str, Any]) -> str:
    if page.locator("text=GLU").count() == 0:
        raise AssertionError("no focus patient card found")
    page.get_by_text("GLU").first.click()
    page.wait_for_url(lambda url: "#/monitor/" in url, timeout=15000)
    if not re.search(r"#/monitor/\d+", page.url):
        raise AssertionError(f"unexpected monitor url: {page.url}")
    log_case(report, "HP-017", "passed", f"card opened {page.url}")
    return page.url


def assert_monitor_detail_page(page, report: dict[str, Any]) -> None:
    body = page.locator("body").inner_text()
    required_texts = ("体征监测", "实时体征", "血糖", "尿酸", "乳酸", "GLU", "UA", "LAC")
    missing = [text for text in required_texts if text not in body]
    if missing:
        raise AssertionError(f"monitor detail missing texts: {missing}")
    if "#/monitor/" not in page.url and not page.url.endswith("#/monitor"):
        raise AssertionError(f"unexpected monitor url: {page.url}")
    log_case(report, "SB-014", "passed", "monitor detail vital sign sections visible")


def assert_system_settings_page(page, report: dict[str, Any]) -> None:
    body = page.locator("body").inner_text()
    required_texts = ("参数设置", "血糖", "尿酸", "乳酸")
    missing = [text for text in required_texts if text not in body]
    if missing:
        raise AssertionError(f"system settings missing texts: {missing}")
    log_case(report, "XT-001", "passed", "system warning value settings visible")


def assert_route_page(page, route: str, heading: str, report: dict[str, Any], case_id: str) -> None:
    page.goto(route, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_load_state("networkidle", timeout=30000)
    body = page.locator("body").inner_text()
    if heading not in body:
        raise AssertionError(f"{heading} not found on {route}")
    if "系统加载中..." not in body and "加载中..." in body:
        raise AssertionError(f"{route} still loading")
    log_case(report, case_id, "passed", route)


def logout(page, report: dict[str, Any]) -> None:
    page.get_by_role("button", name=re.compile(r"admin")).click()
    page.get_by_text("退出登录").click()
    expect(page.get_by_text("退出登录确认")).to_be_visible()
    expect(page.get_by_text("确认退出登录?")).to_be_visible()
    page.get_by_role("button", name="确认").click()
    page.wait_for_url(lambda url: "#/login" in url, timeout=15000)
    page.wait_for_load_state("networkidle", timeout=30000)
    if page.evaluate("() => sessionStorage.getItem('rtmm-auth-session')") is not None:
        raise AssertionError("sessionStorage token still present after logout")
    log_case(report, "LOGOUT-001", "passed", "logout confirmed and session cleared")
    log_case(report, "LOGOUT-003", "passed", "sensitive session data cleared")


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    target_url = os.environ.get("TEST_URL", DEFAULT_URL)
    username = os.environ.get("TEST_USERNAME", "admin")
    password = os.environ.get("TEST_PASSWORD", "123456")
    server = os.environ.get("TEST_SERVER") or infer_server(target_url)
    report: dict[str, Any] = {
        "target_url": target_url,
        "server": server,
        "cases": [],
        "skipped": [],
        "result": "failed",
    }

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1440, "height": 1400})
            if server:
                context.add_init_script(
                    f"window.localStorage.setItem('server', {json.dumps(server)});"
                )
            page = context.new_page()

            page.goto(target_url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_load_state("networkidle", timeout=30000)
            login_page_assertions(page, report)
            page.screenshot(path=str(OUT_DIR / "login-page.png"), full_page=True)

            login(page, username, password, report)
            page.screenshot(path=str(OUT_DIR / "post-login.png"), full_page=True)

            if not page.get_by_text("admin").count():
                raise AssertionError("header user name not visible after login")
            log_case(report, "LOGIN-002-HDR", "passed", "header username visible")

            assert_focus_page(page, report)
            page.screenshot(path=str(OUT_DIR / "focus-page.png"), full_page=True)

            page.goto("http://10.10.10.200:1420/#/overview/all", wait_until="domcontentloaded", timeout=30000)
            page.wait_for_load_state("networkidle", timeout=30000)
            body = page.locator("body").inner_text()
            if "全部患者" not in body:
                raise AssertionError("overview/all page did not load")
            log_case(report, "HP-025", "passed", "overview/all reachable")

            page.goto("http://10.10.10.200:1420/#/overview/warn", wait_until="domcontentloaded", timeout=30000)
            page.wait_for_load_state("networkidle", timeout=30000)
            body = page.locator("body").inner_text()
            if "警报提醒" not in body:
                raise AssertionError("overview/warn page did not load")
            log_case(report, "HP-025-WARN", "passed", "overview/warn reachable")

            page.goto("http://10.10.10.200:1420/#/system/admin-settings", wait_until="domcontentloaded", timeout=30000)
            page.wait_for_load_state("networkidle", timeout=30000)
            body = page.locator("body").inner_text()
            if "管理员设置" not in body and "系统设置" not in body:
                raise AssertionError("admin settings route did not load")
            log_case(report, "SYS-ADMIN-ROUTE", "passed", "admin settings route reachable")

            page.goto("http://10.10.10.200:1420/#/overview/focus", wait_until="domcontentloaded", timeout=30000)
            page.wait_for_load_state("networkidle", timeout=30000)
            logout(page, report)

            page.goto("http://10.10.10.200:1420/#/overview/focus", wait_until="domcontentloaded", timeout=30000)
            try:
                page.wait_for_url(lambda url: "#/login" in url, timeout=15000)
            except PlaywrightTimeoutError as exc:
                raise AssertionError("protected route did not redirect to login after logout")
            page.wait_for_load_state("networkidle", timeout=30000)
            log_case(report, "LOGOUT-005", "passed", "protected route redirected after logout")

            browser.close()

        report["result"] = "passed"
        write_report(report)
        return 0
    except Exception as exc:
        report["error"] = str(exc)
        write_report(report)
        return 1


if __name__ == "__main__":
    sys.exit(main())
