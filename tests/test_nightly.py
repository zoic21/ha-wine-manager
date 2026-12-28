"""Automatic local snapshots and recovery after an unnoticed stock loss."""

import gzip
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from playwright.async_api import expect
from test_backup import populated
from test_cellar import WINE, change
from test_panel import check_width, open_panel

from custom_components.wine_manager.backup import async_nightly_backup
from custom_components.wine_manager.cellar import total

START = datetime(2026, 12, 21, 3, tzinfo=ZoneInfo("Europe/Paris"))


async def night(cellar, offset):
    await async_nightly_backup(cellar, START + timedelta(days=offset))


def copies(cellar):
    return {f.name: f.read_bytes() for f in cellar.backups.folder.glob("*.json.gz")}


@pytest.mark.asyncio
async def test_empty_week_preserves_three_nights(wine_server, backup_client):
    hass, entry, _ = wine_server
    session, endpoint = backup_client
    cellar = entry.runtime_data
    await night(cellar, 0)
    assert not cellar.backups.folder.exists()

    await change(cellar, "create", wine=WINE, quantity=6)
    key, rack = next(iter(cellar.data["wines"])), next(iter(cellar.data["racks"]))
    for i in range(4):
        await night(cellar, i)
        await change(cellar, "drink", id=key, rack=rack, quantity=1)
        await night(cellar, i)
    saved = copies(cellar)
    assert sorted(saved) == [f"2026-12-{day}.json.gz" for day in (22, 23, 24)]
    assert total(cellar.backups.read("2026-12-24")) == 3
    await change(cellar, "drink", id=key, rack=rack, quantity=2)
    assert cellar.data["wines"] and cellar.data["history"] and total(cellar.data) == 0
    for i in range(4, 11):
        assert await hass.config_entries.async_reload(entry.entry_id)
        cellar = entry.runtime_data
        await night(cellar, i)
        assert copies(cellar) == saved
    dates = await session.get(endpoint + "?nightly=1")
    assert (await dates.json())["dates"] == ["2026-12-24", "2026-12-23", "2026-12-22"]
    revision = cellar.data["revision"]
    url = f"{endpoint}?revision={revision}&day=2026-12-24"
    preview = await (await session.post(url)).json()
    assert preview["bottles"] == 3 and preview["replace"] and total(cellar.data) == 0
    assert (await session.post(url + "&action=restore")).status == 400
    assert (await session.post(url + "&action=replace")).status == 200
    assert (await session.post(url + "&action=replace")).status == 400
    assert total(cellar.data) == 3 and len(cellar.data["history"]) == 4
    assert await cellar.store.async_load() == cellar.data and copies(cellar) == saved
    await night(cellar, 11)
    assert cellar.backups.dates() == ["2027-01-01", "2026-12-24", "2026-12-23"]


@pytest.mark.asyncio
async def test_completely_erased_cellar_still_restores(wine_server, backup_client):
    hass, entry, _ = wine_server
    session, endpoint = backup_client
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=8)
    await night(cellar, 0)
    saved = copies(cellar)
    # Simulate the primary JSON having been reset, even the history was lost.
    await cellar.store.async_save(
        {"revision": 0, "wines": {}, "racks": {}, "history": []}
    )
    await night(cellar, 1)
    assert copies(cellar) == saved
    assert await hass.config_entries.async_reload(entry.entry_id)
    cellar = entry.runtime_data
    assert total(cellar.data) == 0 and not cellar.data["wines"]
    for i in range(2, 9):
        await night(cellar, i)
    assert copies(cellar) == saved
    url = f"{endpoint}?revision=0&day=2026-12-21"
    assert not (await (await session.post(url)).json())["replace"]
    assert (await session.post(url + "&action=restore")).status == 200
    assert total(cellar.data) == 8 and len(cellar.data["history"]) == 1


@pytest.mark.asyncio
async def test_automatic_schedule_and_unload(wine_server, monkeypatch):
    from custom_components import wine_manager

    hass, entry, _ = wine_server
    callbacks = []

    def schedule(instance, action, **when):
        assert instance is hass and when == {"hour": 3, "minute": 0, "second": 0}
        callbacks.append(action)
        return lambda: callbacks.remove(action)

    monkeypatch.setattr(wine_manager, "async_track_time_change", schedule)
    for _ in range(2):
        assert await hass.config_entries.async_reload(entry.entry_id)
        assert len(callbacks) == 1
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=2)
    await callbacks[0](START)
    saved = copies(cellar)
    assert list(saved) == ["2026-12-21.json.gz"]
    assert (
        gzip.decompress(next(iter(saved.values())))
        == Path(cellar.store.path).read_bytes()
    )
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert not callbacks
    await night(cellar, 1)
    assert copies(cellar) == saved


