"""Small-screen regression checks against Home Assistant's actual controls."""

import os

import pytest
from playwright.async_api import async_playwright, expect
from test_cellar import WINE, change
from test_panel import check_width, open_panel


@pytest.mark.asyncio
async def test_long_labels_and_large_stock(wine_server):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(cellar, "rack", name="Clayette " + "A" * 140, capacity=100000)
    rack = next(iter(cellar.data["racks"]))
    wine = {
        **WINE,
        "wine": "Les Roches " * 13,
        "producer": "P" * 500,
        "region": "R" * 400,
        "country": "FR",
        "classification": "C" * 500,
    }
    await change(cellar, "create", rack=rack, wine=wine, quantity=100000)

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        page = await browser.new_page(
            viewport={"width": 320, "height": 640}, is_mobile=True, has_touch=True
        )
        panel = await open_panel(page, hass, url)
        for width in (660, 320):
            await page.set_viewport_size({"width": width, "height": 640})
            await check_width(panel)
            assert await panel.locator(".grid .wine").evaluate("""card => {
                const bottom = card.querySelector(".position").getBoundingClientRect().bottom;
                return [...card.querySelectorAll(".paper > *")].every(
                    el => !el.clientWidth || el.getBoundingClientRect().top >= bottom
                );
            }""")
        search = panel.get_by_role("searchbox", name="Rechercher un vin")
        await search.fill("Introuvable")
        await expect(panel.locator(".face")).to_have_count(0)
        await panel.get_by_role("button", name="Effacer", exact=True).click()
        await expect(panel.locator(".face")).to_have_count(1)

        await panel.get_by_role("button", name="Liste", exact=True).click()
        await check_width(panel)
        assert await panel.locator(".step strong").evaluate(
            "amount => amount.getClientRects().length === 1"
        )
        await panel.locator(".face").click()
        await panel.get_by_text(
            "Ma dégustation", exact=True
        ).scroll_into_view_if_needed()
        assert await panel.locator(".scroll").evaluate(
            "el => el.scrollWidth <= el.clientWidth"
        )
        await panel.get_by_role("button", name="Modifier le vin").click()
        dialog = panel.locator(".wine-dialog")
        await expect(dialog.get_by_role("button", name="Pays France")).to_be_visible()
        await check_width(panel)
        await page.keyboard.press("Escape")
        await expect(dialog).to_have_count(0)
        await panel.locator(".face").click()
        place = panel.locator(".places ha-button")
        await place.scroll_into_view_if_needed()
        assert await place.evaluate("""button => {
            const range = document.createRange();
            range.selectNodeContents(button);
            const text = range.getBoundingClientRect();
            const frame = button.getBoundingClientRect();
            return text.top >= frame.top - 1 && text.bottom <= frame.bottom + 1;
        }""")
        await place.click()
        await expect(panel.locator(".cork")).to_have_text("×100000")
        assert await panel.locator(".cork").evaluate(
            "el => el.scrollWidth <= el.clientWidth"
        )
        await check_width(panel)
        await panel.get_by_role("link", name="Historique").click()
        await expect(panel.locator(".movement")).to_contain_text("+100000")
        await check_width(panel)
        await panel.get_by_role("link", name="Statistiques").click()
        await panel.locator(".groups").get_by_role("button").click()
        await page.get_by_role("menuitem", name="Par région").click()
        await expect(panel.locator(".breakdown")).to_contain_text(wine["region"])
        await check_width(panel)
        await browser.close()
