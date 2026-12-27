"""Review and apply domain, cuvée and country fixes across the whole cellar."""

import asyncio
from io import BytesIO

import probatio as vol
import pytest
from playwright.async_api import expect
from test_cellar import WINE, change
from test_panel import check_width, open_panel
from test_scan import reader as reader  # noqa: PLC0414 - share the AI Task fixture.


async def populate(cellar, rows):
    await change(cellar, "rack", name="Haut")
    rack = next(iter(cellar.data["racks"]))
    for fields in rows:
        await change(
            cellar, "create", rack=rack, quantity=2, wine={"color": "Rouge", **fields}
        )
    return list(cellar.data["wines"])


async def open_review(panel):
    dialog = panel.locator(".wine-dialog")
    await panel.get_by_role("button", name="Réglages").click()
    await dialog.get_by_role("button", name="Corriger tous les vins").click()
    await dialog.locator(".corrections").wait_for()
    return dialog


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(360, "dark"), (1440, "light")], indirect=True)
async def test_whole_cellar(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    keys = await populate(
        cellar,
        [
            {
                "producer": "Domaine Desbois – Cuvée Les Roses",
                "region": "Bordeaux, France",
                "price": 23,
                "notes": "Excellent",
            },
            {
                "producer": "Clos du Val Les Pierres",
                "wine": "Les Pierres",
                "region": "France / Rhône",
                "country": "FR",
            },
            {"producer": "Château Haut-Brion", "region": "Toscana (Italie)"},
            {
                "producer": "Domaine du Val - Les Roses",
                "wine": "Autre",
                "country": "IT",
                "region": "Bordeaux, France",
            },
            {"producer": "Domaine de la Romanée-Conti", "region": "Sud-Ouest"},
            {"producer": "Domaine Desbois", "wine": "Les Roses", "vintage": 2019},
            {
                "producer": "Domaine Desbois - Les Roses",
                "vintage": 2019,
                "region": "Bordeaux, FR",
            },
            {"producer": "Les Vignes « Rosée »", "vintage": 2019},
            {"producer": "Les Vignes (Cuvée des bois)", "vintage": 2019},
            {"producer": "Cuvée Été - Château du Lac", "region": "Rioja, Spain"},
            {"producer": "Château des Rives No. 3 d’Angélus", "wine": "N°3 d’Angélus"},
        ],
    )
    await change(
        cellar, "drink", id=keys[2], rack=next(iter(cellar.data["racks"])), quantity=2
    )
    original = cellar.data
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("searchbox", name="Rechercher un vin").fill("Desbois")
    dialog = await open_review(panel)
    await expect(dialog.locator(".corrections")).to_contain_text("11 vins analysés")
    await expect(dialog.locator(".corrections")).to_contain_text("doublon · 1")
    await expect(dialog.get_by_role("button", name="Analyser avec l’IA")).to_have_count(
        0
    )
    await dialog.get_by_role("button", name="Page suivante").click()
    await expect(dialog.locator(".correction-list")).to_contain_text("Château du Lac")
    await check_width(panel)
    await page.keyboard.press("Escape")
    await expect(dialog).to_have_count(0)
    assert cellar.data is original
    dialog = await open_review(panel)
    await dialog.get_by_role("button", name="Appliquer").click()
    await expect(dialog).to_have_count(0)
    assert cellar.data["revision"] == original["revision"] + 1
    assert cellar.data["history"] == original["history"]
    expected = [
        {
            "producer": "Domaine Desbois",
            "wine": "Les Roses",
            "region": "Bordeaux",
            "country": "FR",
        },
        {"producer": "Clos du Val", "region": "Rhône"},
        {"region": "Toscana", "country": "IT"},
        {},
        {},
        {},
        {"region": "Bordeaux", "country": "FR"},
        {"producer": "Les Vignes", "wine": "Rosée"},
        {"producer": "Les Vignes", "wine": "des bois"},
        {
            "producer": "Château du Lac",
            "wine": "Été",
            "region": "Rioja",
            "country": "ES",
        },
        {"producer": "Château des Rives"},
    ]
    for key, patch in zip(keys, expected, strict=True):
        assert cellar.data["wines"][key] == {**original["wines"][key], **patch}
    dialog = await open_review(panel)
    await expect(dialog.locator(".corrections")).to_contain_text("Aucune correction")
    await expect(dialog.get_by_role("button", name="Appliquer")).to_be_disabled()


@pytest.mark.asyncio
async def test_optional_ai_and_selection(wine_server, page, reader):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    name = "Domaine du Val Les Roches"
    keys = await populate(
        cellar,
        [
            {
                "producer": name,
                "vintage": 2021,
                "region": "Bordeaux, France",
                "notes": "Privé",
                "price": 23.42,
            },
            {"producer": name, "vintage": 2022},
            {"producer": "Domaine des Mûriers"},
            {"producer": "Château des Saules"},
        ],
    )
    reader.result = {"nom0": "Domaine du Val", "nom1": "Domaine", "nom2": "Nom inventé"}
    panel = await open_panel(page, hass, url)
    dialog = await open_review(panel)
    assert not reader.calls
    await dialog.get_by_role("button", name="Analyser avec l’IA").click()
    await expect(dialog.locator(".correction-ai")).to_contain_text("terminée")
    assert len(reader.calls) == 1
    task = reader.calls[0]
    assert not task.attachments and task.instructions.count(name) == 1
    assert all(
        value not in task.instructions
        for value in ["Privé", "23.42", "2021", "Bordeaux", *keys]
    )
    await expect(dialog.locator(".correction-fields")).to_have_count(3)
    all_rows = dialog.get_by_role("checkbox", name="Tout sélectionner")
    await all_rows.press("Space")
    apply = dialog.get_by_role("button", name="Appliquer")
    await expect(apply).to_be_disabled()
    await all_rows.press("Space")
    await dialog.locator(".correction-fields").first.click()
    await apply.click()
    await expect(dialog).to_have_count(0)
    wines = cellar.data["wines"]
    assert wines[keys[0]]["producer"] == name and wines[keys[0]]["region"] == "Bordeaux"
    assert (
        wines[keys[1]]["producer"] == "Domaine du Val"
        and wines[keys[1]]["wine"] == "Les Roches"
    )
    assert all("wine" not in wines[key] for key in [keys[0], *keys[2:]])


@pytest.mark.asyncio
async def test_atomic_selection_and_reimport(wine_server):
    from custom_components.wine_manager.tracker import build_plan

    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    csv = b"name,quantity,location\nClos Val - Roses,2,Haut\nClos Val - Roses,3,Bas\n"
    data = cellar.draft(0)
    build_plan(data, BytesIO(csv), False, None, "owner")
    await cellar.commit(data)
    key = next(iter(data["wines"]))
    rack = next(iter(data["racks"]))
    await change(cellar, "create", wine=WINE, rack=rack, quantity=1)
    other = list(cellar.data["wines"])[1]
    before = cellar.data
    for patch in (
        {"stock": {}},
        {"image": "1" * 32},
        {"rating": 4},
        {"power": 85},
        {"region": ""},
        {"wine": "Autre"},
    ):
        with pytest.raises((ValueError, vol.Invalid)):
            await change(cellar, "correct", changes={key: patch})
    with pytest.raises(ValueError):
        await change(
            cellar,
            "correct",
            changes={
                key: {"producer": "Clos Val", "wine": "Roses"},
                other: {"producer": "Autre", "wine": "Autre"},
            },
        )
    assert cellar.data is before
    action = {
        "action": "correct",
        "changes": {key: {"producer": "Clos Val", "wine": "Roses"}},
    }
    outcomes = await asyncio.gather(
        *(cellar.update(before["revision"], action, "owner") for _ in range(2)),
        return_exceptions=True,
    )
    assert sum(isinstance(result, ValueError) for result in outcomes) == 1
    assert await hass.config_entries.async_reload(entry.entry_id)
    cellar = entry.runtime_data
    restored = cellar.draft(cellar.data["revision"])
    assert sorted(restored["wines"][key]["stock"].values()) == [2, 3]
    assert restored["history"][0]["source"]["producer"] == "Clos Val - Roses"
    summary, _ = build_plan(restored, BytesIO(csv), False, None, "owner")
    assert summary["duplicates"] == 2 and summary["bottles"] == 0


@pytest.mark.asyncio
async def test_failed_analysis_and_stale_preview(wine_server, page, reader):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    keys = await populate(
        cellar, [{"producer": "Château du Lac", "region": "Bordeaux, France"}]
    )
    reader.result = RuntimeError("private provider error")
    panel = await open_panel(page, hass, url)
    dialog = await open_review(panel)
    await dialog.get_by_role("button", name="Analyser avec l’IA").click()
    await expect(dialog.locator(".correction-ai")).to_contain_text("indisponible")
    apply = dialog.get_by_role("button", name="Appliquer")
    await expect(apply).to_be_enabled()
    await change(cellar, "edit", id=keys[0], wine={**WINE, "region": "Autre région"})
    await apply.click()
    await expect(dialog).to_contain_text("La cave a changé")
    assert cellar.data["wines"][keys[0]]["region"] == "Autre région"
