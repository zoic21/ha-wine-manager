"""Migrate a synthetic Wine Tracker v1 backup through Home Assistant."""

import json
from io import BytesIO
from unittest.mock import AsyncMock
from zipfile import ZIP_DEFLATED, ZipFile

import aiohttp
import pytest
from homeassistant.components import image_upload
from homeassistant.exceptions import HomeAssistantError
from playwright.async_api import expect
from test_cellar import change
from test_panel import check_width, open_panel
from test_scan import photo

ROW = {
    "name": "La Côte",
    "year": 2021,
    "type": "Weisswein",
    "quantity": 3,
    "rating": 4,
    "notes": "Frais",
    "producer": "Les Vignes",
    "price": 13.5,
    "location": "Étage 1",
    "bottle_format": 0.375,
    "grape": "Chardonnay",
    "drink_from": 2024,
    "drink_until": 2029,
    "food_pairings": '["Poisson", "Amandes"]',
    "image": "label.jpg",
}
CSV = b"\xef\xbb\xbfname,producer,year,type,quantity,bottle_format,price,location,rating\r\nBrut,Maison,,Schaumwein,4,0.75,10,,0\r\n"


def backup(*rows):
    data = BytesIO()
    with ZipFile(data, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr(
            "manifest.json", json.dumps({"schema_version": 1, "wine_count": len(rows)})
        )
        archive.writestr("wines.json", json.dumps(rows))
        archive.writestr("timeline.json", '[{"action": "drink", "quantity": 1}]')
        archive.writestr("images/label.jpg", photo())
        archive.writestr("wines.csv", CSV)
    return data.getvalue()


@pytest.mark.asyncio
async def test_import_uncertain_write_preserves_photo(wine_server, monkeypatch):
    from custom_components.wine_manager.cellar import UnconfirmedWrite
    from custom_components.wine_manager.tracker import build_plan, save

    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    data = cellar.draft(0)
    _, photos = build_plan(data, BytesIO(backup(ROW)), False, None, "admin")
    monkeypatch.setattr(
        cellar.store, "async_load", AsyncMock(side_effect=HomeAssistantError)
    )
    with pytest.raises(UnconfirmedWrite):
        await save(cellar, data, photos, None)
    assert await hass.config_entries.async_reload(entry.entry_id)
    (wine,) = entry.runtime_data.data["wines"].values()
    assert wine["image"] in hass.data[image_upload.DOMAIN].data
    assert sum(wine["stock"].values()) == 3


@pytest.mark.asyncio
async def test_edit_preserves_shared_and_unmanaged_images(wine_server):
    from custom_components.wine_manager.tracker import build_plan, save

    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    images = hass.data[image_upload.DOMAIN]
    data = cellar.draft(0)
    _, photos = build_plan(data, BytesIO(backup(ROW)), False, None, "admin")
    await save(cellar, data, photos, None)
    (first,) = cellar.data["wines"]
    wine = cellar.data["wines"][first].copy()
    (rack,) = wine.pop("stock")
    await change(cellar, "create", wine=dict(wine, vintage=2020), rack=rack, quantity=1)
    image = wine.pop("image")
    await change(cellar, "edit", id=first, wine=wine)
    assert image in images.data
    # Images uploaded before the ownership marker must also be kept.
    images.data[image]["name"] = "etiquette.jpg"
    _, second = cellar.data["wines"]
    await change(cellar, "edit", id=second, wine=dict(wine, vintage=2020))
    assert image in images.data


def test_large_csv_groups_locations_and_skips_reimport():
    from custom_components.wine_manager.tracker import build_plan

    data = {"racks": {}, "wines": {}, "history": [], "revision": 0}
    csv = "name,quantity,location\n" + "".join(
        f"Clos {i},1,Haut\nClos {i},2,Bas\n" for i in range(1000)
    )
    summary, _ = build_plan(data, BytesIO(csv.encode()), False, None, "admin")
    assert summary["count"] == 1000 and summary["bottles"] == 3000
    assert all(sorted(w["stock"].values()) == [1, 2] for w in data["wines"].values())
    again, _ = build_plan(data, BytesIO(csv.encode()), False, None, "admin")
    assert again["duplicates"] == 2000 and again["bottles"] == 0
    assert len(data["history"]) == 2000


@pytest.mark.asyncio
async def test_import(wine_server, monkeypatch):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    images = hass.data[image_upload.DOMAIN]

    async def auth(group):
        user = await hass.auth.async_create_user("Test", group_ids=[group])
        token = await hass.auth.async_create_refresh_token(user, client_id=url + "/")
        return {"Authorization": "Bearer " + hass.auth.async_create_access_token(token)}

    admin = await auth("system-admin")
    guest = await auth("system-users")
    await change(cellar, "rack", name="Étage 1", capacity=4)
    endpoint = url + "/api/wine_manager/import?revision="
    batch = backup(
        dict(ROW, image="missing.jpg"),
        dict(ROW, location="Autre", quantity=1),
        dict(ROW, bottle_format=1.5, location="Autre", image="../label.jpg"),
        dict(ROW, quantity=0),
    )
    async with aiohttp.ClientSession() as session:

        async def send(payload, query="1&confirm=1", headers=admin):
            return await session.post(endpoint + query, data=payload, headers=headers)

        assert (await send(batch, headers=guest)).status in (401, 403)
        for invalid in (
            b"PKbad",
            b"unrelated",
            b"name,quantity,price\r\nBrut,1,13,5\r\n",
            backup(dict(ROW, bottle_format=0)),
            backup(ROW, dict(ROW, year=2020, quantity=-1)),
            backup(ROW, ROW),
        ):
            assert (await send(invalid)).status == 400
        preview = await send(batch, "1")
        assert preview.status == 200, await preview.text()
        summary = await preview.json()
        assert summary["count"] == 2 and summary["bottles"] == 7
        assert len(summary["sample"]) == 2
        first = summary["sample"][0]
        assert first["producer"] == "Les Vignes"
        assert first["quantity"] == 4 and first["rack"] == "2 clayettes"
        assert summary["photos"] == summary["missing"] == summary["empty"] == 1
        assert not cellar.data["wines"] and not images.data
        with monkeypatch.context() as patch:
            patch.setattr(cellar.store, "async_save", AsyncMock(side_effect=OSError))
            assert (await send(batch)).status == 500
            assert not images.data and not cellar.data["wines"]
        response = await send(batch, "1&confirm=1&prices=1")
        assert response.status == 200, await response.text()
        assert len(images.data) == 1
        assert (await send(batch)).status == 400
        skipped = await send(batch, "2&confirm=1")
        assert (await skipped.json())["duplicates"] == 3
        assert cellar.data["revision"] == 2 and len(images.data) == 1
        assert len(cellar.data["history"]) == 3
        move = cellar.data["history"][-1]
        assert move["action"] == "import"
        with pytest.raises(ValueError):
            await cellar.update(2, {"action": "undo"}, move["user"])
        assert (await send(CSV, "2&confirm=1")).status == 200

    assert await hass.config_entries.async_reload(entry.entry_id)
    data = entry.runtime_data.data
    small, large, brut = data["wines"].values()
    assert small["format"] == 37.5 and list(small["stock"].values()) == [3, 1]
    assert small["price"] == 13.5 and small["rating"] == 4
    assert small["pairing"] == "Poisson, Amandes" and small["color"] == "Blanc"
    assert small["image"] in images.data and small["end"] == 2029
    assert large["format"] == 150 and "image" not in large
    assert brut["color"] == "Bulles" and not {
        "vintage",
        "price",
        "rating",
    }.intersection(brut)
    assert data["racks"][next(iter(brut["stock"]))]["name"] == "À ranger"


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(360, "dark"), (1440, "light")], indirect=True)
async def test_import_panel(wine_server, page):
    hass, entry, url = wine_server
    panel = await open_panel(page, hass, url)
    dialog = panel.locator(".wine-dialog")
    source = {
        "name": "wine-tracker-export-2026-12-26-160045.zip",
        "mimeType": "application/zip",
        "buffer": backup(
            ROW, dict(ROW, name="Les vignes du coteau", location="Étage 2", quantity=2)
        ),
    }

    async def preview():
        await panel.get_by_role("button", name="Réglages").click()
        await dialog.get_by_role("button", name="Importer Wine Tracker").click()
        field = dialog.locator("input[type=file]")
        await field.set_input_files(source)

    await preview()
    send = dialog.get_by_role("button", name="Importer", exact=True)
    await expect(send).to_be_enabled()
    await expect(dialog.locator(".scan-stock strong").first).to_have_text("5")
    first = dialog.locator(".tracker-sample .line").first
    await expect(first).to_contain_text("Les Vignes · La Côte 2021")
    await expect(first.locator("small")).to_have_text("Blanc · Étage 1")
    assert not entry.runtime_data.data["wines"]
    await check_width(panel)
    await page.keyboard.press("Escape")
    await expect(dialog).to_have_count(0)
    assert not entry.runtime_data.data["wines"]
    await preview()
    await expect(send).to_be_enabled()
    await dialog.locator("ha-switch").click()
    await send.click()
    await expect(dialog).to_have_count(0)
    await expect(panel.locator(".totals strong").first).to_have_text("5")
    assert len(entry.runtime_data.data["wines"]) == 2
    assert all(w["price"] == 13.5 for w in entry.runtime_data.data["wines"].values())
    await preview()
    await expect(
        dialog.get_by_text("Aucune nouvelle référence à importer.")
    ).to_be_visible()
    await expect(send).to_be_disabled()
    await dialog.get_by_role("button", name="Annuler").click()
    await expect(dialog).to_have_count(0)
    await check_width(panel)


