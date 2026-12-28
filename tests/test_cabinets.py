"""A shelf stays the same stock location when the plan changes."""

from copy import deepcopy

import probatio as vol
import pytest
from playwright.async_api import expect
from test_cellar import WINE, change, example
from test_nightly import night
from test_panel import check_width, open_panel

from custom_components.wine_manager.cellar import valid_inventory


@pytest.mark.asyncio
async def test_organize_restore_and_reload(wine_server, backup_client):
    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    session, endpoint = backup_client
    key, shelves = await example(cellar)
    before = deepcopy(cellar.data)
    standard = await (await session.get(endpoint)).json()
    assert standard["version"] == 2 and standard["cabinets"] == before["cabinets"]
    assert cellar.snapshot()["cabinets"] == [{"name": "Rack 1", "shelves": shelves}]
    layout = [
        {"name": "Gauche", "shelves": shelves[::2]},
        {"name": "Droite", "shelves": shelves[::-2]},
    ]
    await change(cellar, "layout", cabinets=layout)
    assert cellar.data == dict(before, cabinets=layout, revision=before["revision"] + 1)
    assert list(cellar.snapshot()["racks"]) == shelves[::2] + shelves[::-2]
    await change(cellar, "rack", name="Clayette 1", cabinet=1, capacity=2)
    extra = cellar.data["cabinets"][1]["shelves"][-1]
    await change(cellar, "move", rack=shelves[1], destination=extra, id=key, quantity=2)
    await change(cellar, "undo")
    assert cellar.data["wines"] == before["wines"]
    assert cellar.data["cabinets"][0] == layout[0]
    assert cellar.data["cabinets"][1]["shelves"] == [*shelves[::-2], extra]
    saved = deepcopy(cellar.data)
    await night(cellar, 0)
    doc = await (await session.get(endpoint)).json()
    assert doc["version"] == 2 and doc["cabinets"] == saved["cabinets"]

    async def restore(doc=None):
        url = (
            f"{endpoint}?revision={entry.runtime_data.data['revision']}&action=replace"
        )
        if doc is None:
            url += "&day=2026-12-21"
        result = await session.post(url, json=doc)
        assert result.status == 200, await result.text()
        assert await hass.config_entries.async_reload(entry.entry_id)
        return entry.runtime_data

    for source in (doc, None):
        old = await restore(standard)
        assert old.snapshot()["cabinets"] == [{"name": "Rack 1", "shelves": shelves}]
        current = await restore(source)
        for field in ("wines", "racks", "cabinets"):
            assert current.data[field] == saved[field]
        assert len(current.data["history"]) == len(saved["history"])
        assert current.snapshot()["racks"][extra]["cabinet"] == "Droite"