@pytest.mark.asyncio
async def test_no_rotation_without_verified_copy(wine_server, monkeypatch):
    from custom_components.wine_manager import nightly

    _, entry, _ = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=6)
    for i in range(3):
        await night(cellar, i)
    saved = copies(cellar)
    assert len(saved) == 3
    cellar.uncertain = True
    await night(cellar, 3)
    cellar.uncertain = False
    assert copies(cellar) == saved

    def fail(*args, **kwargs):
        raise OSError("test")

    monkeypatch.setattr(nightly, "write_utf8_file_atomic", fail)
    await night(cellar, 4)
    assert copies(cellar) == saved

    def incomplete(path, *args, **kwargs):
        Path(path).write_bytes(b"partial")

    monkeypatch.setattr(nightly, "write_utf8_file_atomic", incomplete)
    await night(cellar, 5)
    assert copies(cellar) == saved


@pytest.mark.asyncio
async def test_bad_copy_does_not_block_an_older_restore(wine_server, backup_client):
    hass, entry, _ = wine_server
    session, endpoint = backup_client
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=2)
    await night(cellar, 0)
    await night(cellar, 1)
    latest = cellar.backups.folder / "2026-12-22.json.gz"
    await hass.async_add_executor_job(latest.write_bytes, b"broken")
    key, rack = next(iter(cellar.data["wines"])), next(iter(cellar.data["racks"]))
    await change(cellar, "drink", id=key, rack=rack, quantity=2)
    url = f"{endpoint}?revision={cellar.data['revision']}&action=replace&day="
    assert (await session.post(url + "2026-12-22")).status == 400
    assert total(cellar.data) == 0
    assert (await session.post(url + "2026-12-21")).status == 200
    assert total(cellar.data) == 2


@pytest.mark.asyncio
async def test_private_snapshot_without_a_plan(wine_server, backup_client):
    import json

    _, entry, _ = wine_server
    session, endpoint = backup_client
    cellar = entry.runtime_data
    key, _ = await populated(cellar)
    await night(cellar, 0)
    path = cellar.backups.folder / "2026-12-21.json.gz"
    doc = json.loads(gzip.decompress(path.read_bytes()))
    assert doc["data"]["wines"] == cellar.data["wines"]
    original = doc["data"]["wines"][key].copy()
    doc["data"]["wines"][key]["source_url"] = "https://domaine.example/vin"
    layout = doc["data"].pop("cabinets")
    doc["data"]["history"][0].update(action="import", source=WINE)
    path.write_bytes(gzip.compress(json.dumps(doc).encode()))
    url = f"{endpoint}?day=2026-12-21&action=replace&revision={cellar.data['revision']}"
    result = await session.post(url)
    assert result.status == 200 and "photos" not in await result.json()
    assert cellar.data["wines"][key] == original
    assert cellar.data["history"][0]["action"] == "add"
    assert cellar.data["cabinets"] == layout
    assert cellar.data == await cellar.store.async_load()
    for i in (1, 2, 3):
        await night(cellar, i)
    assert not path.exists()
    assert (await session.post(url)).status == 400


@pytest.mark.asyncio
async def test_protect_previous_files_after_disk_loss(wine_server):
    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=6)
    await night(cellar, 0)
    saved = copies(cellar)
    store = Path(cellar.store.path)
    await hass.async_add_executor_job(store.unlink)
    await night(cellar, 1)
    assert not await hass.config_entries.async_reload(entry.entry_id)
    assert copies(cellar) == saved
    # A local copy can restore the store even if HA cannot load the panel.
    await hass.async_add_executor_job(
        store.write_bytes, gzip.decompress(next(iter(saved.values())))
    )
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert entry.runtime_data.data == cellar.data


