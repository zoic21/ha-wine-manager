"""Switch the native wine editor between the visual form and YAML."""

import pytest
from playwright.async_api import expect
from test_cellar import WINE, change
from test_panel import check_width, open_panel


async def switch(editor, label="Modifier en YAML"):
    await editor.get_by_role("button", name="Options du vin").click()
    await editor.get_by_text(label, exact=True).click()


async def replace_yaml(page, editor, text):
    code = editor.locator(".cm-content")
    await code.click()
    await code.press("Control+a")
    await page.keyboard.insert_text(text)


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(320, "dark"), (1440, "light")], indirect=True)
async def test_edit_wine_yaml(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    wine = dict(WINE, country="FR", power=80, score_fish=0, format=37.5)
    cellar.remember_profile("owner", wine)
    await change(cellar, "create", wine=wine, quantity=2)
    before = cellar.data
    key, original = next(iter(before["wines"].items()))
    panel = await open_panel(page, hass, url)
    await panel.locator(".face").click()
    await panel.get_by_role("button", name="Modifier le vin").click()
    editor = panel.locator(".wine-editor")
    remark = editor.get_by_role("textbox", name="Remarque")
    await remark.fill("Offert par Camille\nPour mon anniversaire")
    await switch(editor)
    yaml = editor.locator("ha-yaml-editor")
    await expect(yaml.locator(".cm-content")).to_be_visible()
    source = await yaml.evaluate("el => el.yaml")
    assert "Offert par Camille" in source and "Pour mon anniversaire" in source
    assert "score_fish: 0" in source and "format: 37.5" in source
    assert all(f"{k}:" not in source for k in ("power", "stock", "notes", "rating"))
    await expect(
        editor.get_by_role("button", name="Compléter avec l’IA")
    ).to_be_hidden()
    assert await yaml.evaluate("el => el.scrollWidth <= el.clientWidth")
    await check_width(panel)

    save = editor.get_by_role("button", name="Enregistrer")
    error = editor.locator("ha-alert[alert-type=error]")
    await replace_yaml(page, editor, source + "\nformat: 75")
    await save.click()
    await expect(error).to_contain_text("ligne")
    for field in ("stock: {}", "power: 50", "unknown: test", "price: cher"):
        await replace_yaml(page, editor, field)
        await switch(editor, "Modifier visuellement")
        await expect(error).to_contain_text(field.split(":")[0])
        await expect(yaml).to_be_visible()
    assert cellar.data == before

    updated = source.replace("Syrah", "Syrah, Grenache").replace("Camille", "Léa")
    await replace_yaml(page, editor, updated)
    await switch(editor, "Modifier visuellement")
    await expect(remark).to_have_value("Offert par Léa\nPour mon anniversaire")
    await expect(error).to_have_count(0)
    await expect(editor.get_by_text("Grenache", exact=True).first).to_be_visible()
    await switch(editor)
    await expect(yaml.locator(".cm-content")).to_be_visible()
    await save.click()
    await expect(editor).to_have_count(0)
    assert cellar.data["wines"][key] == dict(
        original,
        grapes="Syrah, Grenache",
        remark="Offert par Léa\nPour mon anniversaire",
    )
    assert cellar.data["history"] == before["history"]


@pytest.mark.asyncio
async def test_create_wine_yaml(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    panel = await open_panel(page, hass, url)
    editor = panel.locator(".wine-editor")
    add = panel.get_by_role("button", name="Ajouter", exact=True)
    await add.click()
    await switch(editor)
    await replace_yaml(page, editor, "producer: Annulé")
    await (
        editor.locator("ha-dialog-footer").get_by_role("button", name="Annuler").click()
    )
    await expect(editor).to_have_count(0)
    assert not cellar.data["wines"]
    await add.click()
    await switch(editor)
    await replace_yaml(page, editor, "color: Blanc\nformat: 75")
    submit = editor.get_by_role("button", name="Ajouter", exact=True)
    await submit.click()
    await expect(editor.get_by_text("Indiquez le domaine.")).to_be_visible()
    await replace_yaml(
        page,
        editor,
        "producer: Domaine des Pins\ncolor: Blanc\nformat: 75\nprice: 12.5",
    )
    await editor.locator("ha-control-number-buttons").get_by_role("button").last.click()
    await submit.click()
    await expect(editor).to_have_count(0)
    wine = next(iter(cellar.data["wines"].values()))
    assert wine["producer"] == "Domaine des Pins"
    assert wine["price"] == 12.5 and sum(wine["stock"].values()) == 2
