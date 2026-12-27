"""Portable cave, real HA endpoints, storage, photos and browser downloads."""

import json
from copy import deepcopy
from io import BytesIO
from unittest.mock import AsyncMock
from zipfile import ZipFile

import pytest
from homeassistant.components import image_upload
from homeassistant.exceptions import HomeAssistantError
from playwright.async_api import expect
from test_cellar import WINE, change, example
from test_inventory import PHOTO
from test_panel import check_width, open_panel
from test_scan import SOURCE, photo


async def labelled(cellar):
    key, racks = await example(cellar)
    await change(cellar, "drink", id=key, rack=racks[1], quantity=1)
    cellar.data["history"][-1]["action"] = "gift"  # Legacy 1.0.0 backup.
    await change(cellar, "add", id=key, rack=racks[1], quantity=1, price=14.75)
    await change(
        cellar, "create", rack=racks[2], wine=dict(WINE, vintage=2016), quantity=1
    )
    await change(cellar, "undo")
    data = deepcopy(cellar.data)
    first, second, third = list(data["wines"].values())[:3]
    async with cellar.import_batch(data, None) as upload:
        first["source_url"] = SOURCE
        first["image"] = second["image"] = await upload(BytesIO(photo()))
        third["image"] = await upload(BytesIO(PHOTO["buffer"]), "image/png")
    return key, racks


@pytest.mark.asyncio
async def test_roundtrip(wine_server, backup_client):
    hass, entry, _ = wine_server
    session, endpoint = backup_client
    cellar = entry.runtime_data
    images = hass.data[image_upload.DOMAIN]
    key, racks = await labelled(cellar)
    await change(
        cellar, "move", id=key, rack=racks[1], destination=racks[3], quantity=1
    )
    await change(cellar, "drink", id=key, rack=racks[3], quantity=1)
    await change(
        cellar,
        "taste",
        id=key,
        movement=len(cellar.data["history"]) - 1,
        tasting={"rating": 3.5, "notes": "Fruité"},
    )
    before = deepcopy(cellar.data)
    old = set(images.data)
    response = await session.get(endpoint)
    assert response.status == 200 and response.content_type == "application/zip"
    assert response.headers["Cache-Control"] == "no-store"
    raw = await response.read()
    with ZipFile(BytesIO(raw)) as archive:
        doc = json.loads(archive.read("cave.json"))
        assert doc["version"] == 1 and len(archive.namelist()) == 3
        assert archive.read(doc["wines"][key]["image"]) == photo()
        assert doc["wines"][key]["source_url"] == SOURCE
        assert all(
            "user" not in move and "revision" not in move for move in doc["history"]
        )
    assert before == cellar.data
    await change(cellar, "drink", id=key, rack=racks[1], quantity=1)
    revision = cellar.data["revision"]
    url = f"{endpoint}?revision={revision}"
    preview = await (await session.post(url, data=raw)).json()
    assert preview["replace"] and preview["bottles"] == 31 and preview["photos"] == 2
    assert (await session.post(url + "&action=restore", data=raw)).status == 400
    assert set(images.data) == old and cellar.data["revision"] == revision
    assert (await session.post(url + "&action=replace", data=raw)).status == 200
    assert (await session.post(url + "&action=replace", data=raw)).status == 400
    assert await hass.config_entries.async_reload(entry.entry_id)
    current = entry.runtime_data
    assert current.data["revision"] == revision + 1
    assert current.snapshot()["wines"][key]["rating"] == 3.5
    assert len(images.data) == 2 and not old.intersection(images.data)
    for key, wine in before["wines"].items():
        if "image" in wine:
            wine["image"] = current.data["wines"][key]["image"]
            path = images.image_dir / wine["image"] / "original"
            assert await hass.async_add_executor_job(path.read_bytes) == archive_bytes(
                raw, doc["wines"][key]["image"]
            )
    for move in before["history"]:
        move.update(user=None, revision=0)
    before["revision"] = revision + 1
    assert before == current.data
    with pytest.raises(ValueError, match="annulé"):
        await change(current, "undo")
    await change(
        current,
        "drink",
        id=next(iter(current.data["wines"])),
        rack=racks[1],
        quantity=1,
    )
    await change(current, "undo")


def archive_bytes(raw, name):
    with ZipFile(BytesIO(raw)) as archive:
        return archive.read(name)


def pack(doc, extra=None):
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        archive.writestr("cave.json", json.dumps(doc))
        if extra:
            archive.writestr(*extra)
    return stream.getvalue()


@pytest.mark.asyncio
async def test_invalid_archive_preserves_cave(wine_server, backup_client):
    hass, entry, _ = wine_server
    session, endpoint = backup_client
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=3)
    saved = deepcopy(cellar.data)
    raw = await (await session.get(endpoint)).read()
    doc = json.loads(archive_bytes(raw, "cave.json"))
    key, rack = next(iter(doc["wines"])), next(iter(doc["racks"]))
    wine = doc["wines"][key]
    label = "photos/" + key + ".jpg"
    with_photo = dict(doc, wines={key: dict(wine, image=label)})
    invalid = [
        b"bad zip",
        pack({"format": "foreign"}),
        pack(dict(doc, version=2)),
        pack(dict(doc, history=[])),
        pack(dict(doc, history=[dict(doc["history"][0], tasting={"rating": 4})])),
        pack(dict(doc, history=[dict(doc["history"][0], date="wrong")])),
        pack(dict(doc, racks={rack: {"name": "Rangée", "capacity": 1}})),
        pack(dict(doc, wines={key: dict(wine, stock={rack: -1})})),
        pack(dict(doc, wines={key: dict(wine, source_url="javascript:alert(1)")})),
        pack(dict(doc, wines={key: dict(wine, stock={rack: 4})})),
        pack(dict(doc, wines={key: dict(wine, image="../label.jpg")})),
        pack(dict(doc, wines={key: dict(wine, image="0" * 32)})),
        pack(with_photo),
        pack(with_photo, (label, b"not a photo")),
        pack(with_photo, (label, photo()[:-1000])),
        pack(doc, ("other.txt", "extra")),
    ]
    for payload in invalid:
        response = await session.post(
            endpoint + "?revision=1&action=replace", data=payload
        )
        assert response.status == 400, await response.text()
    assert saved == cellar.data == await cellar.store.async_load()
    assert not hass.data[image_upload.DOMAIN].data