@pytest.mark.asyncio
async def test_stale_nightly_preview(wine_server, backup_client):
    _, entry, _ = wine_server
    session, endpoint = backup_client
    cellar = entry.runtime_data
    key, racks = await populated(cellar)
    await night(cellar, 0)
    url = f"{endpoint}?revision={cellar.data['revision']}&day="
    assert (await session.post(url + "../bad")).status == 400
    result = await (await session.post(url + "2026-12-21")).json()
    assert result["bottles"] == 32 and "missing" not in result
    await change(cellar, "drink", id=key, rack=racks[1], quantity=1)
    assert (await session.post(url + "2026-12-21&action=replace")).status == 400
    assert total(cellar.data) == 31
    url = f"{endpoint}?revision={cellar.data['revision']}&day=2026-12-21&action=replace"
    assert (await session.post(url)).status == 200
    assert total(cellar.data) == 32 and "image" not in cellar.data["wines"][key]


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(320, "dark"), (1440, "light")], indirect=True)
async def test_restore_night_in_panel(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=6)
    key, rack = next(iter(cellar.data["wines"])), next(iter(cellar.data["racks"]))
    for i in range(3):
        await night(cellar, i)
        await change(cellar, "drink", id=key, rack=rack, quantity=2)
    assert total(cellar.data) == 0
    panel = await open_panel(page, hass, url)
    dialog = panel.locator(".wine-dialog")
    await panel.get_by_role("button", name="Réglages").click()
    await dialog.get_by_role("button", name="Outils de la cave").click()
    await dialog.get_by_role("button", name="Sauvegardes automatiques").click()
    dates = dialog.locator(".nightly")
    await expect(dates.get_by_role("button")).to_have_count(3)
    await expect(dates.get_by_role("button").first).to_have_accessible_name(
        "23 décembre 2026"
    )
    await expect(dialog.locator("input[type=file]")).to_have_count(0)
    await expect(dialog.get_by_text("Copie du 23 décembre 2026")).to_be_visible()
    await expect(dialog.locator(".scan-stock strong").first).to_have_text("2")
    await expect(dialog.locator(".scan-stock span")).to_have_count(0)
    await dialog.locator("ha-switch").click()
    await dates.get_by_role("button", name="21 décembre 2026").press("Enter")
    await expect(dialog.get_by_text("Copie du 21 décembre 2026")).to_be_visible()
    assert total(cellar.data) == 0
    await expect(dialog.locator(".scan-stock strong").first).to_have_text("6")
    await check_width(panel)
    send = dialog.get_by_role("button", name="Restaurer", exact=True)
    await expect(send).to_be_disabled()
    await dialog.locator("ha-switch").click()
    await send.press("Enter")
    await expect(dialog).to_have_count(0)
    await expect(panel.locator(".totals strong").first).to_have_text("6")
    assert total(cellar.data) == 6 and len(cellar.data["history"]) == 1


@pytest.mark.asyncio
async def test_backups_empty_and_retry(wine_server, page):
    hass, _, url = wine_server
    panel = await open_panel(page, hass, url)
    dialog = panel.locator(".wine-dialog")
    await page.route(
        "**/wine_manager/backup?nightly=1",
        lambda route: route.fulfill(status=503),
        times=1,
    )
    await panel.get_by_role("button", name="Réglages").click()
    await dialog.get_by_role("button", name="Outils de la cave").click()
    await dialog.get_by_role("button", name="Sauvegardes automatiques").click()
    send = dialog.get_by_role("button", name="Restaurer", exact=True)
    await expect(
        dialog.get_by_text("Impossible de charger les sauvegardes.")
    ).to_be_visible()
    await expect(send).to_be_disabled()
    await dialog.get_by_role("button", name="Réessayer").click()
    await expect(
        dialog.get_by_text("Aucune sauvegarde disponible", exact=False)
    ).to_be_visible()
    await expect(send).to_be_disabled()
    await page.keyboard.press("Escape")
    await expect(dialog).to_have_count(0)


@pytest.mark.asyncio
async def test_backups_bad_copy_and_changed_stock(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=3)
    await night(cellar, 0)
    await night(cellar, 1)
    latest = cellar.backups.folder / "2026-12-22.json.gz"
    await hass.async_add_executor_job(latest.write_bytes, b"broken")
    panel = await open_panel(page, hass, url)
    dialog = panel.locator(".wine-dialog")
    await panel.get_by_role("button", name="Réglages").click()
    await dialog.get_by_role("button", name="Outils de la cave").click()
    await dialog.get_by_role("button", name="Sauvegardes automatiques").click()
    send = dialog.get_by_role("button", name="Restaurer", exact=True)
    await expect(
        dialog.get_by_text("Sauvegarde illisible.", exact=False)
    ).to_be_visible()
    await expect(send).to_be_disabled()
    await dialog.get_by_role("button", name="21 décembre 2026").click()
    await expect(dialog.locator(".scan-stock strong").first).to_have_text("3")
    await dialog.locator("ha-switch").click()
    await change(
        cellar,
        "drink",
        id=next(iter(cellar.data["wines"])),
        rack=next(iter(cellar.data["racks"])),
        quantity=1,
    )
    await send.click()
    await expect(dialog.get_by_text("La cave a changé.", exact=False)).to_be_visible()
    await expect(send).to_be_disabled()
    await expect(dialog.locator(".scan-stock")).to_have_count(0)
    await dialog.get_by_role("button", name="Annuler").click()
    await expect(dialog).to_have_count(0)
    assert total(cellar.data) == 2
