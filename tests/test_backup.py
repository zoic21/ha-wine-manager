"""Portable cave, real HA endpoints, storage and browser downloads."""

import json
from copy import deepcopy
from unittest.mock import AsyncMock

import probatio as vol
import pytest
from homeassistant.exceptions import HomeAssistantError
from playwright.async_api import expect
from test_cellar import WINE, change, example
from test_panel import check_width, open_panel


async def populated(cellar):
    key, racks = await example(cellar)
    await change(cellar, "drink", id=key, rack=racks[1], quantity=1)
    await change(cellar, "add", id=key, rack=racks[1], quantity=1, price=14.75)
    await change(
        cellar, "create", rack=racks[2], wine=dict(WINE, vintage=2016), quantity=1
    )
    await change(cellar, "undo")
    wine = dict(WINE, decant="Carafer une heure", remark="Découvert à Lyon\nEn famille")
    await change(cellar, "edit", id=key, wine=wine)
    return key, racks


@pytest.mark.asyncio
async def test_roundtrip(wine_server, backup_client):
    hass, entry, _ = wine_server
    session, endpoint = backup_client
    cellar = entry.runtime_data
    key, racks = await populated(cellar)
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
    response = await session.get(endpoint)
    assert response.status == 200 and response.content_type == "application/json"
    assert response.headers["Cache-Control"] == "no-store"
    raw = await response.read()
    assert response.headers["Content-Disposition"].endswith('.json"')
    doc = json.loads(raw)
    assert doc["version"] == 2 and doc["format"] == "wine_manager"
    assert doc["wines"][key]["decant"] == "Carafer une heure"
    assert doc["wines"][key]["remark"] == "Découvert à Lyon\nEn famille"
    assert "source_url" not in doc["wines"][key]
    # An existing v2 export still restores, without copying the retired URL.
    doc["wines"][key]["source_url"] = "https://domaine.example/vin"
    raw = json.dumps(doc).encode()
    assert all("image" not in wine for wine in doc["wines"].values())
    assert all("user" not in move and "revision" not in move for move in doc["history"])
    assert before == cellar.data
    await change(cellar, "drink", id=key, rack=racks[1], quantity=1)
    revision = cellar.data["revision"]
    url = f"{endpoint}?revision={revision}"
    preview = await (await session.post(url, data=raw)).json()
    assert preview["replace"] and preview["bottles"] == 31 and "photos" not in preview
    assert (await session.post(url + "&action=restore", data=raw)).status == 400
    assert cellar.data["revision"] == revision
    assert (await session.post(url + "&action=replace", data=raw)).status == 200
    assert (await session.post(url + "&action=replace", data=raw)).status == 400
    assert await hass.config_entries.async_reload(entry.entry_id)
    current = entry.runtime_data
    assert current.data["revision"] == revision + 1
    assert current.snapshot()["wines"][key]["rating"] == 3.5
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


@pytest.mark.asyncio
async def test_invalid_export_preserves_cave(wine_server, backup_client, monkeypatch):
    from custom_components.wine_manager import backup

    _, entry, _ = wine_server
    session, endpoint = backup_client
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=3)
    saved = deepcopy(cellar.data)
    raw = await (await session.get(endpoint)).read()
    doc = json.loads(raw)
    key, rack = next(iter(doc["wines"])), next(iter(doc["racks"]))
    wine = doc["wines"][key]
    invalid = [
        b"bad json",
        b"PK\x03\x04",
        b"[]",
        b"null",
        b"{}",
        b'{"wines": [42]}',
        json.dumps({"format": "foreign", "wines": {}}).encode(),
        json.dumps(dict(doc, version=1)),
        json.dumps(dict(doc, version=3)),
        json.dumps({k: v for k, v in doc.items() if k != "cabinets"}),
        json.dumps({k: v for k, v in dict(doc, version=1).items() if k != "cabinets"}),
        json.dumps(dict(doc, history=[dict(doc["history"][0], action="import")])),
        json.dumps(dict(doc, history=[dict(doc["history"][0], source=WINE)])),
        json.dumps(dict(doc, wines={key: dict(wine, image="old.jpg")})),
        json.dumps(dict(doc, history=[])),
        json.dumps(dict(doc, history=[dict(doc["history"][0], tasting={"rating": 4})])),
        json.dumps(dict(doc, history=[dict(doc["history"][0], date="wrong")])),
        json.dumps(dict(doc, racks={rack: {"name": "Rangée", "capacity": 1}})),
        json.dumps(dict(doc, wines={key: dict(wine, stock={rack: -1})})),
        json.dumps(dict(doc, wines={key: dict(wine, stock={rack: 4})})),
    ]
    for payload in invalid:
        response = await session.post(
            endpoint + "?revision=1&action=replace", data=payload
        )
        assert response.status == 400, await response.text()
    assert saved == cellar.data == await cellar.store.async_load()

    monkeypatch.setattr(backup, "MAX_JSON", len(raw) - 1)
    assert (await session.get(endpoint)).status == 409
    url = endpoint + "?revision=1&action=replace"
    assert (await session.post(url, data=raw)).status == 400

    async def chunks():
        yield raw[:-1]
        yield raw[-1:]

    assert (await session.post(url, data=chunks())).status == 400
    assert saved == cellar.data == await cellar.store.async_load()