@pytest.mark.asyncio
async def test_csv_stream(wine_server):
    """A proxy may forward a French CSV without a Content-Length header."""
    hass, entry, url = wine_server
    owner = await hass.auth.async_create_user("Test", group_ids=["system-admin"])
    token = await hass.auth.async_create_refresh_token(owner, client_id=url + "/")

    async def content():
        yield b"name;quantity;type;bottle_format;price;image\r\n"
        yield b"Clos;3;Rotwein;1,5;12,50;label.jpg\r\n"

    async with aiohttp.ClientSession() as session:
        response = await session.post(
            url + "/api/wine_manager/import?revision=0&prices=1&confirm=1",
            data=content(),
            headers={
                "Authorization": "Bearer " + hass.auth.async_create_access_token(token)
            },
        )
        assert response.status == 200, await response.text()
        result = await response.json()
        assert result["missing"] == 0 and result["name_only"] == 1
    (wine,) = entry.runtime_data.data["wines"].values()
    assert wine["producer"] == "Clos" and "wine" not in wine
    assert wine["price"] == 12.5 and wine["format"] == 150
    assert wine["color"] == "Rouge" and sum(wine["stock"].values()) == 3


def test_import_without_cuvee_and_previously_imported_name():
    from custom_components.wine_manager.tracker import build_plan

    data = {
        "racks": {},
        "wines": {"old": {"wine": "Clos", "format": 75, "color": "Rouge", "stock": {}}},
        "history": [],
        "revision": 1,
    }
    rows = [
        {"name": "Clos", "type": "Rouge", "quantity": 2},
        {
            "name": "",
            "producer": "Domaine du Val",
            "type": "Blanc",
            "quantity": 3,
            "grape": "Marsanne / Roussanne",
        },
    ]
    summary, _ = build_plan(data, BytesIO(backup(*rows)), False, None, "admin")
    assert summary["duplicates"] == 1 and summary["bottles"] == 3
    assert (
        summary["count"] == 1 and summary["sample"][0]["producer"] == "Domaine du Val"
    )
    assert not data["wines"]["old"]["stock"]
    added = data["wines"][data["history"][0]["wine"]]
    assert "wine" not in added and added["grapes"] == "Marsanne / Roussanne"
    assert added["format"] == 75


