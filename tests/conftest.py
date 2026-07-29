import json
import os
import shutil
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Optional

import pytest
from playwright.sync_api import sync_playwright
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

try:
    import pytest_html
except Exception:  # pragma: no cover
    pytest_html = None

try:
    import allure
except Exception:  # pragma: no cover
    allure = None

from scripts.run_functional_suite import infer_server


DEFAULT_URL = "http://10.10.10.200:1420/#/login"
OUT_DIR = Path("tmp/functional_pytest")
SCREENSHOT_DIR = OUT_DIR / "screenshots"
LOG_DIR = OUT_DIR / "logs"
REPORTS_DIR = Path("reports")
PROGRESS_HTML = REPORTS_DIR / "progress.html"


def _opt(config, name, env_name, default=""):
    return config.getoption(name) or os.environ.get(env_name) or default


def _seed_allure_history(config) -> None:
    results_dir = getattr(config.option, "allure_report_dir", None)
    if not results_dir:
        return
    results_path = Path(results_dir)
    report_path = Path(str(results_path).replace("allure-results", "allure-report"))
    history_src = report_path / "history"
    history_dst = results_path / "history"
    if not history_src.exists():
        return
    history_dst.mkdir(parents=True, exist_ok=True)
    shutil.copytree(history_src, history_dst, dirs_exist_ok=True)


def _extract_case_meta(item) -> dict:
    marker = item.get_closest_marker("case_id")
    case_id = str(marker.args[0]) if marker and marker.args else item.name
    meta = {
        "case_id": case_id,
        "case_name": case_id,
        "priority": "-",
        "module": "-",
        "steps": "-",
        "description": "-",
        "request_response": "UI 页面自动化，未单独记录接口请求/响应。",
    }
    module_case_details = getattr(item.module, "CASE_DETAILS", {})
    if case_id in module_case_details:
        detail = module_case_details[case_id]
        meta.update(
            {
                "case_name": detail.get("name", meta["case_name"]),
                "priority": detail.get("priority", meta["priority"]),
                "module": detail.get("module", meta["module"]),
                "steps": detail.get("steps", meta["steps"]),
                "description": detail.get("description", meta["description"]),
                "request_response": detail.get("request_response", meta["request_response"]),
            }
        )
        return meta
    callspec = getattr(item, "callspec", None)
    if callspec and "case" in getattr(callspec, "params", {}):
        case = callspec.params["case"]
        meta.update(
            {
                "case_id": getattr(case, "case_id", case_id),
                "case_name": getattr(case, "scenario", case_id),
                "priority": getattr(case, "priority", "-"),
                "module": getattr(case, "module", "-"),
                "steps": getattr(case, "steps", "-"),
                "description": getattr(case, "expected", "-"),
                "request_response": "Excel 用例驱动执行，未单独记录接口请求/响应。",
            }
        )
    return meta


def _to_file_href(path) -> str:
    if not path:
        return ""
    value = Path(path)
    try:
        return value.resolve().as_uri()
    except Exception:
        return str(value)


def _write_case_log(meta: dict, rep, screenshot_path=None) -> Path:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = meta["case_id"].replace("/", "_").replace(" ", "_")
    log_path = LOG_DIR / f"{safe_name}.log"
    status = "passed" if rep.passed else "skipped" if rep.skipped else "failed"
    content = [
        f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"状态: {status}",
        f"用例编号: {meta['case_id']}",
        f"用例名称: {meta['case_name']}",
        f"所属模块: {meta['module']}",
        f"优先级: {meta['priority']}",
        f"测试描述: {meta['description']}",
        f"用例步骤: {meta['steps']}",
        f"请求/响应内容: {meta['request_response']}",
        f"Pytest 节点: {rep.nodeid}",
        f"失败截图: {screenshot_path if screenshot_path else '-'}",
    ]
    longreprtext = getattr(rep, "longreprtext", "")
    if longreprtext:
        content.extend(["", "失败详情:", longreprtext])
    log_path.write_text("\n".join(content), encoding="utf-8")
    return log_path


