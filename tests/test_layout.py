"""Small-screen regression checks against Home Assistant's actual controls."""

import os

import pytest
from playwright.async_api import async_playwright, expect
from test_cellar import WINE, change, example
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

        await panel.get_by_role("radio", name="Liste", exact=True).click()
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
        await panel.locator(".groups ha-dropdown").get_by_role("button").click()
        await page.get_by_role("menuitem", name="Par région").click()
        await expect(panel.locator(".breakdown")).to_contain_text(wine["region"])
        # A region under the pointer shows its subtotal in the ring, even on a
        # touch-enabled browser. Check the whole stock outside the legend.
        await page.mouse.move(0, 0)
        await check_width(panel)
        await change(cellar, "rack", name="Réserve")
        await change(
            cellar,
            "create",
            rack=list(cellar.data["racks"])[-1],
            wine=WINE,
            quantity=32,
        )
        await expect(panel.locator(".donut strong")).to_have_text("100032")
        for width in (320, 360, 390):
            await page.set_viewport_size({"width": width, "height": 640})
            assert await panel.locator(".donut").evaluate("""ring => {
                const circle = ring.getBoundingClientRect();
                const center = ring.querySelector("div").getBoundingClientRect();
                return [...ring.querySelectorAll("strong, small")].every(el => {
                    const text = document.createRange();
                    text.selectNodeContents(el);
                    const rect = text.getBoundingClientRect();
                    return text.getClientRects().length === 1 && rect.width <= center.width &&
                        rect.top >= circle.top + circle.height * .16 && rect.bottom <= circle.bottom - circle.height * .16;
                });
            }""")
            await check_width(panel)
        await browser.close()


@pytest.mark.asyncio
async def test_navigation_and_sheet(wine_server, page):
    """Keep the last controls above the tab bar and the open wine across layout changes."""

    hass, entry, url = wine_server
    await example(entry.runtime_data)
    panel = await open_panel(page, hass, url, group="system-users")
    nav = panel.locator("hass-tabs-subpage").get_by_role("navigation")
    await panel.locator("main").evaluate(
        "el => el.scrollIntoView({block: 'end', behavior: 'instant'})"
    )
    footer = await panel.locator(".pagination").bounding_box()
    assert footer["y"] + footer["height"] <= (await nav.bounding_box())["y"] + 1
    await panel.locator(".face").first.click()
    drawer = panel.locator("ha-card.drawer")
    sheet = panel.locator("ha-bottom-sheet").get_by_role("dialog", name="Fiche du vin")
    await expect(sheet).to_be_in_viewport()
    await page.set_viewport_size({"width": 1280, "height": 800})
    await expect(
        drawer.get_by_role("separator", name="Largeur de la fiche")
    ).to_be_visible()
    await expect(sheet).to_have_count(0)
    await page.set_viewport_size({"width": 390, "height": 844})
    await expect(sheet).to_be_in_viewport()
    await expect(drawer).to_contain_text("Les Terrasses")
    await expect(drawer.get_by_role("button", name="Modifier le vin")).to_have_count(0)
    await expect(drawer.get_by_text("Des fruits noirs.")).to_be_visible()
    await expect(drawer.get_by_role("button", name="Modifier")).to_have_count(0)
    await page.keyboard.press("Escape")
    await expect(drawer).to_have_count(0)
    await page.goto(
        url + "/wine-manager/sommelier/discussion", wait_until="domcontentloaded"
    )
    await expect(panel.locator(".chat-head")).to_be_visible()
    await expect(nav.get_by_role("link", name="Sommelier")).to_have_attribute(
        "aria-current", "page"
    )
    await nav.get_by_role("link", name="Ma cave").click()
    await page.reload(wait_until="domcontentloaded")
    await expect(nav.get_by_role("link", name="Ma cave")).to_have_attribute(
        "aria-current", "page"
    )
    await expect(panel.locator(".face").first).to_be_visible()


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(320, "dark"), (390, "light")], indirect=True)
async def test_switch_tabs_after_scrolling(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    key, racks = await example(cellar)
    for _ in range(4):
        await change(cellar, "drink", id=key, rack=racks[1], quantity=1)
    await change(
        cellar,
        "taste",
        id=key,
        movement=len(cellar.data["history"]) - 1,
        tasting={"rating": 4, "notes": "Fruits noirs et tanins soyeux. " * 5},
    )
    panel = await open_panel(page, hass, url)
    main = panel.locator("main")
    toolbar = panel.locator("hass-tabs-subpage ha-menu-button")
    await panel.get_by_role("link", name="Historique").tap()
    await expect(panel.locator(".movement").first).to_be_visible()
    for tab, selector in (("Statistiques", ".overview"), ("Sommelier", ".dishes")):
        await main.evaluate("el => el.scrollIntoView({block:'end',behavior:'instant'})")
        assert (await main.bounding_box())["y"] < 56
        await panel.get_by_role("link", name=tab).tap()
        await expect(panel.locator(selector)).to_be_in_viewport(ratio=1)
        header = await toolbar.bounding_box()
        assert (await main.bounding_box())["y"] >= header["y"] + header["height"]
        await check_width(panel)