@pytest.mark.asyncio
async def test_existing_journal_is_upgraded_only_in_local_storage(
    wine_server, backup_client
):
    hass, entry, _ = wine_server
    session, endpoint = backup_client
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=5)
    (key,) = cellar.data["wines"]
    (rack,) = cellar.data["racks"]
    await change(cellar, "drink", id=key, rack=rack, quantity=2)
    original = await cellar.store.async_load()
    original["history"][0].update(action="import", source=WINE)
    original["history"][1].update(action="gift")
    await cellar.store.async_save(original)
    assert await hass.config_entries.async_reload(entry.entry_id)
    cellar = entry.runtime_data
    assert cellar.data["wines"] == original["wines"]
    assert cellar.data["wines"][key]["stock"] == {rack: 3}
    assert [m["action"] for m in cellar.data["history"]] == ["add", "out"]
    assert [m["date"] for m in cellar.data["history"]] == [
        m["date"] for m in original["history"]
    ]
    assert cellar.data == await cellar.store.async_load()
    with pytest.raises(ValueError, match="annulé"):
        await change(cellar, "undo")
    with pytest.raises(ValueError, match="notée"):
        await change(cellar, "taste", id=key, movement=1, tasting={"rating": 4})
    with pytest.raises(vol.Invalid):
        await change(cellar, "edit", id=key, wine=dict(WINE, image="1" * 32))
    doc = await (await session.get(endpoint)).json()
    assert doc["version"] == 2 and "source" not in doc["history"][0]
    url = f"{endpoint}?revision={cellar.data['revision']}&action=replace"
    for index, action in enumerate(("import", "gift")):
        old = deepcopy(doc)
        old["history"][index]["action"] = action
        assert (await session.post(url, json=old)).status == 400
    assert (await session.post(url, json=doc)).status == 200
    assert cellar.data["wines"] == original["wines"]


@pytest.mark.asyncio
async def test_upgrade_preserves_original_if_write_fails(wine_server, monkeypatch):
    _, entry, _ = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=2)
    legacy = await cellar.store.async_load()
    original = deepcopy(legacy["wines"])
    next(iter(legacy["wines"].values()))["source_url"] = "https://domaine.example/vin"
    layout = legacy.pop("cabinets")
    legacy["history"][0].update(action="import", source=WINE)
    await cellar.store.async_save(legacy)
    with monkeypatch.context() as patch:
        patch.setattr(cellar.store, "async_save", AsyncMock(side_effect=OSError))
        with pytest.raises(OSError):
            await cellar.load()
        assert await cellar.store.async_load() == legacy
    await cellar.load()
    assert cellar.data["cabinets"] == layout
    assert cellar.data["wines"] == original
    assert cellar.data["history"][0]["action"] == "add"
    assert cellar.data == await cellar.store.async_load()
    with pytest.raises(ValueError, match="annulé"):
        await change(cellar, "undo")
    with monkeypatch.context() as patch:
        save = AsyncMock()
        patch.setattr(cellar.store, "async_save", save)
        await cellar.load()
        save.assert_not_awaited()