def _build_trend_svg(progress: dict) -> str:
    rows = progress.get("recent_results", [])
    if not rows:
        return "<div class='meta'>等待执行趋势数据...</div>"
    width = 520
    height = 180
    pad = 24
    total = max(len(rows), 1)
    max_y = max(
        progress.get("passed_items", 0),
        progress.get("failed_items", 0),
        progress.get("skipped_items", 0),
        1,
    )
    passed = failed = skipped = 0
    passed_points = []
    failed_points = []
    skipped_points = []
    for idx, row in enumerate(rows, start=1):
        if row["status"] == "passed":
            passed += 1
        elif row["status"] == "failed":
            failed += 1
        elif row["status"] == "skipped":
            skipped += 1
        x = pad + (idx - 1) * ((width - pad * 2) / max(total - 1, 1))
        def y(value: int) -> float:
            return height - pad - (value / max_y) * (height - pad * 2)
        passed_points.append(f"{x:.1f},{y(passed):.1f}")
        failed_points.append(f"{x:.1f},{y(failed):.1f}")
        skipped_points.append(f"{x:.1f},{y(skipped):.1f}")
    return f"""
    <svg viewBox="0 0 {width} {height}" width="100%" height="{height}" role="img" aria-label="执行趋势">
      <rect x="0" y="0" width="{width}" height="{height}" fill="#fff"/>
      <line x1="{pad}" y1="{height-pad}" x2="{width-pad}" y2="{height-pad}" stroke="#d8e3ee" />
      <line x1="{pad}" y1="{pad}" x2="{pad}" y2="{height-pad}" stroke="#d8e3ee" />
      <polyline fill="none" stroke="#17a673" stroke-width="3" points="{' '.join(passed_points)}" />
      <polyline fill="none" stroke="#d73a49" stroke-width="3" points="{' '.join(failed_points)}" />
      <polyline fill="none" stroke="#d99100" stroke-width="3" points="{' '.join(skipped_points)}" />
      <text x="{pad}" y="16" fill="#17a673" font-size="12">通过</text>
      <text x="{pad+54}" y="16" fill="#d73a49" font-size="12">失败</text>
      <text x="{pad+108}" y="16" fill="#d99100" font-size="12">跳过</text>
    </svg>
    """


