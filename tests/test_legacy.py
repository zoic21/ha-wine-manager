"""Upgrade real HA image collections without touching unrelated files."""

from io import BytesIO
from pathlib import Path
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from aiohttp.web_request import FileField
from homeassistant.components import image_upload
from homeassistant.setup import async_setup_component
from multidict import CIMultiDict, CIMultiDictProxy
from PIL import Image
from test_cellar import WINE, change, example


async def upload(images, name):
    photo = BytesIO()
    kind = "PNG" if name.endswith(".png") else "JPEG"
    Image.new("RGB", (10, 10), "linen").save(photo, kind)
    photo.seek(0)
    file = FileField(
        "file", name, photo, Image.MIME[kind], CIMultiDictProxy(CIMultiDict())
    )
    item = await images.async_create_item({"file": file})
    return item["id"]


@pytest.mark.asyncio
async def test_upgrade_removes_only_owned_photos(wine_server):
    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    await example(cellar)
    assert await async_setup_component(hass, image_upload.DOMAIN, {})
    images = hass.data[image_upload.DOMAIN]
    label = f"wine-manager-{entry.entry_id}"
    original = await upload(images, label + ".jpg")
    orphan = await upload(images, label + ".png")
    scan = await upload(images, "etiquette.jpg")
    other_scan = await upload(images, "etiquette.jpg")
    unrelated = await upload(images, "portrait.jpg")
    other_cellar = await upload(images, "wine-manager-other.jpg")
    (images.image_dir / original / "256x256").write_bytes(b"thumbnail")
    media = Path(hass.config.media_dirs["local"])
    interrupted = media / f".wine-manager-{uuid4().hex}.jpg"
    unrelated_file = media / ".wine-manager-vacances.jpg"
    interrupted.touch()
    unrelated_file.touch()
    link = media / f".wine-manager-{uuid4().hex}.jpg"
    link.symlink_to(unrelated_file)

    legacy = await cellar.store.async_load()
    for wine, key in zip(
        legacy["wines"].values(), [original, scan, unrelated, other_cellar]
    ):
        wine["image"] = key
    await cellar.store.async_save(legacy)
    hass.config_entries.async_update_entry(entry, data={"initialized": True})
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert entry.runtime_data.data == cellar.data == await cellar.store.async_load()
    assert entry.data["photos_cleaned"]
    assert not interrupted.exists()
    assert unrelated_file.exists() and link.is_symlink()
    for key in (original, orphan, scan):
        assert key not in images.data
        assert not (images.image_dir / key).exists()
    for key in (other_scan, unrelated, other_cellar):
        assert key in images.data
        assert (images.image_dir / key / "original").is_file()


@pytest.mark.asyncio
async def test_upgrade_at_startup(tmp_path, monkeypatch, unused_tcp_port):
    from conftest import run_server

    async with run_server(tmp_path, monkeypatch, unused_tcp_port) as (hass, entry, _):
        assert await async_setup_component(hass, image_upload.DOMAIN, {})
        images = hass.data[image_upload.DOMAIN]
        old = await upload(images, f"wine-manager-{entry.entry_id}.jpg")
        kept = await upload(images, "portrait.jpg")
        hass.config_entries.async_update_entry(entry, data={"initialized": True})

    async with run_server(tmp_path, monkeypatch, unused_tcp_port) as (hass, entry, _):
        assert entry.data["photos_cleaned"]
        assert not (images.image_dir / old).exists()
        assert (images.image_dir / kept / "original").is_file()

    async with run_server(tmp_path, monkeypatch, unused_tcp_port) as (hass, entry, _):
        assert entry.data["photos_cleaned"]
        assert await async_setup_component(hass, image_upload.DOMAIN, {})
        assert set(hass.data[image_upload.DOMAIN].data) == {kept}


@pytest.mark.asyncio
async def test_cleanup_without_links_and_retry(wine_server, monkeypatch):
    hass, entry, _ = wine_server
    assert entry.data["photos_cleaned"]  # New installs skip the migration.
    assert await async_setup_component(hass, image_upload.DOMAIN, {})
    images = hass.data[image_upload.DOMAIN]
    name = f"wine-manager-{entry.entry_id}.jpg"
    locked = await upload(images, name)
    other = await upload(images, name)
    delete = images.async_delete_item

    async def fail_one(key):
        if key == locked:
            raise PermissionError
        await delete(key)

    hass.config_entries.async_update_entry(entry, data={"initialized": True})
    with monkeypatch.context() as patch:
        patch.setattr(
            "custom_components.wine_manager.legacy.async_setup_component",
            AsyncMock(side_effect=OSError),
        )
        assert await hass.config_entries.async_reload(entry.entry_id)
        assert not entry.data["photos_cleaned"]
        assert locked in images.data and other in images.data
    with monkeypatch.context() as patch:
        patch.setattr(images, "async_delete_item", fail_one)
        assert await hass.config_entries.async_reload(entry.entry_id)
    assert not entry.data["photos_cleaned"]
    assert locked in images.data and other not in images.data
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert entry.data["photos_cleaned"] and locked not in images.data
    with monkeypatch.context() as patch:
        setup = AsyncMock()
        patch.setattr(
            "custom_components.wine_manager.legacy.async_setup_component", setup
        )
        assert await hass.config_entries.async_reload(entry.entry_id)
        setup.assert_not_awaited()


@pytest.mark.asyncio
async def test_no_deletion_before_verified_write(wine_server, monkeypatch):
    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=2)
    assert await async_setup_component(hass, image_upload.DOMAIN, {})
    images = hass.data[image_upload.DOMAIN]
    photo = await upload(images, "etiquette.jpg")
    legacy = await cellar.store.async_load()
    next(iter(legacy["wines"].values()))["image"] = photo
    await cellar.store.async_save(legacy)
    with monkeypatch.context() as patch:
        patch.setattr(cellar.store, "async_save", AsyncMock(side_effect=OSError))
        with pytest.raises(OSError):
            await cellar.load()
    assert photo in images.data and (images.image_dir / photo / "original").is_file()
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert photo not in images.data