@pytest.mark.asyncio
async def test_reimport_after_edit_and_reload(wine_server):
    """Completing a reference must not turn a repeated import into a restock."""
    from custom_components.wine_manager.tracker import build_plan

    hass, entry, _ = wine_server
    row = dict(ROW, producer="", image="")

    def preview(*rows):
        cellar = entry.runtime_data
        data = cellar.draft(cellar.data["revision"])
        summary, _ = build_plan(data, BytesIO(backup(*rows)), False, None, "owner")
        return data, summary

    initial, _ = preview(row, dict(row, location="Bas"))
    cellar = entry.runtime_data
    await cellar.commit(initial)
    (key,) = cellar.data["wines"]
    wine = cellar.data["wines"][key].copy()
    del wine["stock"]
    original = cellar.data["history"][0]
    await change(cellar, "edit", id=key, wine=dict(wine, area="Chablis"))
    assert "source" not in original
    _, again = preview(row)
    assert again["duplicates"] == 1 and again["bottles"] == 0

    await change(
        cellar, "edit", id=key, wine=dict(wine, producer="Les Vignes", wine="Clos")
    )
    await hass.config_entries.async_reload(entry.entry_id)
    _, again = preview(
        row,
        dict(row, location="Bas"),
        dict(row, year=2020),
        dict(row, bottle_format=1.5),
    )
    assert again["duplicates"] == 2 and again["count"] == 2 and again["bottles"] == 6
    data = entry.runtime_data.data
    assert len(data["history"]) == 2 and sum(data["wines"][key]["stock"].values()) == 6


@pytest.mark.asyncio
async def test_import_same_cuvee_two_colors(wine_server):
    from custom_components.wine_manager.tracker import build_plan

    _, entry, _ = wine_server
    cellar = entry.runtime_data
    red = dict(ROW, type="Rotwein", image="", quantity=3)
    white = dict(ROW, type="Weisswein", image="", quantity=2, location="Bas")

    def preview(*rows):
        data = cellar.draft(cellar.data["revision"])
        result, _ = build_plan(data, BytesIO(backup(*rows)), False, None, "owner")
        return data, result

    for rows in [(red, white), (white, red)]:
        _, result = preview(*rows)
        assert result["count"] == 2 and result["bottles"] == 5
        assert {w["color"]: w["quantity"] for w in result["sample"]} == {
            "Rouge": 3,
            "Blanc": 2,
        }

    initial, _ = preview(red)
    await cellar.commit(initial)
    updated, result = preview(red, white)
    assert result["duplicates"] == 1 and result["bottles"] == 2
    assert {
        w["color"]: sum(w["stock"].values()) for w in updated["wines"].values()
    } == {"Rouge": 3, "Blanc": 2}
    await cellar.commit(updated)
    _, again = preview(white, red)
    assert again["duplicates"] == 2 and again["bottles"] == 0