@pytest.mark.asyncio
async def test_restore_empty_and_capacity(wine_server, backup_client):
    hass, entry, _ = wine_server
    session, endpoint = backup_client
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=3)
    raw = await (await session.get(endpoint)).read()
    empty = dict(
        cellar.data,
        history=[],
        racks={},
        wines={},
        cabinets=[{"name": "Rack 1", "shelves": []}],
    )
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
    await populated(cellar)
    raw = await (await session.get(endpoint)).read()
    url = f"{endpoint}?revision={cellar.data['revision']}&action=replace"
    previous = deepcopy(cellar.data)
    with monkeypatch.context() as patch:
        patch.setattr(cellar.store, "async_save", AsyncMock(side_effect=OSError))
        assert (await session.post(url, data=raw)).status == 500
        assert cellar.data == previous == await cellar.store.async_load()
    with monkeypatch.context() as patch:
        patch.setattr(
            cellar.store, "async_load", AsyncMock(side_effect=HomeAssistantError)
        )
        assert (await session.post(url, data=raw)).status == 500
        assert cellar.uncertain and cellar.data == previous
        assert (await session.get(endpoint)).status == 409
        assert (await session.post(url, data=raw)).status == 500
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert entry.runtime_data.data["wines"] == previous["wines"]
    assert entry.runtime_data.data["revision"] == previous["revision"] + 1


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
    await dialog.get_by_role("button", name="Outils de la cave").click()
    async with page.expect_download() as downloading:
        await dialog.get_by_role("button", name="Exporter la cave").click()
    download = await downloading.value
    assert download.suggested_filename.startswith("wine-manager-")
    assert download.suggested_filename.endswith(".json")
    payload = (await download.path()).read_bytes()
    assert json.loads(payload)["wines"] == cellar.data["wines"]
    source = {
        "name": "Cave familiale " + "é" * 90 + ".json",
        "mimeType": "application/json",
        "buffer": payload,
    }

    async def preview():
        await dialog.get_by_role("button", name="Importer la cave").click()
        await expect(dialog.locator("input[type=file]")).to_have_attribute(
            "accept", ".json,application/json"
        )
        await expect(dialog.locator(".nightly")).to_have_count(0)
        await dialog.locator("input[type=file]").set_input_files(source)
        await expect(dialog.locator(".scan-stock strong")).to_have_text(
            ["3", "1", "1", "1"]
        )
        await expect(dialog.locator(".scan-stock span")).to_be_visible()
        await expect(dialog.get_by_text("Photos", exact=False)).to_have_count(0)
        await check_width(panel)

    await preview()
    send = dialog.get_by_role("button", name="Remplacer", exact=True)
    await expect(send).to_be_disabled()
    await page.keyboard.press("Escape")
    await expect(dialog).to_have_count(0)
    assert cellar.data["revision"] == 1
    await settings.click()
    await dialog.get_by_role("button", name="Outils de la cave").click()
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


@pytest.mark.asyncio
async def test_restore_keeps_validated_country_and_requires_a_name(
    wine_server, backup_client
):
    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    session, endpoint = backup_client
    await change(cellar, "create", wine=WINE, quantity=2)
    original = cellar.data
    doc = await (await session.get(endpoint)).json()
    key = next(iter(doc["wines"]))
    url = endpoint + "?revision=1&action=replace"
    doc["wines"][key].update(producer="   ", wine="  ")
    assert (await session.post(url, json=doc)).status == 400
    assert await cellar.store.async_load() == original
    doc["wines"][key].update(producer="Domaine du Val", country=" fr ", score_meat=73)
    assert (await session.post(url, json=doc)).status == 200
    assert await hass.config_entries.async_reload(entry.entry_id)
    cellar = entry.runtime_data
    assert cellar.snapshot()["wines"][key]["country"] == "FR"
    assert (await cellar.store.async_load())["wines"][key]["country"] == "FR"
    await change(cellar, "edit", id=key, wine={**WINE, "country": "FR", "price": 28})
    assert (await (await session.get(endpoint)).json())["wines"][key][
        "score_meat"
    ] == 73


@pytest.mark.asyncio
async def test_empty_plan_still_needs_confirmation_if_customized(
    wine_server, backup_client
):
    _, entry, _ = wine_server
    session, endpoint = backup_client
    cellar = entry.runtime_data
    doc = await (await session.get(endpoint)).json()
    assert doc["version"] == 2 and doc["cabinets"] == [
        {"name": "Rack 1", "shelves": []}
    ]
    assert not (await (await session.post(endpoint + "?revision=0", json=doc)).json())[
        "replace"
    ]
    await change(cellar, "layout", cabinets=[{"name": "Mes vins", "shelves": []}])
    assert (
        await session.post(endpoint + "?revision=1&action=restore", json=doc)
    ).status == 400
    assert cellar.data["cabinets"][0]["name"] == "Mes vins"


@pytest.mark.asyncio
async def test_restored_numbered_shelf(wine_server, backup_client):
    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    session, endpoint = backup_client
    await change(cellar, "create", wine=WINE, quantity=1)
    await change(cellar, "rack", name="2")
    first, second = cellar.data["racks"]
    backup = await (await session.get(endpoint)).json()
    assert backup["version"] == 2
    backup["racks"][first]["name"] = " 1 "
    backup["cabinets"].append({"name": "Autre", "shelves": []})
    result = await session.post(endpoint + "?revision=2&action=replace", json=backup)
    assert result.status == 200
    before = await cellar.store.async_load()
    assert before["revision"] == 3
    for args in ({}, {"id": second}):
        with pytest.raises(ValueError, match="existe déjà"):
            await change(cellar, "rack", name="Clayette 1", **args)
        assert before == cellar.data == await cellar.store.async_load()
    await change(cellar, "rack", name="Clayette 1", cabinet=1)
    assert cellar.data["racks"][first]["name"] == " 1 "
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert entry.runtime_data.data == cellar.data
