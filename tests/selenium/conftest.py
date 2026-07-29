from __future__ import annotations

import time
from pathlib import Path

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

from scripts.run_new_feature_image_demo import (
    DEFAULT_CHROME_BINARY,
    DEFAULT_URL,
    app_base_url,
    goto_login_fresh,
    infer_server,
    set_server_local_storage,
)


@pytest.fixture(scope="session")
def selenium_target_url(pytestconfig) -> str:
    return pytestconfig.getoption("--target-url") or DEFAULT_URL


@pytest.fixture(scope="session")
def selenium_username(pytestconfig) -> str:
    return pytestconfig.getoption("--username") or "admin"


@pytest.fixture(scope="session")
def selenium_password(pytestconfig) -> str:
    return pytestconfig.getoption("--password") or "123456"


@pytest.fixture(scope="session")
def selenium_server(pytestconfig, selenium_target_url) -> str:
    value = pytestconfig.getoption("--server") or ""
    return value or infer_server(selenium_target_url) or ""


@pytest.fixture(scope="session")
def selenium_delay_s(pytestconfig) -> float:
    slow_mo = pytestconfig.getoption("--slow-mo") or "650"
    return max(int(slow_mo), 0) / 1000


@pytest.fixture(scope="session")
def selenium_pause_s() -> float:
    return 0.8


@pytest.fixture(scope="session")
def selenium_app_base(selenium_target_url) -> str:
    return app_base_url(selenium_target_url)


@pytest.fixture(scope="session")
def selenium_driver(
    selenium_app_base,
    selenium_delay_s,
    selenium_server,
    request,
):
    options = Options()
    if Path(DEFAULT_CHROME_BINARY).exists():
        options.binary_location = DEFAULT_CHROME_BINARY
    # Use one maximized browser window so the test content is never shown in
    # a split/fixed-size layout.
    options.add_argument("--start-maximized")
    options.add_argument("--disable-notifications")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)

    driver = webdriver.Chrome(options=options)
    driver.maximize_window()
    request.node._managed_driver = driver

    if selenium_server:
        set_server_local_storage(driver, selenium_app_base, selenium_server, selenium_delay_s)
    goto_login_fresh(driver, selenium_app_base, selenium_delay_s)

    yield driver

    if request.config.getoption("--keep-browser"):
        print("测试执行完成，浏览器将保持打开。按 Ctrl+C 或关闭浏览器后结束。", flush=True)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass
    driver.quit()
