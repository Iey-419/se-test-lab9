"""实验 8：事实表驱动的 UI 自动化（6 条用例）。

唯一选择器来源：`facts_ui.md`。断言只读 `data-state` / `data-device-id`，
不匹配可见文案；等待全部用 `expect` 的自动重试，不用固定睡眠或阻塞式死等。

跑之前：
    python server.py                 # 终端 A：127.0.0.1:8010
    python -m pytest -q tests/       # 终端 B
"""
import sys
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ui_browser import launch  # noqa: E402  与 check_selectors.py 用同一套浏览器回落

BASE = "http://127.0.0.1:8010"


@pytest.fixture(scope="session")
def browser():
    """浏览器只启动一次，降低重复启动成本。"""
    with sync_playwright() as p:
        b = launch(p)               # chrome → msedge → 内置 chromium
        yield b
        b.close()


@pytest.fixture
def page(browser):
    """每个用例新开 page：不共享输入和 data-state，避免用例之间互相污染。

    原骨架是 scope="module" 的 page，前一条填过的用户名/密码/状态会残留到后一条。
    """
    pg = browser.new_page()
    pg.goto(BASE, wait_until="load")
    yield pg
    pg.close()


def _submit(page, username, password):
    page.fill("#username", username)
    page.fill("#password", password)
    page.click("#login-btn")


# 用例 1｜事实表 F02/F03/F06：合法用户名 + 合法密码 -> data-state="ok"
def test_login_success_sets_ok_state(page):
    _submit(page, "tester", "secret123")
    expect(page.locator("#login-msg")).to_have_attribute("data-state", "ok")


# 用例 2｜事实表 F02/F07：用户名 2 位 -> error；补到 3 位（边界）-> ok
def test_username_too_short_then_boundary_ok(page):
    _submit(page, "ab", "secret123")
    expect(page.locator("#login-msg")).to_have_attribute("data-state", "error")
    page.fill("#username", "abc")
    page.click("#login-btn")
    expect(page.locator("#login-msg")).to_have_attribute("data-state", "ok")


# 用例 3｜事实表 F03/F07：密码 5 位 -> error；补到 6 位（边界）-> ok
def test_password_too_short_then_boundary_ok(page):
    _submit(page, "tester", "12345")
    expect(page.locator("#login-msg")).to_have_attribute("data-state", "error")
    page.fill("#password", "123456")
    page.click("#login-btn")
    expect(page.locator("#login-msg")).to_have_attribute("data-state", "ok")


# 用例 4｜事实表 F02/F07：空用户名 -> error
def test_empty_username_sets_error_state(page):
    _submit(page, "", "secret123")
    expect(page.locator("#login-msg")).to_have_attribute("data-state", "error")


# 用例 5｜事实表 F08/F09/F10/F11：初始渲染 2 条，且 data-device-id 为 1、2
def test_device_list_initial_render(page):
    expect(page.locator("#device-list li.device-item")).to_have_count(2)
    expect(page.locator('#device-list li.device-item[data-device-id="1"]')).to_have_count(1)
    expect(page.locator('#device-list li.device-item[data-device-id="2"]')).to_have_count(1)


# 用例 6｜事实表 F08/F12/F16：?slow=1 注入异步渲染；用 expect 显式等待，不用固定睡眠
def test_refresh_waits_for_list_render(page):
    page.goto(BASE + "/?slow=1", wait_until="load")
    page.click("#refresh-btn")
    expect(page.locator("li.device-item")).to_have_count(2)