@pytest.mark.asyncio
async def test_missing_original_stops_export(wine_server, backup_client):
    _, entry, _ = wine_server
    session, endpoint = backup_client
    cellar = entry.runtime_data
    await change(cellar, "create", wine=dict(WINE, image="1" * 32), quantity=1)
    response = await session.get(endpoint)
    assert response.status == 409 and WINE["wine"] in (await response.json())["message"]
    assert cellar.data == await cellar.store.async_load()


@pytest.mark.asyncio
async def test_restore_empty_and_capacity(wine_server, backup_client):
    hass, entry, _ = wine_server
    session, endpoint = backup_client
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=3)
    raw = await (await session.get(endpoint)).read()
    empty = dict(cellar.data, history=[], racks={}, wines={})
    async with cellar.lock:
        await cellar.commit(empty)
    hass.config_entries.async_update_entry(entry, options={"capacity": 2})
    url = endpoint + "?revision=2&action=restore"
    result = await session.post(url, data=raw)
    assert result.status == 400 and "capacité" in (await result.json())["message"]
    assert cellar.data == empty
    hass.config_entries.async_update_entry(entry, options={"capacity": 3})
    assert (await session.post(url, data=raw)).status == 200
    assert len(cellar.data["wines"]) == 1 and entry.options["capacity"] == 3


@pytest.mark.asyncio
async def test_permissions_and_failed_write(wine_server, backup_client, monkeypatch):
    hass, entry, url = wine_server
    session, endpoint = backup_client
    cellar = entry.runtime_data
    guest = await hass.auth.async_create_user("Guest", group_ids=["system-users"])
    token = await hass.auth.async_create_refresh_token(guest, client_id=url + "/")
    headers = {"Authorization": "Bearer " + hass.auth.async_create_access_token(token)}
    assert (await session.get(endpoint, headers=headers)).status in (401, 403)
    assert (await session.post(endpoint, headers=headers)).status in (401, 403)
    assert (await session.get(endpoint + "?nightly=1", headers=headers)).status in (
        401,
        403,
    )
    url = f"{endpoint}?revision=0&day=2026-12-24&action=restore"
    assert (await session.post(url, headers=headers)).status in (401, 403)
    await labelled(cellar)
    raw = await (await session.get(endpoint)).read()
    url = f"{endpoint}?revision={cellar.data['revision']}&action=replace"
    images = hass.data[image_upload.DOMAIN]
    previous = set(images.data)
    with monkeypatch.context() as patch:
        patch.setattr(cellar.store, "async_save", AsyncMock(side_effect=OSError))
        assert (await session.post(url, data=raw)).status == 500
        assert set(images.data) == previous
    with monkeypatch.context() as patch:
        patch.setattr(
            cellar.store, "async_load", AsyncMock(side_effect=HomeAssistantError)
        )
        assert (await session.post(url, data=raw)).status == 500
        assert len(images.data) == 4 and previous.issubset(images.data)
        assert (await session.get(endpoint)).status == 409
        assert (await session.post(url, data=raw)).status == 500
    assert await hass.config_entries.async_reload(entry.entry_id)
    for wine in entry.runtime_data.data["wines"].values():
        if "image" in wine:
            assert wine["image"] in images.data and wine["image"] not in previous


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(320, "dark"), (1440, "light")], indirect=True)
async def test_backup_panel(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=3)
    panel = await open_panel(page, hass, url)
    dialog = panel.locator(".wine-dialog")
    settings = panel.get_by_role("button", name="Réglages")
    await settings.click()
    async with page.expect_download() as downloading:
        await dialog.get_by_role("button", name="Exporter la cave").click()
    download = await downloading.value
    assert download.suggested_filename.startswith("wine-manager-")
    payload = (await download.path()).read_bytes()
    source = {
        "name": "Cave familiale " + "é" * 90 + ".zip",
        "mimeType": "application/zip",
        "buffer": payload,
    }

    async def preview():
        await dialog.get_by_role("button", name="Importer la cave").click()
        await dialog.locator("input[type=file]").set_input_files(source)
        await expect(dialog.locator(".scan-stock strong").first).to_have_text("3")
        await check_width(panel)

    await preview()
    send = dialog.get_by_role("button", name="Remplacer", exact=True)
    await expect(send).to_be_disabled()
    await page.keyboard.press("Escape")
    await expect(dialog).to_have_count(0)
    assert cellar.data["revision"] == 1
    await settings.click()
    await preview()
    key, rack = next(iter(cellar.data["wines"])), next(iter(cellar.data["racks"]))
    await change(cellar, "drink", id=key, rack=rack, quantity=1)
    await dialog.locator("ha-switch").click()
    await send.click()
    await expect(dialog.get_by_text("La cave a changé.", exact=False)).to_be_visible()
    await dialog.locator("input[type=file]").set_input_files(source)
    await expect(send).to_be_disabled()
    await dialog.locator("ha-switch").click()
    await send.press("Enter")
    await expect(dialog).to_have_count(0)
    await expect(panel.locator(".totals strong").first).to_have_text("3")
    assert cellar.data["revision"] == 3