def _write_progress_html(progress: dict) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    total = progress.get("total_items", 0) or 0
    completed = progress.get("completed_items", 0) or 0
    percent = int((completed / total) * 100) if total else 0
    current = progress.get("current_item") or "-"
    recent_rows = []
    for row in progress.get("recent_results", [])[-12:]:
        screenshot_html = (
            f"<a href='{escape(_to_file_href(row.get('failure_screenshot')))}'>查看失败截图</a>"
            if row.get("failure_screenshot")
            else "-"
        )
        log_html = (
            f"<a href='{escape(_to_file_href(row.get('log_attachment')))}'>{escape(row['case_id'])}-日志附件</a>"
            if row.get("log_attachment")
            else "-"
        )
        recent_rows.append(
            "<tr>"
            f"<td>{row['index']}</td>"
            f"<td>{row['status']}</td>"
            f"<td>{row['case_id']}</td>"
            f"<td>{escape(row['case_name'])}</td>"
            f"<td>{escape(row['steps'])}</td>"
            f"<td>{escape(row['priority'])}</td>"
            f"<td>{escape(row['module'])}</td>"
            f"<td>{escape(row['description'])}</td>"
            f"<td>{screenshot_html}</td>"
            f"<td>{escape(row['request_response'])}</td>"
            f"<td>{log_html}</td>"
            "</tr>"
        )
    order_items = "".join(
        f"<li>{index + 1}. {item}</li>"
        for index, item in enumerate(progress.get("execution_order", []))
    )
    trend_svg = _build_trend_svg(progress)
    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta http-equiv="refresh" content="2">
  <meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">
  <meta http-equiv="Pragma" content="no-cache">
  <meta http-equiv="Expires" content="0">
  <title>测试执行进度</title>
  <style>
    :root {{
      --bg: #f4f7fb;
      --card: #ffffff;
      --text: #17324d;
      --muted: #6b7f95;
      --line: #d8e3ee;
      --accent: #368bfe;
      --pass: #17a673;
      --skip: #d99100;
      --fail: #d73a49;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: linear-gradient(180deg, #eef4fb 0%, #f8fbff 100%);
      color: var(--text);
    }}
    .wrap {{
      max-width: 1180px;
      margin: 0 auto;
      padding: 24px;
    }}
    .hero, .panel {{
      background: var(--card);
      border: 1px solid var(--line);
      border-radius: 16px;
      padding: 20px;
      box-shadow: 0 8px 24px rgba(31, 65, 114, 0.08);
    }}
    .hero {{
      margin-bottom: 18px;
    }}
    .hero h1 {{
      margin: 0 0 10px;
      font-size: 28px;
    }}
    .meta {{
      color: var(--muted);
      font-size: 14px;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 14px;
      margin: 18px 0;
    }}
    .metric {{
      padding: 16px;
      border-radius: 14px;
      background: #f8fbff;
      border: 1px solid var(--line);
    }}
    .metric b {{
      display: block;
      margin-top: 6px;
      font-size: 28px;
    }}
    .bar {{
      width: 100%;
      height: 16px;
      border-radius: 999px;
      background: #e6eef7;
      overflow: hidden;
      margin: 14px 0 8px;
    }}
    .bar > div {{
      width: {percent}%;
      height: 100%;
      background: linear-gradient(90deg, #368bfe 0%, #61b0ff 100%);
    }}
    .current {{
      margin-top: 12px;
      padding: 14px;
      border-radius: 12px;
      background: #f8fbff;
      border: 1px dashed #b8d0ea;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 14px;
      word-break: break-all;
    }}
    .two {{
      display: grid;
      grid-template-columns: 1.45fr 0.55fr;
      gap: 18px;
    }}
    .full {{
      margin-top: 18px;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 14px;
    }}
    th, td {{
      text-align: left;
      padding: 10px 8px;
      border-bottom: 1px solid #e7eef6;
      vertical-align: top;
    }}
    th {{
      color: var(--muted);
      font-weight: 600;
    }}
    ol {{
      margin: 0;
      padding-left: 20px;
      line-height: 1.8;
    }}
    .pass {{ color: var(--pass); }}
    .skip {{ color: var(--skip); }}
    .fail {{ color: var(--fail); }}
    .passed {{ color: var(--pass); font-weight: 700; }}
    .failed {{ color: var(--fail); font-weight: 700; }}
    .skipped {{ color: var(--skip); font-weight: 700; }}
    .trend {{
      background: #fbfdff;
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 12px;
    }}
    @media (max-width: 900px) {{
      .grid, .two {{
        grid-template-columns: 1fr;
      }}
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <section class="hero">
      <h1>浏览器执行进度</h1>
      <div class="meta">状态: {progress.get("status", "running")} | 最近更新时间: {progress.get("updated_at", "-")}</div>
      <div class="grid">
        <div class="metric">总用例<b>{total}</b></div>
        <div class="metric">已完成<b>{completed}</b></div>
        <div class="metric">通过 / 跳过<b><span class="pass">{progress.get("passed_items", 0)}</span> / <span class="skip">{progress.get("skipped_items", 0)}</span></b></div>
        <div class="metric">失败 / 进度<b><span class="fail">{progress.get("failed_items", 0)}</span> / {percent}%</b></div>
      </div>
      <div class="bar"><div></div></div>
      <div class="meta">当前进度: {completed}/{total}</div>
      <div class="current">当前用例: {current}</div>
    </section>

    <section class="two">
      <div class="panel">
        <h2>最近结果</h2>
        <table>
          <thead>
            <tr><th>#</th><th>结果</th><th>用例编号</th><th>测试用例名称</th><th>用例步骤</th><th>优先级</th><th>所属模块</th><th>测试描述</th><th>失败截图</th><th>请求/响应内容</th><th>日志附件</th></tr>
          </thead>
          <tbody>
            {''.join(recent_rows) or '<tr><td colspan="11">等待执行...</td></tr>'}
          </tbody>
        </table>
      </div>
      <div class="panel">
        <h2>自动化执行顺序</h2>
        <ol>
          {order_items}
        </ol>
      </div>
    </section>

    <section class="panel full">
      <h2>执行趋势</h2>
      <div class="trend">{trend_svg}</div>
    </section>
  </div>
</body>
</html>
"""
    PROGRESS_HTML.write_text(html, encoding="utf-8")


def pytest_addoption(parser):
    parser.addoption("--target-url", action="store", default="")
    parser.addoption("--username", action="store", default="")
    parser.addoption("--password", action="store", default="")
    parser.addoption("--server", action="store", default="")
    parser.addoption("--headed", action="store_true", default=False)
    parser.addoption("--slow-mo", action="store", default="")
    parser.addoption("--keep-browser", action="store_true", default=False)


def pytest_configure(config):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    _seed_allure_history(config)
    config.functional_report = {
        "target_url": None,
        "server": None,
        "cases": [],
        "console_logs": [],
        "page_errors": [],
        "result": "running",
    }
    config.functional_progress = {
        "status": "collecting",
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total_items": 0,
        "completed_items": 0,
        "passed_items": 0,
        "failed_items": 0,
        "skipped_items": 0,
        "current_item": "",
        "execution_order": [],
        "recent_results": [],
        "completed_nodeids": [],
    }
    _write_progress_html(config.functional_progress)


def pytest_collection_modifyitems(session, config, items):
    progress = config.functional_progress
    progress["status"] = "ready"
    progress["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    progress["total_items"] = len(items)
    execution_order = []
    for item in items:
        meta = _extract_case_meta(item)
        execution_order.append(f"{meta['case_id']} {meta['case_name']}")
    progress["execution_order"] = execution_order
    _write_progress_html(progress)


@pytest.fixture(scope="session")
def target_url(pytestconfig):
    value = _opt(pytestconfig, "--target-url", "TEST_URL", DEFAULT_URL)
    pytestconfig.functional_report["target_url"] = value
    return value


@pytest.fixture(scope="session")
def username(pytestconfig):
    return _opt(pytestconfig, "--username", "TEST_USERNAME", "admin")


@pytest.fixture(scope="session")
def password(pytestconfig):
    return _opt(pytestconfig, "--password", "TEST_PASSWORD", "123456")


@pytest.fixture(scope="session")
def server(pytestconfig, target_url):
    value = _opt(pytestconfig, "--server", "TEST_SERVER", "")
    if not value:
        value = infer_server(target_url) or ""
    pytestconfig.functional_report["server"] = value or None
    return value


@pytest.fixture(scope="session")
def headed(pytestconfig):
    return bool(pytestconfig.getoption("--headed") or os.environ.get("TEST_HEADED"))


@pytest.fixture(scope="session")
def slow_mo(pytestconfig):
    value = _opt(pytestconfig, "--slow-mo", "TEST_SLOW_MO", "")
    return int(value) if value else 0


@pytest.fixture(scope="session")
def report(pytestconfig):
    return pytestconfig.functional_report


@pytest.fixture(scope="session")
def auth_session(playwright_instance, target_url, username, password, server, report):
    browser = playwright_instance.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1440, "height": 1400})
    if server:
        context.add_init_script(
            f"window.localStorage.setItem('server', {json.dumps(server)});"
        )
    page = context.new_page()
    try:
        page.goto(target_url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_load_state("networkidle", timeout=30000)
        page.get_by_placeholder("请输入用户名").fill(username)
        page.get_by_placeholder("请输入密码").fill(password)
        page.get_by_role("button", name="登录").click()
        page.wait_for_url(lambda url: "#/login" not in url, timeout=15000)
        page.wait_for_load_state("networkidle", timeout=30000)
        session = page.evaluate("() => sessionStorage.getItem('rtmm-auth-session')")
        if not session:
            raise AssertionError("sessionStorage rtmm-auth-session missing after bootstrap login")
        report["bootstrap_auth"] = True
        return session
    except PlaywrightTimeoutError as exc:
        raise AssertionError("bootstrap login did not complete") from exc
    finally:
        context.close()
        browser.close()


@pytest.fixture(scope="session")
def playwright_instance():
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope="session")
def browser(playwright_instance, headed, slow_mo):
    browser = playwright_instance.chromium.launch(headless=not headed, slow_mo=slow_mo or None)
    yield browser
    browser.close()


@pytest.fixture
def page(browser, server, report):
    context = browser.new_context(viewport={"width": 1440, "height": 1400})
    if server:
        context.add_init_script(
            f"window.localStorage.setItem('server', {json.dumps(server)});"
        )
    page = context.new_page()
    page.on(
        "console",
        lambda msg: report["console_logs"].append(
            {"type": msg.type, "text": msg.text}
        ),
    )
    page.on("pageerror", lambda exc: report["page_errors"].append(str(exc)))
    yield page
    context.close()


@pytest.fixture
def page_factory(browser, server, report, request):
    created: dict[str, object] = {}

    def factory(auth_session_value: Optional[str] = None):
        context = browser.new_context(viewport={"width": 1440, "height": 1400})
        if server:
            context.add_init_script(
                f"window.localStorage.setItem('server', {json.dumps(server)});"
            )
        if auth_session_value:
            context.add_init_script(
                f"window.sessionStorage.setItem('rtmm-auth-session', {json.dumps(auth_session_value)});"
            )
        page = context.new_page()
        page.on(
            "console",
            lambda msg: report["console_logs"].append(
                {"type": msg.type, "text": msg.text}
            ),
        )
        page.on("pageerror", lambda exc: report["page_errors"].append(str(exc)))
        created["context"] = context
        created["page"] = page
        request.node._managed_page = page
        return page

    yield factory

    context = created.get("context")
    if context is not None:
        context.close()


def pytest_sessionfinish(session, exitstatus):
    report = getattr(session.config, "functional_report", None)
    if report is not None:
        report["result"] = "passed" if exitstatus == 0 else "failed"
        (OUT_DIR / "report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    progress = getattr(session.config, "functional_progress", None)
    if progress is not None:
        progress["status"] = "completed" if exitstatus == 0 else "failed"
        progress["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        progress["current_item"] = "执行完成"
        _write_progress_html(progress)


def pytest_runtest_setup(item):
    progress = item.config.functional_progress
    meta = _extract_case_meta(item)
    progress["status"] = "running"
    progress["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    progress["current_item"] = f"{meta['case_id']} {meta['case_name']}"
    _write_progress_html(progress)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    progress = item.config.functional_progress
    meta = _extract_case_meta(item)
    screenshot = None
    if rep.when in {"setup", "call"} and rep.failed:
        screenshot = SCREENSHOT_DIR / f"{item.name}.png"
        page = item.funcargs.get("page") or getattr(item, "_managed_page", None)
        driver = item.funcargs.get("selenium_driver") or getattr(item, "_managed_driver", None)
        if page:
            page.screenshot(path=str(screenshot), full_page=True)
        elif driver:
            driver.save_screenshot(str(screenshot))
        else:
            screenshot = None
        if screenshot and pytest_html is not None:
            extra = getattr(rep, "extra", [])
            extra.append(pytest_html.extras.image(str(screenshot)))
            rep.extra = extra
        if screenshot and allure is not None:
            allure.attach.file(
                str(screenshot),
                name=f"{item.name}-failure",
                attachment_type=allure.attachment_type.PNG,
            )
    log_path = None
    if rep.when in {"setup", "call"} and (
        rep.when == "call" or rep.failed or rep.skipped
    ):
        completed_nodeids = progress["completed_nodeids"]
        if item.nodeid not in completed_nodeids:
            completed_nodeids.append(item.nodeid)
            progress["completed_items"] += 1
            if rep.passed:
                status = "passed"
                progress["passed_items"] += 1
            elif rep.skipped:
                status = "skipped"
                progress["skipped_items"] += 1
            else:
                status = "failed"
                progress["failed_items"] += 1
            log_path = _write_case_log(meta, rep, screenshot)
            if log_path and allure is not None:
                allure.attach.file(
                    str(log_path),
                    name=f"{meta['case_id']}-日志附件",
                    attachment_type=allure.attachment_type.TEXT,
                )
            progress["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            progress["recent_results"].append(
                {
                    "index": progress["completed_items"],
                    "status": status,
                    "case_id": meta["case_id"],
                    "case_name": meta["case_name"],
                    "steps": meta["steps"],
                    "priority": meta["priority"],
                    "module": meta["module"],
                    "description": meta["description"],
                    "request_response": meta["request_response"],
                    "failure_screenshot": str(screenshot) if screenshot else "",
                    "log_attachment": str(log_path) if log_path else "",
                }
            )
            _write_progress_html(progress)