@pytest.mark.asyncio
async def test_invalid_layout_unchanged(wine_server, backup_client):
    _, entry, _ = wine_server
    cellar = entry.runtime_data
    session, endpoint = backup_client
    await change(cellar, "create", wine=WINE, quantity=2)
    (first,) = cellar.data["racks"]
    left = {"name": "Gauche", "shelves": [first]}
    await change(cellar, "layout", cabinets=[left, {"name": "Droite", "shelves": []}])
    await change(cellar, "rack", name="Clayette 1", cabinet=1)
    second = cellar.data["cabinets"][1]["shelves"][0]
    before = deepcopy(cellar.data)
    revision = before["revision"]
    exported = await (await session.get(endpoint)).json()
    for layout in (
        [],
        [left],
        [left, {"name": "gauche ", "shelves": [second]}],
        [left, {"name": "Droite", "shelves": [first, second]}],
        [left, {"name": "Droite", "shelves": [second, "f" * 32]}],
        [left, {"name": " ", "shelves": [second]}],
        [{"name": "Un seul", "shelves": [first, second]}],
    ):
        with pytest.raises((ValueError, vol.Invalid)):
            await change(cellar, "layout", cabinets=layout)
        assert not valid_inventory(dict(before, cabinets=layout))
        response = await session.post(
            f"{endpoint}?revision={revision}&action=replace",
            json=dict(exported, cabinets=layout),
        )
        assert response.status == 400
    with pytest.raises(ValueError, match="rack"):
        await change(cellar, "rack", name="Bas", cabinet=2)
    with pytest.raises(ValueError, match="existe déjà"):
        await change(cellar, "rack", name="clayette  1", cabinet=1)
    with pytest.raises(ValueError, match="existe déjà"):
        await change(cellar, "rack", name="1", cabinet=1)
    with pytest.raises(ValueError, match="changé"):
        await cellar.update(
            revision - 1, {"action": "layout", "cabinets": [left]}, "owner"
        )
    assert cellar.data == before == await cellar.store.async_load()


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(320, "light"), (1440, "dark")], indirect=True)
async def test_organize_panel(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    for name in ("2", "0", "10"):
        await change(cellar, "rack", name=name, capacity=6)
    two, zero, ten = cellar.data["racks"]
    await change(cellar, "create", wine=WINE, rack=zero, quantity=3)
    # A legacy number with surrounding spaces still has a single visible label.
    cellar.data["racks"][zero]["name"] = " 0 "
    key = next(iter(cellar.data["wines"]))
    before = deepcopy(cellar.data)
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("radio", name="Clayettes", exact=True).click()
    dialog = panel.locator(".wine-dialog")
    rows = panel.locator(".shelf-title")

    def button(name):
        return panel.get_by_role("button", name=name, exact=True)

    async def check_alignment(count):
        fields = dialog.get_by_role("textbox")
        menus = button("Options du rack")
        await expect(menus).to_have_count(count)
        for i in range(count):
            # Measure in a single frame, even during HA's opening animation.
            assert await fields.nth(i).evaluate(
                """(field, menu) => {
                const a = field.getBoundingClientRect();
                const b = menu.getBoundingClientRect();
                return a.height > 0 && b.height > 0 && Math.abs(a.y + a.height / 2 - b.y - b.height / 2) < 1;
            }""",
                await menus.nth(i).element_handle(),
            )

    await button("Organiser").click()
    await check_alignment(1)
    await button("Monter Clayette 0").press("Enter")
    labels = dialog.locator(".organize .line > span")
    await expect(labels).to_have_text(["Clayette 0", "Clayette 2", "Clayette 10"])
    await page.keyboard.press("Escape")
    await expect(dialog).to_have_count(0)
    assert cellar.data == before
    await button("Organiser").click()
    await button("Options du rack").click()
    await page.get_by_role("menuitem", name="Trier les clayettes par nom").click()
    await expect(labels).to_have_text(["Clayette 0", "Clayette 2", "Clayette 10"])
    await button("Ajouter un rack").click()
    inputs = dialog.get_by_role("textbox")
    await inputs.first.fill("Gauche")
    await inputs.last.fill("Droite")
    await check_alignment(2)
    await button("Changer de rack pour Clayette 0").click()
    await page.get_by_role("menuitem", name="Déplacer vers Droite").click()
    await expect(labels).to_have_text(["Clayette 2", "Clayette 10", "Clayette 0"])
    await button("Descendre Clayette 2").click()
    await check_width(panel)
    await button("Enregistrer").click()
    await expect(dialog).to_have_count(0)
    await expect(rows).to_have_text(["Clayette 10", "Clayette 2", "Clayette 0"])
    assert cellar.data["cabinets"] == [
        {"name": "Gauche", "shelves": [ten, two]},
        {"name": "Droite", "shelves": [zero]},
    ]
    assert cellar.data["wines"] == before["wines"]
    assert cellar.data["history"] == before["history"]
    await check_width(panel)
    await button("Ajouter une clayette").click()
    await dialog.get_by_role("button", name="Rack").click()
    await page.get_by_role("menuitem", name="Droite").click()
    await expect(dialog.get_by_role("textbox")).to_have_value("Clayette 2")
    await button("Enregistrer").click()
    await expect(dialog).to_have_count(0)
    await expect(rows).to_have_count(4)
    other = cellar.data["cabinets"][1]["shelves"][-1]
    await panel.locator(".cork[data-wine]").first.click()
    await expect(panel.locator(".rack-name")).to_contain_text("Droite · Clayette 0")
    await button("Déplacer").click()
    amount = dialog.get_by_role("spinbutton", name="Quantité")
    await expect(amount).to_have_attribute("aria-valuenow", "3")
    await amount.press("Home")
    await dialog.get_by_role("button", name="Destination").click()
    await page.get_by_role("menuitem", name="Gauche · Clayette 2").click()
    await dialog.get_by_role("button", name="Déplacer").click()
    await expect(dialog).to_have_count(0)
    assert cellar.data["wines"][key]["stock"] == {zero: 2, two: 1}
    assert other != two
    await (
        panel.locator(".where")
        .get_by_text("1 bouteille sur Gauche · Clayette 2")
        .click()
    )
    await expect(panel.locator(".shelf.active .shelf-title")).to_have_text("Clayette 2")
    await check_width(panel)
    if page.viewport_size["width"] > 600:
        await panel.locator(".shelf.active .current").drag_to(
            panel.locator(".shelf").last
        )
        await expect(
            panel.locator(".shelf").last.locator(".cork[data-wine]")
        ).to_have_count(1)
        assert cellar.data["wines"][key]["stock"] == {zero: 2, other: 1}
        await panel.get_by_role("link", name="Historique").click()
        await expect(panel.locator(".movement").first).to_contain_text(
            "Gauche · Clayette 2 → Droite · Clayette 2"
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(320, "dark"), (1440, "light")], indirect=True)
async def test_add_in_plan_order(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    for name in ("2", "0", "10", "1"):
        await change(cellar, "rack", name=name)
    two, zero, ten, one = cellar.data["racks"]
    await change(cellar, "create", wine=WINE, rack=two, quantity=3)
    key = next(iter(cellar.data["wines"]))
    left = {"name": "Gauche", "shelves": [ten, two, zero, one]}
    await change(cellar, "layout", cabinets=[left])
    panel = await open_panel(page, hass, url)
    # A JSON object's key order is not the shelf order in the saved plan.
    await panel.evaluate("""p => p.updateInventory({
        ...p.data, racks: Object.fromEntries(Object.entries(p.data.racks).reverse())
    })""")
    dialog = panel.locator(".wine-dialog")
    add = dialog.get_by_role("button", name="Ajouter", exact=True)
    options = page.get_by_role("menuitem")
    await panel.get_by_role("button", name="Ajouter", exact=True).click()
    await expect(dialog.get_by_role("button", name="Rack")).to_have_count(0)
    await dialog.get_by_role("button", name="Emplacement").click()
    await expect(options).to_have_text(
        ["Clayette 10", "Clayette 2", "Clayette 0", "Clayette 1"]
    )
    await options.first.click()
    await dialog.get_by_role("button", name="Annuler").click()
    await expect(dialog).to_have_count(0)

    layout = [
        {"name": "Réserve", "shelves": [one]},
        {"name": "Gauche", "shelves": [ten, two, zero]},
        {"name": "Vide", "shelves": []},
    ]
    await change(cellar, "layout", cabinets=layout)
    await change(cellar, "rack", name="2", cabinet=0)
    other = cellar.data["cabinets"][0]["shelves"][-1]
    await expect(panel.locator(".position")).to_contain_text("Gauche")
    await panel.get_by_role("button", name="Ajouter une bouteille de").click()
    rack = dialog.get_by_role("button", name="Rack")
    shelf = dialog.get_by_role("button", name="Clayette")
    await expect(rack).to_have_accessible_name("Rack * Gauche")
    await shelf.click()
    await expect(options).to_have_text(["Clayette 10", "Clayette 2", "Clayette 0"])
    await options.first.click()
    await rack.click()
    await expect(options).to_have_text(["Réserve", "Gauche", "Vide"])
    await options.last.click()
    await expect(dialog.get_by_text("Ajoutez d’abord", exact=False)).to_be_visible()
    await add.click()
    assert cellar.data["wines"][key]["stock"] == {two: 3}
    await rack.click()
    await options.first.click()
    await add.click()
    await expect(dialog.get_by_text("Choisissez la clayette.")).to_be_visible()
    await shelf.click()
    await expect(options).to_have_text(["Clayette 1", "Clayette 2"])
    await options.last.click()
    await check_width(panel)
    await add.click()
    await expect(dialog).to_have_count(0)
    assert cellar.data["wines"][key]["stock"] == {two: 3, other: 1}
    assert cellar.data["history"][-1]["rack"] == other
    await panel.locator(".face").click()
    await expect(panel.locator(".drawer .places ha-button")).to_have_text(
        ["Réserve · Clayette 2 × 1", "Gauche · Clayette 2 × 3"]
    )
    await panel.get_by_role("button", name="Retour à la cave").click()
    await panel.get_by_role("radio", name="Clayettes", exact=True).click()
    await panel.get_by_role(
        "button", name="Ajouter sur Gauche · Clayette 0"
    ).first.click()
    await expect(rack).to_have_accessible_name("Rack * Gauche")
    await expect(shelf).to_have_accessible_name("Clayette * Clayette 0")


@pytest.mark.asyncio
async def test_first_bottle_in_second_empty_cabinet(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    layout = [{"name": name, "shelves": []} for name in ("Gauche", "Droite")]
    await change(cellar, "layout", cabinets=layout)
    with pytest.raises(ValueError, match="rack"):
        await change(cellar, "create", wine=WINE, cabinet=2, quantity=1)
    panel = await open_panel(page, hass, url)
    dialog = panel.locator(".wine-dialog")
    await panel.get_by_role("button", name="Ajouter", exact=True).click()
    await dialog.get_by_role("textbox", name="Domaine").fill("Clos du Parc")
    add = dialog.locator("ha-dialog-footer").get_by_role("button", name="Ajouter")
    await add.click()
    await expect(dialog.get_by_text("Choisissez le rack.")).to_be_visible()
    assert not cellar.data["wines"] and not cellar.data["racks"]
    await dialog.get_by_role("button", name="Rack").click()
    await page.get_by_role("menuitem", name="Droite").click()
    await add.click()
    await expect(dialog).to_have_count(0)
    (shelf,) = cellar.data["racks"]
    assert cellar.data["cabinets"][0]["shelves"] == []
    assert cellar.data["cabinets"][1]["shelves"] == [shelf]
    assert cellar.data["history"][-1]["rack"] == shelf
    with pytest.raises(ValueError, match="clayette"):
        await change(cellar, "create", wine=WINE, cabinet=0, rack=shelf, quantity=1)


@pytest.mark.asyncio
async def test_empty_racks_and_long_names(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("radio", name="Clayettes", exact=True).click()
    dialog = panel.locator(".wine-dialog")
    await panel.get_by_role("button", name="Organiser").click()
    add = dialog.get_by_role("button", name="Ajouter un rack")
    await add.tap()
    await add.tap()
    inputs = dialog.get_by_role("textbox")
    await inputs.last.fill("Réserve")
    options = dialog.get_by_role("button", name="Options du rack")
    await options.last.click()
    await page.get_by_role("menuitem", name="Monter le rack").click()
    await expect(inputs.nth(1)).to_have_value("Réserve")
    await options.last.click()
    await page.get_by_role("menuitem", name="Supprimer le rack vide").click()
    await expect(inputs).to_have_count(2)
    long_name = "É" * 160
    await inputs.first.fill(long_name)
    await dialog.get_by_role("button", name="Enregistrer").click()
    await expect(dialog).to_have_count(0)
    await expect(panel.locator(".cabinet")).to_have_count(2)
    await check_width(panel)
    await change(cellar, "rack", name="A" * 160, cabinet=1)
    await expect(panel.locator(".shelf")).to_have_count(1)
    await panel.get_by_role("button", name="Organiser").click()
    await dialog.get_by_role("button", name="Changer de rack").click()
    await page.get_by_role("menuitem", name="Déplacer vers").click()
    await check_width(panel)
    await change(cellar, "rack", name="Nouvelle clayette", cabinet=0)
    await dialog.get_by_role("button", name="Enregistrer").click()
    await expect(dialog.locator("ha-alert")).to_contain_text("La cave a changé")
    await dialog.get_by_role("button", name="Annuler").click()
    await expect(dialog).to_have_count(0)
    assert [len(c["shelves"]) for c in cellar.data["cabinets"]] == [1, 1]
