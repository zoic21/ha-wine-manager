"""Start a private HA instance with the Wine Manager panel on loopback."""

import json
import os
from contextlib import asynccontextmanager
from pathlib import Path

import aiohttp
import ifaddr
import pytest_asyncio
from homeassistant import bootstrap, loader
from homeassistant.components.http.config import async_get_and_load_store
from homeassistant.components.onboarding import STEPS, STORAGE_VERSION
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.helpers import aiohttp_client
from playwright.async_api import async_playwright


class LocalResolver(aiohttp.ThreadedResolver):
    """No multicast or discovery on the test host."""

    real_close = aiohttp.ThreadedResolver.close


@pytest_asyncio.fixture
async def wine_server(tmp_path, monkeypatch, unused_tcp_port):
    async with run_server(tmp_path, monkeypatch, unused_tcp_port) as instance:
        yield instance


@asynccontextmanager
async def run_server(tmp_path, monkeypatch, unused_tcp_port):
    (tmp_path / "media").mkdir(exist_ok=True)
    storage = tmp_path / ".storage"
    storage.mkdir(exist_ok=True)
    (storage / "onboarding").write_text(
        json.dumps(
            {
                "key": "onboarding",
                "version": STORAGE_VERSION,
                "minor_version": 1,
                "data": {"done": STEPS},
            }
        )
    )
    monkeypatch.setattr(
        ifaddr,
        "get_adapters",
        lambda: [ifaddr.Adapter("lo", "lo", [ifaddr.IP("127.0.0.1", 8, "lo")], 1)],
    )
    monkeypatch.setattr(
        aiohttp_client, "_async_make_resolver", lambda _: LocalResolver()
    )
    if not (tmp_path / "custom_components").exists():
        (tmp_path / "custom_components").symlink_to(
            Path(__file__).parents[1] / "custom_components"
        )
    hass = HomeAssistant(str(tmp_path))
    loader.async_setup(hass)
    hass.config.skip_pip = True
    config = {
        "homeassistant": {
            "time_zone": "Europe/Paris",
            "country": "FR",
            "language": "fr",
            "media_dirs": {"local": str(tmp_path / "media")},
        },
        "http": {"server_port": unused_tcp_port, "server_host": "127.0.0.1"},
        "frontend": {},
        "recorder": {},
        "history": {},
    }
    try:
        assert await bootstrap.async_from_config_dict(config, hass)
        await hass.async_start()
        # Confirm the temporary loopback port before opening the panel.
        http_store = await async_get_and_load_store(hass)
        if http_store.pending is not None:
            await http_store.async_promote_pending()
        if entries := hass.config_entries.async_entries("wine_manager"):
            entry = entries[0]
        else:
            flow = await hass.config_entries.flow.async_init(
                "wine_manager", context={"source": SOURCE_USER}
            )
            entry = (
                await hass.config_entries.flow.async_configure(flow["flow_id"], {})
            )["result"]
        await hass.async_block_till_done()
        yield hass, entry, f"http://127.0.0.1:{unused_tcp_port}"
    finally:
        await hass.async_stop()


@pytest_asyncio.fixture
async def page(request):
    width, scheme = getattr(request, "param", (390, "light"))
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM_PATH"),
            args=[
                "--use-fake-device-for-media-stream",
                "--use-fake-ui-for-media-stream",
            ],
        )
        tab = await browser.new_page(
            viewport={"width": width, "height": 850},
            color_scheme=scheme,
            has_touch=width < 600,
            is_mobile=width < 600,
        )
        errors = []
        tab.on("pageerror", lambda e: errors.append(str(e)))
        yield tab
        await browser.close()
        assert not errors


@pytest_asyncio.fixture
async def backup_client(wine_server):
    hass, _, url = wine_server
    admin = await hass.auth.async_create_user("Admin", group_ids=["system-admin"])
    token = await hass.auth.async_create_refresh_token(admin, client_id=url + "/")
    headers = {"Authorization": "Bearer " + hass.auth.async_create_access_token(token)}
    async with aiohttp.ClientSession(headers=headers) as session:
        yield session, url + "/api/wine_manager/backup"
