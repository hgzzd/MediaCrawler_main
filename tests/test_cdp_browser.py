# -*- coding: utf-8 -*-

from unittest.mock import AsyncMock, Mock

import pytest

from tools.cdp_browser import CDPBrowserManager


class FakeBrowser:
    def __init__(self, connected: bool = True, contexts=None):
        self._connected = connected
        self.contexts = contexts or []
        self.close = AsyncMock()
        self.version = "fake-browser"

    def is_connected(self):
        return self._connected


class FakeBrowserContext:
    def __init__(self):
        self.pages = []
        self.close = AsyncMock()


@pytest.mark.asyncio
async def test_launch_and_connect_attaches_to_existing_browser(monkeypatch):
    manager = CDPBrowserManager()
    manager._register_cleanup_handlers = Mock()
    manager._test_cdp_connection = AsyncMock(return_value=True)

    fake_browser = FakeBrowser()
    fake_context = FakeBrowserContext()

    async def fake_connect(_playwright):
        manager.browser = fake_browser

    manager._connect_via_cdp = AsyncMock(side_effect=fake_connect)
    manager._create_browser_context = AsyncMock(return_value=fake_context)
    manager._get_browser_path = AsyncMock(side_effect=AssertionError("should not launch browser"))
    manager.launcher.find_available_port = Mock(side_effect=AssertionError("should not allocate launch port"))

    browser_context = await manager.launch_and_connect(playwright=Mock())

    assert browser_context is fake_context
    assert manager.attached_to_existing_browser is True
    assert manager.launched_by_manager is False
    manager._create_browser_context.assert_awaited_once()


@pytest.mark.asyncio
async def test_launch_and_connect_falls_back_to_managed_launch_when_no_existing_browser(monkeypatch):
    manager = CDPBrowserManager()
    manager._register_cleanup_handlers = Mock()
    manager._test_cdp_connection = AsyncMock(return_value=False)
    manager._get_browser_path = AsyncMock(return_value="/fake/chrome")
    manager._launch_browser = AsyncMock()
    manager.launcher.find_available_port = Mock(return_value=9333)

    fake_browser = FakeBrowser()
    fake_context = FakeBrowserContext()

    async def fake_connect(_playwright):
        manager.browser = fake_browser

    manager._connect_via_cdp = AsyncMock(side_effect=fake_connect)
    manager._create_browser_context = AsyncMock(return_value=fake_context)

    browser_context = await manager.launch_and_connect(playwright=Mock())

    assert browser_context is fake_context
    assert manager.attached_to_existing_browser is False
    assert manager.launched_by_manager is True
    manager._launch_browser.assert_awaited_once_with("/fake/chrome", False)
    assert manager.debug_port == 9333


@pytest.mark.asyncio
async def test_launch_and_connect_falls_back_when_attach_connect_fails(monkeypatch):
    manager = CDPBrowserManager()
    manager._register_cleanup_handlers = Mock()
    manager._test_cdp_connection = AsyncMock(return_value=True)
    manager._get_browser_path = AsyncMock(return_value="/fake/chrome")
    manager._launch_browser = AsyncMock()
    manager.launcher.find_available_port = Mock(return_value=9444)

    fake_browser = FakeBrowser()
    fake_context = FakeBrowserContext()
    connect_attempts = {"count": 0}

    async def fake_connect(_playwright):
        connect_attempts["count"] += 1
        if connect_attempts["count"] == 1:
            raise RuntimeError("bad cdp response")
        manager.browser = fake_browser

    manager._connect_via_cdp = AsyncMock(side_effect=fake_connect)
    manager._create_browser_context = AsyncMock(return_value=fake_context)

    browser_context = await manager.launch_and_connect(playwright=Mock())

    assert browser_context is fake_context
    assert manager.attached_to_existing_browser is False
    assert manager.launched_by_manager is True
    assert connect_attempts["count"] == 2
    manager._launch_browser.assert_awaited_once_with("/fake/chrome", False)


@pytest.mark.asyncio
async def test_cleanup_does_not_close_external_browser():
    manager = CDPBrowserManager()
    manager.attached_to_existing_browser = True
    manager.launched_by_manager = False
    browser_context = FakeBrowserContext()
    browser = FakeBrowser()
    manager.browser_context = browser_context
    manager.browser = browser
    manager.launcher.cleanup = Mock()

    await manager.cleanup(force=True)

    manager.launcher.cleanup.assert_not_called()
    browser_context.close.assert_not_awaited()
    browser.close.assert_not_awaited()
    assert manager.browser_context is None
    assert manager.browser is None


@pytest.mark.asyncio
async def test_cleanup_closes_managed_browser_process():
    manager = CDPBrowserManager()
    manager.attached_to_existing_browser = False
    manager.launched_by_manager = True
    browser_context = FakeBrowserContext()
    browser = FakeBrowser()
    manager.browser_context = browser_context
    manager.browser = browser
    manager.launcher.browser_process = object()
    manager.launcher.cleanup = Mock()

    await manager.cleanup(force=True)

    browser_context.close.assert_awaited_once()
    browser.close.assert_awaited_once()
    manager.launcher.cleanup.assert_called_once()
