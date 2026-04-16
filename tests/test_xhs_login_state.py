# -*- coding: utf-8 -*-

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from media_platform.xhs.client import XiaoHongShuClient
from media_platform.xhs.core import XiaoHongShuCrawler
from media_platform.xhs.login import XiaoHongShuLogin


def make_client() -> XiaoHongShuClient:
    return XiaoHongShuClient(
        headers={},
        playwright_page=Mock(),
        cookie_dict={},
    )


@pytest.mark.asyncio
async def test_xhs_client_pong_accepts_top_level_success_payload():
    client = make_client()
    client.query_self = AsyncMock(return_value={"success": True, "data": {"nickname": "tester"}})

    assert await client.pong() is True


@pytest.mark.asyncio
async def test_xhs_client_pong_accepts_legacy_nested_success_payload():
    client = make_client()
    client.query_self = AsyncMock(return_value={"data": {"result": {"success": True}}})

    assert await client.pong() is True


@pytest.mark.asyncio
async def test_xhs_client_pong_rejects_empty_success_payload():
    client = make_client()
    client.query_self = AsyncMock(return_value={"success": True, "data": {}})

    assert await client.pong() is False


@pytest.mark.asyncio
async def test_xhs_login_by_qrcode_returns_early_when_already_logged_in():
    login = XiaoHongShuLogin(
        login_type="qrcode",
        browser_context=Mock(),
        context_page=Mock(),
    )
    login.has_existing_login = AsyncMock(return_value=True)

    await login.login_by_qrcode()

    login.has_existing_login.assert_awaited_once()


@pytest.mark.asyncio
async def test_xhs_login_by_qrcode_rechecks_existing_session_after_missing_qrcode(monkeypatch):
    page = Mock()
    page.locator.return_value = SimpleNamespace(click=AsyncMock())
    login = XiaoHongShuLogin(
        login_type="qrcode",
        browser_context=Mock(),
        context_page=page,
    )

    login.has_existing_login = AsyncMock(side_effect=[False, True])
    find_qrcode = AsyncMock(return_value="")
    monkeypatch.setattr("media_platform.xhs.login.utils.find_login_qrcode", find_qrcode)

    await login.login_by_qrcode()

    assert login.has_existing_login.await_count == 2
    assert find_qrcode.await_count == 2


@pytest.mark.asyncio
async def test_xhs_crawler_skips_login_when_ui_state_confirms_existing_session():
    import media_platform.xhs.core as core_module

    crawler = XiaoHongShuCrawler()
    crawler.index_url = "https://example.com"
    crawler.launch_browser_with_cdp = AsyncMock(return_value=Mock())
    crawler.create_xhs_client = AsyncMock()

    page = AsyncMock()
    browser_context = Mock()
    browser_context.new_page = AsyncMock(return_value=page)
    crawler.launch_browser_with_cdp.return_value = browser_context

    client = Mock()
    client.pong = AsyncMock(return_value=False)
    client.update_cookies = AsyncMock()
    crawler.create_xhs_client.return_value = client
    crawler.search = AsyncMock()

    playwright_context = AsyncMock()
    playwright_context.__aenter__.return_value = Mock()
    playwright_context.__aexit__.return_value = None

    login_instance = Mock()
    login_instance.has_existing_login = AsyncMock(return_value=True)
    login_instance.begin = AsyncMock()

    original_async_playwright = core_module.async_playwright
    original_ctor = XiaoHongShuLogin
    try:
        core_module.async_playwright = Mock(return_value=playwright_context)
        core_module.XiaoHongShuLogin = Mock(return_value=login_instance)
        await crawler.start()
    finally:
        core_module.async_playwright = original_async_playwright
        core_module.XiaoHongShuLogin = original_ctor

    client.update_cookies.assert_awaited_once_with(browser_context=browser_context)
    login_instance.begin.assert_not_awaited()
