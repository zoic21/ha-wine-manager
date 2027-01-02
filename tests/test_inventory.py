"""J2 acceptance paths through the real frontend."""

import asyncio
import os
from datetime import UTC, datetime
from functools import partial

import pytest
import pytest_asyncio
from playwright.async_api import async_playwright, expect
from test_cellar import WINE, change, example
from test_panel import check_width, fold_and_reopen, open_panel

from custom_components.wine_manager.cellar import SCORES


@pytest.mark.asyncio
@pytest.mark.parametrize("width,scheme", [(390, "light"), (1440, "dark")])
async def test_inventory(wine_server, width, scheme):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    key, racks = await example(cellar)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        page = await browser.new_page(
            viewport={"width": width, "height": 920},
            is_mobile=width < 600,
            has_touch=width < 600,
            color_scheme=scheme,
        )
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        now = datetime(2026, 12, 26, tzinfo=UTC)
        entry.runtime_data.publish(now)
        await page.clock.set_fixed_time(now)
        panel = await open_panel(page, hass, url)

        def button(name):
            return panel.get_by_role("button", name=name, exact=True)

        await expect(panel.locator(".totals strong")).to_have_text(
            ["32", "4", "20", "8"]
        )
        await check_width(panel)
        grid = panel.get_by_role("radio", name="Grille", exact=True)
        listing = panel.get_by_role("radio", name="Liste", exact=True)
        await grid.press("ArrowRight")
        await page.keyboard.press("Enter")
        await expect(listing).to_be_checked()
        await expect(listing).to_be_focused()
        toolbar = panel.locator(".toolbar")
        controls = toolbar.locator(
            "ha-input-search, :scope > ha-icon-button, .list-options ha-button, .views"
        )
        await expect(controls).to_have_count(4)
        rects = await controls.evaluate_all(
            "items => items.map(el => el.getBoundingClientRect().toJSON())"
        )
        assert {box["height"] for box in rects} == {42 if width < 600 else 44}
        if width >= 600:
            assert len({box["top"] for box in rects}) == 1
        await check_width(panel)
        await grid.click()
        if width == 390:
            await expect(panel.locator(".grid .position span").first).to_have_text(
                "2 · 4"
            )
            for viewport in (320, 360, 390):
                await page.set_viewport_size({"width": viewport, "height": 920})
                assert await panel.locator(".grid .position span").first.evaluate(
                    "el => el.scrollWidth <= el.clientWidth"
                )
        await panel.locator(".face").first.click()
        drawer = panel.locator("ha-card.drawer")
        if width < 600:
            await expect(
                panel.locator("ha-bottom-sheet").get_by_role(
                    "dialog", name="Fiche du vin"
                )
            ).to_be_visible()
            await expect(drawer.locator("footer")).to_be_in_viewport()
            await expect(drawer.locator(".resize")).to_be_hidden()
        else:
            grip = drawer.get_by_role("separator", name="Largeur de la fiche")
            initial = (await drawer.bounding_box())["width"]
            assert initial == 560
            await expect(panel.locator(".drawer-frame")).to_have_css(
                "outline-style", "none"
            )
            assert await drawer.evaluate(
                "el => parseFloat(getComputedStyle(el).borderTopLeftRadius) > 0"
            )
            # The label must follow the inside edge of the drawer's border.
            assert await drawer.evaluate("""card => {
                const frame = getComputedStyle(card);
                const content = getComputedStyle(card.querySelector(".scroll"));
                const inset = parseFloat(frame.borderTopWidth);
                return ["borderTopLeftRadius", "borderTopRightRadius"].every(
                    side => parseFloat(content[side]) === Math.max(0, parseFloat(frame[side]) - inset)
                );
            }""")
            await expect(drawer).to_have_css("transition-duration", "0s")
            await expect(grip).to_have_css("width", "24px")
            assert await grip.evaluate("""el => {
                const bar = getComputedStyle(el, '::after');
                return bar.opacity === '0' && bar.width === '4px'
                    && parseFloat(bar.height) === el.clientHeight;
            }""")
            label = await drawer.locator(".cover").element_handle()
            label_size = await label.bounding_box()
            ornament = """el => {
                const art = getComputedStyle(el.querySelector(".paper"), "::before");
                return [art.width, art.height];
            }"""
            art_size = await label.evaluate(ornament)
            tile = await panel.locator(".grid .cover").first.element_handle()
            pos = await grip.bounding_box()
            await page.mouse.move(pos["x"] + 12, pos["y"] + 80)
            await page.wait_for_function(
                "el => getComputedStyle(el, '::after').opacity === '1'",
                arg=await grip.element_handle(),
            )
            await page.mouse.down()
            await page.mouse.move(pos["x"] - 60, pos["y"] + 80, steps=8)
            assert (await drawer.bounding_box())["width"] == initial + 72
            await page.mouse.move(10, 200)
            await expect(grip).to_have_attribute("aria-valuenow", "800")
            await expect(grip).to_have_class("resize is-resizing")
            await page.mouse.up()
            await expect(grip).to_have_class("resize")
            await page.wait_for_function(
                "el => getComputedStyle(el, '::after').opacity === '0'",
                arg=await grip.element_handle(),
            )
            await grip.dblclick()
            assert (await drawer.bounding_box())["width"] == initial
            await grip.press("ArrowLeft")
            assert (await drawer.bounding_box())["width"] == initial + 16
            assert (await label.bounding_box())["width"] == label_size["width"] + 16
            assert await label.evaluate(ornament) == art_size
            assert await tile.evaluate("el => el.isConnected")
        await page.keyboard.press("Escape")
        await expect(drawer).to_have_count(0)
        await expect(panel.locator(".face").first).to_be_focused()
        await panel.locator(".face").first.click()
        await button("Retour à la cave").click()
        await button(
            "Ouvrir une bouteille de Domaine des Mûriers · Les Terrasses 2022 · Rouge"
        ).click()

        await panel.get_by_role("button", name="Emplacement").click()
        await page.get_by_role("menuitem", name="Clayette 2").click()
        await button("Ouvrir").click()
        await expect(panel.locator(".totals strong").first).to_have_text("31")
        assert cellar.data["wines"][key]["stock"] == {racks[1]: 3, racks[3]: 2}
        await button("Annuler la sortie").click()
        await expect(panel.locator(".wine-dialog")).to_have_count(0)
        assert cellar.data["history"][-1]["cancelled_at"]
        await expect(panel.locator(".totals strong").first).to_have_text("32")
        await panel.locator(".position").first.click()
        await check_width(panel)
        await panel.locator(".other").first.click()
        await button("Ouvrir ici").click()
        await expect(panel.locator(".occupation strong")).to_have_text("31 bouteilles")
        assert cellar.data["wines"][key]["stock"] == {racks[1]: 4, racks[3]: 1}
        assert not errors
        await browser.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(1440, "light")], indirect=True)
async def test_labels_survive_menus(wine_server, page):
    """Keep the same labels when a sidebar changes the available width."""
    hass, entry, url = wine_server
    await example(entry.runtime_data)
    panel = await open_panel(page, hass, url)
    labels = panel.locator(".grid .paper")
    await expect(labels).to_have_count(8)
    original = await labels.nth(1).element_handle()
    filters = panel.locator(".toolbar > ha-icon-button")
    await filters.hover()
    assert await filters.evaluate("""el => {
        const style = getComputedStyle(el);
        return style.borderRadius === "12px" &&
            style.getPropertyValue("--ha-icon-button-border-radius").trim() === style.borderRadius;
    }""")
    await panel.get_by_role("button", name="Filtrer et trier").click()
    await panel.get_by_role("button", name="Appliquer").click()
    await expect(panel.locator(".wine-dialog")).to_have_count(0)
    assert await original.evaluate("el => el.isConnected")

    for width, count in [(1140, 6), (1440, 8)]:
        await page.set_viewport_size({"width": width, "height": 850})
        await expect(labels).to_have_count(count)
        assert await original.evaluate("el => el.isConnected")

    search = panel.get_by_role("searchbox", name="Rechercher un vin")
    await search.fill("Sancerre")
    await expect(labels).to_have_count(1)
    await expect(labels.locator("em")).to_have_text("Sancerre")
    await search.fill("")
    await expect(labels).to_have_count(8)
    assert await labels.nth(1).evaluate("(el, old) => el === old", original)

    for view in ("Grille", "Liste"):
        await panel.get_by_role("radio", name=view, exact=True).click()
        card = panel.locator(".wine").first
        face = card.locator(".face")
        jump = card.locator(".position")
        minus = card.locator(".step ha-icon-button").first.get_by_role("button")
        await face.press("Enter")
        await page.keyboard.press("Escape")
        await expect(face).to_be_focused()
        for control in (jump, minus):
            await page.keyboard.press("Tab")
            await expect(control).to_be_focused()
            await expect(card).to_have_css("outline-style", "none")
            assert await control.evaluate("el => el.matches(':focus-visible')")
        await page.keyboard.press("Shift+Tab")
        await expect(jump).to_be_focused()
        await expect(jump).to_have_css("outline-style", "solid")
        await page.keyboard.press("Shift+Tab")
        await expect(face).to_be_focused()
        await expect(face).to_have_css("outline-style", "solid")
        prop = "border-color" if view == "Grille" else "background-color"
        await minus.hover()
        neutral = await card.evaluate(
            "(el, prop) => getComputedStyle(el).getPropertyValue(prop)", prop
        )
        await face.hover()
        assert (
            await card.evaluate(
                "(el, prop) => getComputedStyle(el).getPropertyValue(prop)", prop
            )
            != neutral
        )
        await jump.hover()
        await expect(card).to_have_css(prop, neutral)


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(320, "dark"), (1440, "light")], indirect=True)
async def test_label_styles(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=6)
    other = {
        "producer": "Château de la Rivière et des Deux Vallées",
        "format": 75,
        "color": "Blanc",
    }
    rack = next(iter(cellar.data["racks"]))
    await change(cellar, "create", wine=other, rack=rack, quantity=2)
    saved = await cellar.store.async_load()
    panel = await open_panel(page, hass, url)
    labels = panel.locator(".grid .paper")
    dialog = panel.locator(".wine-dialog")
    settings = panel.get_by_role("button", name="Réglages")
    picker = dialog.get_by_role("radiogroup", name="Style des étiquettes")

    async def verify(monogram=False):
        await expect(labels.locator("b")).to_have_text(
            [WINE["producer"], other["producer"]]
        )
        await expect(labels.locator("em")).to_have_text([WINE["wine"]])
        await expect(labels.locator("small")).to_have_text(["2022", "NM"])
        await page.evaluate("document.fonts.ready")
        await check_width(panel)
        assert await labels.first.evaluate("""paper => {
            const cover = getComputedStyle(paper.parentElement);
            const frame = getComputedStyle(paper, "::after");
            return ["TopLeft", "TopRight", "BottomLeft", "BottomRight"].every(corner => {
                const radius = "border" + corner + "Radius";
                return parseFloat(cover[radius]) > parseFloat(frame[radius]) && parseFloat(frame[radius]) > 0;
            });
        }""")
        assert await labels.evaluate_all("""labels => labels.every(paper => {
            const name = paper.querySelector("b"), cuvee = paper.querySelector("em");
            const box = name.getBoundingClientRect();
            return name.scrollHeight <= name.clientHeight + 2 &&
              (!cuvee || (box.bottom <= cuvee.getBoundingClientRect().top &&
               parseFloat(getComputedStyle(name).fontSize) > parseFloat(getComputedStyle(cuvee).fontSize)));
        })""")
        await panel.locator(".face").first.click()
        drawer = panel.locator("ha-card.drawer")
        heading = drawer.locator("header .paper")
        await expect(heading.get_by_role("heading")).to_have_text(WINE["producer"])
        await expect(heading.locator("em")).to_have_text(WINE["wine"])
        await expect(heading.locator("small")).to_have_text("2022")
        await expect(heading).to_have_attribute("data-initial", "M")
        assert await heading.evaluate(
            """(paper, monogram) => {
            const art = getComputedStyle(paper, "::before");
            return monogram ? art.backgroundImage.includes("seal.svg") :
                art.maskImage.includes("estates.png");
        }""",
            monogram,
        )
        await drawer.get_by_role("button", name="Retour à la cave").click()
        await expect(drawer).to_have_count(0)

    await verify()
    await expect(labels.first).to_have_attribute("data-initial", "M")
    await expect(labels.last).to_have_attribute("data-initial", "R")
    await settings.click()
    await picker.get_by_role("radio", name="Monogramme").click()
    await dialog.get_by_role("button", name="Annuler").click()
    await expect(dialog).to_have_count(0)
    assert not entry.options
    await settings.click()
    await picker.get_by_role("radio", name="Monogramme").click()
    await dialog.get_by_role("button", name="Enregistrer").click()
    await expect(panel).to_have_attribute("monogram", "")
    await verify(monogram=True)
    await page.reload(wait_until="domcontentloaded")
    await expect(panel).to_have_attribute("monogram", "")
    await verify(monogram=True)
    assert entry.options["label_style"] == "monogram"
    await panel.get_by_role("radio", name="Liste", exact=True).click()
    await expect(panel.locator(".list .paper").first).to_be_visible()
    await settings.click()
    await picker.get_by_role("radio", name="Gravure").click()
    await dialog.get_by_role("button", name="Enregistrer").click()
    await expect(panel).not_to_have_attribute("monogram", "")
    await verify()
    assert entry.options["label_style"] == "engraving"
    assert await entry.runtime_data.store.async_load() == saved


@pytest.mark.asyncio
async def test_white_and_sparkling_palette(wine_server, page):
    """Keep distinct golden tones from the monogram to the drinking window."""
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(cellar, "rack", name="Clayette 1", capacity=4)
    rack = next(iter(cellar.data["racks"]))
    for color in ("Blanc", "Bulles"):
        wine = {"producer": "Clos du Lac", "color": color, "start": 2025, "end": 2031}
        await change(cellar, "create", rack=rack, wine=wine, quantity=1)
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("button", name="Réglages").click()
    dialog = panel.locator(".wine-dialog")
    await dialog.get_by_role("radio", name="Monogramme").click()
    await dialog.get_by_role("button", name="Enregistrer").click()
    await expect(panel).to_have_attribute("monogram", "")

    drawer = panel.locator(".wine-detail")
    tones = set()
    for color in ("Blanc", "Bulles"):
        face = panel.locator(f'.face:has(.cover[data-color="{color}"])')
        dot = await face.locator(".dot").evaluate(
            "el => getComputedStyle(el).backgroundColor"
        )
        tones.add(dot)
        await face.click()
        await expect(drawer.locator(".origin .dot")).to_have_css(
            "background-color", dot
        )
        assert await drawer.evaluate("""card => {
            const paper = getComputedStyle(card.querySelector(".paper"));
            const ctx = document.createElement("canvas").getContext("2d");
            ctx.fillStyle = paper.backgroundColor;
            ctx.fillRect(0, 0, 1, 1);
            const [r, g, b] = ctx.getImageData(0, 0, 1, 1).data;
            const marker = getComputedStyle(card.querySelector(".scale i"), "::after");
            return r > g && g > b &&
                marker.backgroundColor === getComputedStyle(card.querySelector(".dot")).backgroundColor;
        }""")
        await drawer.get_by_role("button", name="Retour à la cave").click()
        await expect(drawer).to_have_count(0)
    assert len(tones) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(320, "light"), (1440, "dark")], indirect=True)
async def test_complete_wine_sheet(wine_server, page):
    """Keep the full profile and the last tasting reachable below the label."""
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    wine = dict(
        WINE,
        producer="La Serine",
        region="Vallée du Rhône",
        country="FR",
        classification="Cru",
        price=6.6,
        power=70,
        tannins=60,
        acidity=60,
        sweetness=0,
        aromas="Cerise noire, cassis, chocolat, épices",
        **dict.fromkeys(SCORES, 80),
    )
    del wine["wine"]
    cellar.remember_profile("owner", wine)
    await change(cellar, "create", wine=wine, quantity=1)
    now = datetime(2026, 12, 27, tzinfo=UTC)
    entry.runtime_data.publish(now)
    await page.clock.set_fixed_time(now)
    panel = await open_panel(page, hass, url)
    await panel.locator(".face").click()
    drawer = panel.locator("ha-card.drawer")
    await expect(drawer.locator("header .paper")).to_have_attribute("data-initial", "S")
    await expect(drawer.locator("header em")).to_have_count(0)
    await expect(drawer.locator(".appellation")).to_have_text("Crozes-Hermitage · Cru")
    await expect(drawer.locator(".origin")).to_have_text(
        "Rouge · 75 cl · Vallée du Rhône, France"
    )
    await expect(drawer.locator(".grapes")).to_have_text("Syrah")
    await expect(drawer.get_by_role("link", name="Fiche technique")).to_have_count(0)
    await expect(drawer.locator(".value strong")).to_have_text("6,60 €")
    dates = drawer.locator(".scale time")
    await expect(dates).to_have_text(["2025", "2031"])
    assert await dates.evaluate_all("""years => years.every(el =>
        el.offsetHeight <= Math.ceil(parseFloat(getComputedStyle(el).lineHeight))
    )""")
    await expect(drawer.locator(".taste progress")).to_have_count(4)
    await expect(drawer.locator(".taste progress").last).to_have_js_property("value", 0)
    await expect(drawer.locator(".aromas")).to_contain_text(wine["aromas"])
    for field in ("service", "decant", "pairing"):
        await expect(drawer.locator(".serving")).to_contain_text(wine[field])
    await expect(drawer.locator(".meal-scores b")).to_have_count(8)
    scroll = drawer.locator(".scroll")
    assert await scroll.evaluate("""el => el.scrollWidth <= el.clientWidth &&
        parseFloat(getComputedStyle(el).borderTopLeftRadius) > 0""")
    await scroll.evaluate("el => el.scrollTop = el.scrollHeight")
    await expect(drawer.get_by_text(wine["notes"])).to_be_in_viewport(ratio=1)
    await expect(drawer.locator("footer")).to_be_in_viewport(ratio=1)


@pytest.mark.asyncio
async def test_create(wine_server):
    hass, entry, url = wine_server
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        page = await browser.new_page(
            viewport={"width": 390, "height": 844}, is_mobile=True
        )
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        panel = await open_panel(page, hass, url)
        box = panel.locator(".wine-dialog")
        await panel.get_by_role("button", name="Ajouter", exact=True).click()

        await box.get_by_role("textbox", name="Cuvée").fill("Les Terrasses")
        await box.get_by_role("textbox", name="Domaine").fill("Domaine des Mûriers")
        await box.get_by_role("spinbutton", name="Millésime").fill("2022")
        await box.get_by_role("spinbutton", name="Prix unitaire").fill("12.5")
        remark = box.get_by_role("textbox", name="Remarque")
        await expect(remark).to_have_value("")
        assert "Camille" not in await remark.evaluate("el => el.placeholder")
        await remark.fill("Offert par Camille")
        await remark.press("Enter")
        await page.keyboard.insert_text("Pour mon anniversaire")
        await expect(
            box.get_by_role("button", name="Service et carafage")
        ).to_have_attribute("aria-expanded", "false")
        await box.get_by_role("spinbutton", name="Début de garde").fill("2028")
        await expect(box.get_by_text("Ma dégustation")).to_have_count(0)
        await expect(box.get_by_role("spinbutton", name="Note sur 5")).to_have_count(0)
        await expect(box.locator('input[type="file"]')).to_have_count(0)
        await (
            box.locator("ha-control-number-buttons").get_by_role("button").last.click()
        )
        await (
            box.locator("ha-dialog-footer")
            .get_by_role("button", name="Ajouter", exact=True)
            .click()
        )

        await expect(panel.locator(".totals strong").first).to_have_text("2")
        wine = next(iter(entry.runtime_data.data["wines"].values()))
        assert wine["start"] == 2028 and "rating" not in wine and wine["price"] == 12.5
        await expect(panel.locator(".face .paper b")).to_have_text(
            "Domaine des Mûriers"
        )
        await expect(panel.locator(".face img")).to_have_count(0)
        assert "image" not in wine
        await panel.get_by_role("radio", name="Liste", exact=True).click()
        await expect(panel.locator(".list .paper")).to_be_visible()
        await expect(panel.locator(".face img")).to_have_count(0)
        await panel.locator(".face").click()
        await expect(panel.locator(".drawer img")).to_have_count(0)
        await expect(panel.locator(".drawer .paper b")).to_have_text(
            "Domaine des Mûriers"
        )
        await expect(panel.get_by_text("25 €")).to_be_visible()
        text = "Offert par Camille\nPour mon anniversaire"
        await expect(panel.locator("ha-card.drawer").get_by_text(text)).to_be_visible()
        await panel.get_by_role("button", name="Modifier le vin").click()
        await expect(remark).to_have_value(text)
        await remark.fill("Changement annulé")
        await box.get_by_role("spinbutton", name="Prix unitaire").fill("15")
        await (
            box.locator("ha-dialog-footer")
            .get_by_role("button", name="Annuler")
            .click()
        )
        await expect(box).to_have_count(0)
        assert next(iter(entry.runtime_data.data["wines"].values()))["price"] == 12.5
        await panel.locator(".face").click()
        await panel.get_by_role("button", name="Modifier le vin").click()
        await expect(box.locator('input[type="file"]')).to_have_count(0)
        await expect(remark).to_have_value(text)
        await box.get_by_role("spinbutton", name="Prix unitaire").fill("15")
        await box.get_by_role("button", name="Enregistrer").click()
        await expect(box).to_have_count(0)
        wine = next(iter(entry.runtime_data.data["wines"].values()))
        assert wine["price"] == 15 and "rating" not in wine
        assert wine["remark"] == text
        assert "image" not in wine
        await panel.locator(".face").click()
        await expect(panel.get_by_role("button", name="Offrir")).to_have_count(0)
        await panel.get_by_role(
            "button", name="Ouvrir une bouteille", exact=True
        ).click()
        await expect(panel.locator(".totals strong").first).to_have_text("1")
        assert entry.runtime_data.data["history"][-1]["action"] == "drink"
        assert not errors
        await browser.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(320, "dark"), (1440, "light")], indirect=True)
async def test_wine_remark(wine_server, page):
    """The remark belongs to the reference, independently of tasting comments."""
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=2)
    before = cellar.data
    panel = await open_panel(page, hass, url)
    drawer = panel.locator("ha-card.drawer")
    editor = panel.locator(".wine-editor")
    remark = editor.get_by_role("textbox", name="Remarque")
    previous = ""
    for text in ("Découvert à Lyon\n" + "A" * 150, "Offert par Camille", ""):
        await panel.locator(".face").click()
        await expect(drawer.get_by_text("Remarque", exact=True)).to_have_count(
            1 if previous else 0
        )
        if previous:
            await expect(drawer.get_by_text(previous)).to_be_visible()
            assert await drawer.locator(".scroll").evaluate(
                "el => el.scrollWidth <= el.clientWidth"
            )
        await drawer.get_by_role("button", name="Modifier le vin").click()
        await expect(remark).to_have_value(previous)
        await remark.fill(text)
        await check_width(panel)
        await editor.get_by_role("button", name="Enregistrer").click()
        await expect(editor).to_have_count(0)
        previous = text
    assert cellar.data["wines"] == before["wines"]
    assert cellar.data["history"] == before["history"]


@pytest.mark.asyncio
async def test_filters_and_read_only(wine_server):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    key, racks = await example(cellar)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        page = await browser.new_page(
            viewport={"width": 360, "height": 800}, is_mobile=True, color_scheme="dark"
        )
        now = datetime(2026, 12, 26, tzinfo=UTC)
        entry.runtime_data.publish(now)
        await page.clock.set_fixed_time(now)
        panel = await open_panel(page, hass, url, group="system-users")
        await expect(panel.get_by_role("button", name="Ajouter")).to_have_count(0)
        await expect(panel.locator(".step ha-icon-button")).to_have_count(0)
        try_request = """async (p,request)=>{
          try{await p._hass.callWS(request);return "allowed"}catch(err){return err.code}
        }"""
        error = await panel.evaluate(
            try_request,
            {
                "type": "wine_manager/write",
                "revision": cellar.data["revision"],
                "change": {
                    "action": "drink",
                    "id": key,
                    "rack": racks[1],
                    "quantity": 1,
                },
            },
        )
        assert error == "unauthorized"
        for action in ("status", "start", "stop", "apply", "discard"):
            error = await panel.evaluate(
                try_request, {"type": "wine_manager/complete_all", "action": action}
            )
            assert error == "unauthorized"
        error = await panel.evaluate(
            try_request,
            {
                "type": "wine_manager/identify_producers",
                "revision": cellar.data["revision"],
                "ids": [key],
            },
        )
        assert error == "unauthorized"
        await panel.get_by_role("button", name="Page suivante").click()
        await panel.locator(".face").first.click()
        await panel.get_by_role("button", name="Retour à la cave").click()
        await expect(panel.locator(".pagination")).to_contain_text("2 / 2")
        await panel.locator(".totals button").nth(1).click()
        await expect(panel.locator(".face")).to_have_count(1)
        await expect(panel.locator(".face")).to_contain_text("Estivale")
        totals = panel.locator(".totals strong")
        await expect(totals).to_have_text(["32", "4", "20", "8"])
        await expect(panel.locator(".pagination")).to_contain_text(
            "4 bouteilles · 1 référence"
        )
        await panel.locator(".totals button").nth(2).click()
        await expect(totals).to_have_text(["32", "4", "20", "8"])
        await expect(panel.locator(".pagination")).to_contain_text(
            "20 bouteilles · 5 références"
        )
        await panel.locator(".totals button").first.click()
        await expect(totals).to_have_text(["32", "4", "20", "8"])
        search = panel.get_by_role("searchbox", name="Rechercher un vin")
        await search.fill("muriers")
        await expect(totals).to_have_text(["6", "0", "6", "0"])
        await expect(panel.locator(".face")).to_have_count(1)
        await panel.locator(".face").click()
        await expect(panel.get_by_role("button", name="Modifier le vin")).to_have_count(
            0
        )
        await expect(
            panel.get_by_role("button", name="Modifier l’avis antérieur")
        ).to_have_count(0)
        await page.keyboard.press("Escape")
        await expect(panel.locator("ha-card.drawer")).to_have_count(0)
        await expect(search).to_have_value("muriers")
        await search.fill("")
        await expect(panel.locator(".face")).to_have_count(4)
        await panel.get_by_role("button", name="Filtrer et trier").click()
        await panel.get_by_role("button", name="Type de vin").click()
        await page.get_by_role("menuitem", name="Blanc").click()
        await panel.get_by_role("button", name="Trier par").click()
        await page.get_by_role("menuitem", name="Quantité").click()
        await panel.get_by_role("button", name="Appliquer").click()
        await expect(panel.locator(".wine-dialog")).to_have_count(0)
        await expect(panel.locator(".face")).to_have_count(2)
        await expect(panel.locator(".face").first).to_contain_text("Chablis")
        await expect(totals).to_have_text(["9", "0", "3", "6"])
        await panel.get_by_role("radio", name="Liste", exact=True).click()
        await panel.locator(".totals button").nth(2).click()
        await expect(totals).to_have_text(["9", "0", "3", "6"])
        await expect(panel.locator('.legend [data-sort="Nom"]')).to_have_text("1 vin")
        await expect(panel.locator('.legend [data-sort="Quantité"]')).to_have_text(
            "3 bouteilles"
        )
        await search.fill("Chablis")
        await expect(panel.locator(".face")).to_have_count(0)
        await expect(totals).to_have_text(["6", "0", "0", "6"])
        await panel.locator(".totals button").first.click()
        await expect(search).to_have_value("Chablis")
        await expect(panel.locator(".face")).to_have_count(1)
        await expect(totals).to_have_text(["6", "0", "0", "6"])
        await panel.locator(".totals button").nth(2).click()
        await panel.get_by_role("button", name="À déguster", exact=True).click()
        await expect(search).to_have_value("Chablis")
        await expect(panel.locator(".face")).to_have_count(1)
        await search.fill("Gamay")
        await expect(totals).to_have_text(["0", "0", "0", "0"])
        await search.fill("")
        await expect(totals).to_have_text(["9", "0", "3", "6"])
        await panel.get_by_role("radio", name="Clayettes", exact=True).click()
        await expect(panel.locator(".occupation strong")).to_have_text("32 bouteilles")
        await panel.get_by_role("button", name="Localiser", exact=True).click()
        box = panel.locator(".wine-dialog")
        await box.get_by_role("textbox").fill("muriers")
        await expect(box.locator(".matches ha-list-item-button")).to_have_count(1)
        await box.get_by_role("button", name="Les Terrasses").click()
        await expect(panel.locator(".current")).to_have_count(4)
        await expect(panel.locator(".other")).to_have_count(2)
        await change(cellar, "drink", id=key, rack=racks[3], quantity=1)
        await expect(panel.locator(".other")).to_have_count(1)
        await expect(panel.get_by_role("button", name="Ouvrir ici")).to_have_count(0)
        await expect(panel.get_by_role("button", name="Déplacer")).to_have_count(0)
        await expect(panel.locator(".cork[draggable=true]")).to_have_count(0)
        await check_width(panel)
        await browser.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(320, "dark"), (1280, "light")], indirect=True)
async def test_locate_pages_and_search(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(cellar, "rack", name="Haut")
    rack = next(iter(cellar.data["racks"]))
    for i in range(41):
        wine = {"producer": f"Clos {i:03d}", "color": "Rouge"}
        if i < 9:
            wine["region"] = "Alsace"
        await change(cellar, "create", wine=wine, rack=rack, quantity=2)
    panel = await open_panel(page, hass, url)
    for _ in range(2):
        await panel.get_by_role("button", name="Page suivante").click()
    start = await panel.locator(".grid .face").first.inner_text()
    await panel.locator(".grid .position").first.click()
    await panel.get_by_role("button", name="Localiser", exact=True).click()
    box = panel.locator(".wine-dialog")
    items = box.locator(".matches ha-list-item-button")
    next_page = box.get_by_role("button", name="Page suivante")
    await expect(items).to_have_count(20)
    await next_page.press("Enter")
    await expect(items.first).to_contain_text("Clos 020")
    await next_page.click()
    await expect(items).to_have_count(1)
    await expect(next_page).to_be_disabled()
    await box.get_by_role("button", name="Page précédente").click()
    query = box.get_by_role("textbox")
    await query.fill("inconnu")
    await expect(box.get_by_text("Aucun résultat")).to_be_visible()
    await query.fill("Clos 040")
    await expect(items).to_have_count(1)
    await expect(next_page).to_have_count(0)
    await check_width(panel)
    await items.first.click()
    await expect(panel.locator(".where")).to_contain_text("Clos 040")
    await expect(panel.locator(".current")).to_have_text("×2")
    await panel.get_by_role("radio", name="Grille", exact=True).click()
    await expect(panel.locator(".pagination")).to_contain_text("3 /")
    await expect(panel.locator(".grid .face").first).to_have_text(
        start, use_inner_text=True
    )
    search = panel.get_by_role("searchbox", name="Rechercher un vin")
    await search.fill("Alsace")
    await expect(panel.locator(".pagination")).to_contain_text("1 /")
    # The last page disappears while viewing the plan.
    mobile = page.viewport_size["width"] < 650
    for _ in range(2 if mobile else 1):
        await panel.get_by_role("button", name="Page suivante").click()
    await expect(panel.locator(".grid .wine")).to_have_count(1)
    await panel.get_by_role("radio", name="Clayettes", exact=True).click()
    key = next(iter(cellar.data["wines"]))
    await change(cellar, "drink", id=key, rack=rack, quantity=2)
    await expect(panel.locator(".occupation strong")).to_have_text("80 bouteilles")
    await panel.get_by_role("radio", name="Grille", exact=True).click()
    await expect(search).to_have_value("Alsace")
    await expect(panel.locator(".grid .wine")).to_have_count(4 if mobile else 8)
    await expect(panel.locator(".grid .wine").last).to_contain_text("Clos 008")


@pytest.mark.asyncio
async def test_rack_capacity(wine_server):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    key, racks = await example(cellar)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        page = await browser.new_page(
            viewport={"width": 320, "height": 700}, is_mobile=True
        )
        panel = await open_panel(page, hass, url)
        box = panel.locator(".wine-dialog")

        def button(name):
            return panel.get_by_role("button", name=name, exact=True)

        await check_width(panel)
        await panel.locator(".face").first.click()
        await button("Retour à la cave").click()
        await panel.get_by_role("radio", name="Clayettes", exact=True).click()
        await check_width(panel)
        await button("Ajouter une clayette").click()
        await box.get_by_role("spinbutton").fill("3")
        await box.get_by_role("button", name="Enregistrer").click()
        await expect(panel.locator(".shelf")).to_have_count(7)
        await button("Ajouter sur Clayette 3").click()
        await (
            box.locator("ha-control-number-buttons").get_by_role("button").last.click()
        )
        await expect(box.get_by_text("Place insuffisante", exact=False)).to_be_visible()
        await box.get_by_role("button", name="Ajouter", exact=True).click()
        assert cellar.data["wines"][key]["stock"] == {racks[1]: 4, racks[3]: 2}
        await box.get_by_role("button", name="Emplacement").click()
        await page.get_by_role("menuitem", name="Clayette 7").click()
        await box.get_by_role("button", name="Ajouter", exact=True).click()
        await expect(panel.locator(".occupation strong")).to_have_text("34 bouteilles")
        new = list(cellar.data["racks"])[-1]
        assert cellar.data["wines"][key]["stock"] == {racks[1]: 4, racks[3]: 2, new: 2}
        await button("Modifier Clayette 7").click()
        await box.get_by_role("textbox").fill("Dernière rangée")
        await box.get_by_role("button", name="Enregistrer").click()
        await expect(button("Modifier Dernière rangée")).to_be_visible()
        assert cellar.data["racks"][new]["name"] == "Dernière rangée"
        await browser.close()


@pytest_asyncio.fixture
async def mobile_page(request):
    engine = getattr(request, "param", "chromium")
    async with async_playwright() as pw:
        browser = await getattr(pw, engine).launch(
            executable_path=os.getenv(f"{engine.upper()}_PATH")
        )
        yield await browser.new_page(
            viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True
        )
        await browser.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("slow", [False, True])
async def test_double_tap_last_bottle(wine_server, mobile_page, monkeypatch, slow):
    """The next wine slides into the same spot when the first one runs out."""
    hass, entry, url = wine_server
    page = mobile_page
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=1)
    rack = next(iter(cellar.data["racks"]))
    await change(cellar, "create", wine={**WINE, "format": 150}, rack=rack, quantity=1)
    if slow:
        save = cellar.store.async_save

        async def delayed_save(data):
            await asyncio.sleep(0.65)
            await save(data)

        monkeypatch.setattr(cellar.store, "async_save", delayed_save)

    panel = await open_panel(page, hass, url)
    await expect(panel.locator(".area").last).to_contain_text("150 cl")
    minus = panel.locator(".step ha-icon-button").first
    bounds = await minus.bounding_box()
    await minus.tap()
    await expect(panel.locator(".totals strong").first).to_have_text("1")
    # Repeat the same physical tap, even if the review prompt already covers the next bottle.
    await page.touchscreen.tap(
        bounds["x"] + bounds["width"] / 2, bounds["y"] + bounds["height"] / 2
    )
    await panel.evaluate("p => p._hass.callWS({type:'get_config'})")
    await hass.async_block_till_done()
    assert len(cellar.data["history"]) == 3
    await expect(panel.locator(".face")).to_contain_text("150 cl")


@pytest.mark.asyncio
async def test_restock_location(wine_server, mobile_page):
    hass, entry, url = wine_server
    page = mobile_page
    cellar = entry.runtime_data
    key, racks = await example(cellar)
    panel = await open_panel(page, hass, url)
    box = panel.locator(".wine-dialog")
    await panel.get_by_role("button", name="Ajouter", exact=True).click()
    save = box.get_by_role("button", name="Ajouter", exact=True)
    await expect(box.locator(".choice")).to_contain_text("6 bouteilles en cave")
    await save.click()
    await expect(box.get_by_text("Choisissez la clayette.")).to_be_visible()
    await box.get_by_role("button", name="Vin", exact=False).first.click()
    await page.get_by_role("menuitem", name="Gamay").click()
    await expect(box.locator(".choice")).to_contain_text("5 bouteilles en cave")
    await save.click()
    await expect(panel.locator(".totals strong").first).to_have_text("33")
    gamay = next(w for w in cellar.data["wines"].values() if w["wine"] == "Gamay")
    assert gamay["stock"] == {racks[2]: 6}
    assert cellar.data["wines"][key]["stock"] == {racks[1]: 4, racks[3]: 2}
    await expect(box).to_have_count(0)
    revision = cellar.data["revision"]
    await panel.get_by_role("searchbox", name="Rechercher un vin").fill("Gamay")
    await expect(panel.locator(".face")).to_contain_text("Gamay")
    await panel.get_by_role(
        "button", name="Ajouter une bouteille de Domaine des Pins · Gamay"
    ).click()
    await expect(
        box.get_by_text("Place insuffisante. Essayez Clayette 1.")
    ).to_be_visible()
    await save.click()
    await expect(save).to_be_visible()
    assert cellar.data["revision"] == revision


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(320, "light"), (1280, "dark")], indirect=True)
async def test_restock_duplicate_from_editor(wine_server, page):
    """Keep the original wine and write exactly one confirmed movement."""
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    key, racks = await example(cellar)
    for variant in ({"vintage": 2021}, {"format": 150}):
        await change(
            cellar, "create", wine={**WINE, **variant}, rack=racks[3], quantity=1
        )
    before = cellar.data
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("button", name="Ajouter", exact=True).click()
    await panel.get_by_role("button", name="Créer une nouvelle référence").click()
    editor = panel.locator(".wine-editor")
    await editor.get_by_role("textbox", name="Domaine").fill("DOMAINE des Mûriers")
    await editor.get_by_role("textbox", name="Cuvée").fill("Les  Terrasses")
    await editor.get_by_role("spinbutton", name="Millésime").fill("2022")
    await editor.get_by_role("spinbutton", name="Prix unitaire").fill("14.5")
    remark = editor.get_by_role("textbox", name="Remarque")
    await remark.fill("Brouillon à conserver")
    await editor.locator("ha-control-number-buttons").get_by_role("button").last.click()
    place = editor.get_by_role("button", name="Emplacement")
    save = editor.locator("ha-dialog-footer").get_by_role(
        "button", name="Ajouter", exact=True
    )
    await place.click()
    await page.get_by_role("menuitem", name="Clayette 3").click()
    await save.click()
    await expect(editor.get_by_text("Place insuffisante", exact=False)).to_be_visible()
    await place.click()
    await page.get_by_role("menuitem", name="Clayette 6").click()
    if page.viewport_size["width"] < 650:
        bounds = await save.bounding_box()
        x = bounds["x"] + bounds["width"] / 2
        y = bounds["y"] + bounds["height"] / 2
        await page.touchscreen.tap(x, y)
        await page.wait_for_timeout(90)
        await page.touchscreen.tap(x, y)
    else:
        await save.click()
    confirm = panel.locator(".wine-dialog:has(.restock)")
    await expect(confirm.locator(".choice")).to_contain_text("6 bouteilles en cave")
    await expect(confirm.locator(".restock")).to_contain_text(
        "2 bouteilles à ajouter · Clayette 6"
    )
    await expect(confirm.locator(".restock")).to_contain_text("8 bouteilles")
    await check_width(panel)
    await confirm.get_by_role("button", name="Retour", exact=True).click()
    await expect(remark).to_have_value("Brouillon à conserver")
    assert cellar.data is before
    await save.click()
    await confirm.get_by_role("button", name="Ajouter au stock").dblclick()
    await expect(editor).to_have_count(0)
    await expect(panel.locator(".totals strong").first).to_have_text("36")
    assert cellar.data["wines"][key] == dict(
        before["wines"][key], stock={racks[1]: 4, racks[3]: 2, racks[5]: 2}
    )
    assert len(cellar.data["history"]) == len(before["history"]) + 1
    movement = cellar.data["history"][-1]
    assert movement["wine"] == key and not movement["created"]
    assert movement["price"] == 14.5


@pytest.mark.asyncio
async def test_cancel_manual_creation(wine_server, mobile_page):
    hass, entry, url = wine_server
    page = mobile_page
    panel = await open_panel(page, hass, url)
    box = panel.locator(".wine-dialog")
    await panel.get_by_role("button", name="Ajouter", exact=True).click()
    await box.get_by_role("textbox", name="Domaine").fill("Domaine des Pins")
    await box.get_by_role("textbox", name="Cuvée", exact=True).fill("Gamay")
    await expect(box.locator('input[type="file"]')).to_have_count(0)

    await box.locator("ha-dialog-footer").get_by_role("button", name="Annuler").click()
    await expect(box).to_have_count(0)
    assert not entry.runtime_data.data["wines"]
    assert not entry.runtime_data.data["history"]


@pytest.mark.asyncio
async def test_live_inventory_preserves_search_and_detail(wine_server, mobile_page):
    """A movement from another device should not interrupt the user's reading."""
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    key, racks = await example(cellar)
    panel = await open_panel(mobile_page, hass, url)
    handle = await panel.element_handle()
    total = panel.locator(".totals strong").first
    search = panel.get_by_role("searchbox", name="Rechercher un vin")
    await search.fill("Gamay")
    await expect(total).to_have_text("5")
    await change(cellar, "drink", id=key, rack=racks[1], quantity=1)
    await mobile_page.wait_for_function("p => p.stock.total === 31", arg=handle)
    await expect(total).to_have_text("5")
    await expect(search).to_be_focused()
    await expect(search).to_have_value("Gamay")
    await panel.locator(".face").click()
    await expect(panel.locator("ha-card.drawer")).to_be_visible()
    await change(cellar, "drink", id=key, rack=racks[1], quantity=1)
    await mobile_page.wait_for_function("p => p.stock.total === 30", arg=handle)
    await expect(total).to_have_text("5")
    await expect(panel.locator("ha-card.drawer")).to_be_visible()
    await mobile_page.keyboard.press("Escape")
    await expect(panel.locator(".face")).to_contain_text("Gamay")
    gamay = await panel.locator(".wine").get_attribute("data-id")
    await change(cellar, "drink", id=gamay, rack=racks[2], quantity=1)
    await expect(total).to_have_text("4")
    before = cellar.data
    wine = {k: v for k, v in before["wines"][gamay].items() if k != "stock"}
    await change(cellar, "edit", id=gamay, wine={**wine, "wine": "Érables"})
    await expect(total).to_have_text("0")
    await search.fill("erables")
    await expect(total).to_have_text("4")
    await cellar.commit_import({**before, "revision": cellar.data["revision"]}, None)
    await expect(total).to_have_text("0")
    await search.fill("Gamay")
    await expect(total).to_have_text("4")
    await search.fill("")
    await expect(total).to_have_text("29")


@pytest.mark.asyncio
async def test_undo_manual_creation(wine_server, mobile_page):
    hass, entry, url = wine_server
    panel = await open_panel(mobile_page, hass, url)
    box = panel.locator(".wine-dialog")
    await panel.get_by_role("button", name="Ajouter", exact=True).click()
    await box.get_by_role("textbox", name="Domaine").fill("Domaine des Pins")
    await box.get_by_role("textbox", name="Cuvée", exact=True).fill("Gamay")
    await expect(box.locator('input[type="file"]')).to_have_count(0)
    await (
        box.locator("ha-dialog-footer")
        .get_by_role("button", name="Ajouter", exact=True)
        .click()
    )
    await expect(panel.locator(".face .paper b")).to_have_text("Domaine des Pins")
    await expect(panel.locator(".face img")).to_have_count(0)
    await mobile_page.locator("ha-toast").get_by_role("button", name="Annuler").click()
    await expect(panel.get_by_text("Votre cave est vide")).to_be_visible()
    assert not entry.runtime_data.data["wines"]
    assert entry.runtime_data.data["history"][-1]["cancelled_at"]


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(320, "dark"), (1440, "light")], indirect=True)
async def test_blend(wine_server, page):
    hass, entry, url = wine_server
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("button", name="Ajouter", exact=True).click()
    box = panel.locator(".wine-dialog")

    save = box.locator("ha-dialog-footer").get_by_role(
        "button", name="Ajouter", exact=True
    )
    await box.get_by_role("textbox", name="Cuvée").fill("Les Pierres")
    await save.click()
    await expect(box.get_by_text("Indiquez le domaine.")).to_be_visible()
    assert not entry.runtime_data.data["wines"]
    await box.get_by_role("textbox", name="Cuvée").fill("")
    await box.get_by_role("textbox", name="Domaine").fill("Domaine des Mûriers")
    await box.get_by_role("spinbutton", name="Millésime").fill("2022")
    await box.get_by_role("button", name="Format * 75 cl").click()
    await page.get_by_role("option", name="37,5 cl", exact=True).click()
    toolbar = box.get_by_role("toolbar", name="Cépages")

    async def add(query, option):
        await toolbar.get_by_role("button", name="Ajouter", exact=True).click()
        await (
            page.get_by_role("dialog", name="Cépages")
            .get_by_role("textbox")
            .fill(query)
        )
        await page.get_by_role("option", name=option, exact=True).click()

    await add("Syr", "Syrah")
    await add("Gren", "Grenache")
    await add("Test rare", 'Ajouter un élément personnalisé "Test rare"')
    await check_width(panel)
    await toolbar.get_by_role("button", name="Remove Test rare").click()
    await save.click()
    await expect(box).to_have_count(0)
    wine = next(iter(entry.runtime_data.data["wines"].values()))
    assert wine["producer"] == "Domaine des Mûriers" and "wine" not in wine
    assert wine["format"] == 37.5 and wine["grapes"] == "Syrah, Grenache"
    await panel.locator(".face").click()
    await expect(panel.locator("ha-card.drawer .grapes")).to_contain_text(
        "Syrah, Grenache"
    )
    await panel.get_by_role("button", name="Modifier le vin").click()
    await expect(
        toolbar.get_by_role("button", name="Syrah", exact=True)
    ).to_be_visible()
    await expect(box.get_by_role("button", name="Format * 37,5 cl")).to_be_visible()
    await box.get_by_role("button", name="Format * 37,5 cl").click()
    await page.get_by_role("dialog", name="Format").get_by_role("textbox").fill("72,5")
    await page.get_by_role("option", name="Ajouter un élément personnalisé").click()
    await box.get_by_role("button", name="Enregistrer").click()
    await expect(box).to_have_count(0)
    wine = next(iter(entry.runtime_data.data["wines"].values()))
    assert wine["format"] == 72.5 and wine["grapes"] == "Syrah, Grenache"
    await check_width(panel)


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(320, "dark"), (1440, "light")], indirect=True)
async def test_incomplete_filter(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(cellar, "rack", name="Haut")
    (rack,) = cellar.data["racks"]
    base = {
        "producer": "Domaine du Val",
        "color": "Rouge",
        "country": "FR",
        "region": "Bourgogne",
        "grapes": "Pinot noir",
    }
    for wine in (
        dict(base, score_red_meat=0),
        dict(base, wine="Le Clos"),
        dict(base, wine="La Côte", pairing="Agneau"),
        dict(base, wine="Les Pins", color="Blanc", grapes="Chardonnay"),
    ):
        await change(cellar, "create", rack=rack, wine=wine, quantity=2)
    panel = await open_panel(page, hass, url)
    dialog = panel.locator(".wine-dialog")
    filters = panel.get_by_role("button", name="Filtrer et trier")
    await filters.click()
    await dialog.locator("ha-switch").click()
    await dialog.get_by_role("button", name="Type de vin").click()
    await page.get_by_role("menuitem", name="Rouge").click()
    await check_width(panel)
    await dialog.get_by_role("button", name="Appliquer").click()
    await expect(dialog).to_have_count(0)
    await expect(panel.locator(".face")).to_have_count(1)
    await expect(panel.locator(".face")).to_contain_text("Le Clos")
    await expect(panel.locator(".face .missing")).to_have_text("Accords")
    totals = panel.locator(".totals strong")
    await expect(totals).to_have_text(["2", "0", "0", "0"])
    await check_width(panel)
    await panel.get_by_role("radio", name="Liste", exact=True).click()
    await panel.locator(".face").click()
    await expect(panel.locator("ha-card.drawer .missing")).to_contain_text("Accords")
    await page.keyboard.press("Escape")
    await expect(panel.locator(".face")).to_have_count(1)
    key = next(k for k, w in cellar.data["wines"].items() if w.get("wine") == "Le Clos")
    await change(
        cellar, "edit", id=key, wine=dict(base, wine="Le Clos", pairing="Viande rouge")
    )
    await expect(panel.locator(".empty")).to_contain_text("Aucun résultat")
    await expect(totals).to_have_text(["0", "0", "0", "0"])
    await panel.get_by_role("button", name="À compléter", exact=True).click()
    await expect(panel.locator(".face")).to_have_count(3)
    await expect(totals).to_have_text(["6", "0", "0", "0"])
    await filters.click()
    await dialog.get_by_role("button", name="Réinitialiser").click()
    await expect(panel.locator(".face")).to_have_count(4)
    await expect(totals).to_have_text(["8", "0", "0", "0"])
    await check_width(panel)
    if page.viewport_size["width"] == 320:
        # Legacy bottles may have a cuvée but no producer.
        first, second = list(cellar.data["wines"])[:2]
        cellar.data["wines"][first] = {
            **cellar.data["wines"][first],
            "producer": WINE["producer"],
        }
        del cellar.data["wines"][first]["region"]
        cellar.data["wines"][second] = {
            "wine": "Le Clos",
            "color": "Rouge",
            "format": 75,
            "stock": {rack: 2},
        }
        cellar.publish()
        await filters.click()
        await dialog.locator("ha-switch").click()
        await dialog.get_by_role("button", name="Appliquer").click()
        await expect(dialog).to_have_count(0)
        await expect(panel.locator(".summary .missing").nth(1)).to_have_text(
            "Domaine · Pays · Région · Cépages · Accords"
        )
        await expect(panel.locator(".summary strong").first).to_have_text(
            WINE["producer"]
        )
        for view in ("Liste", "Grille"):
            await panel.get_by_role("radio", name=view, exact=True).click()
            for width in (320, 360, 390):
                await page.set_viewport_size({"width": width, "height": 844})
                assert await panel.locator(
                    ".summary .missing, .summary strong"
                ).evaluate_all(
                    """items => items.every(el => el.scrollWidth <= el.clientWidth + 1 &&
                        el.scrollHeight <= el.clientHeight + 1)"""
                )
                if view == "Grille":
                    steps = panel.locator(".grid .step")
                    assert await steps.evaluate_all("""([a, b]) =>
                        Math.abs(a.getBoundingClientRect().y - b.getBoundingClientRect().y) < 1
                    """)
                await check_width(panel)


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(390, "dark"), (1440, "light")], indirect=True)
async def test_move_from_wine_detail(wine_server, page):
    """A transfer only takes bottles from the selected shelf."""
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    key, racks = await example(cellar)
    panel = await open_panel(page, hass, url)
    await panel.locator(".face").first.click()
    await expect(panel.locator(".drawer footer ha-button")).to_have_text(
        ["Déplacer", "Ouvrir une bouteille"]
    )
    await panel.locator(".drawer").get_by_role("button", name="Déplacer").click()
    box = panel.locator(".wine-dialog")
    amount = box.get_by_role("spinbutton", name="Quantité")

    async def check_amount(n):
        await expect(amount).to_have_attribute("aria-valuemax", str(n))
        await expect(amount).to_have_attribute("aria-valuenow", str(n))
        await expect(
            box.locator("ha-control-number-buttons").get_by_role("button").last
        ).to_be_disabled()

    await check_amount(6)
    for shelf, count in [(2, 4), (4, 2)]:
        await box.get_by_role("button", name="Départ").click()
        await page.get_by_role("menuitem", name=f"Clayette {shelf}").click()
        await check_amount(count)
    await box.get_by_role("button", name="Destination").click()
    await page.get_by_role("menuitem", name="Clayette 6").click()
    await amount.press("ArrowUp")
    await check_amount(2)
    await check_width(panel)
    await box.get_by_role("button", name="Déplacer", exact=True).click()
    await expect(box).to_have_count(0)
    assert cellar.data["wines"][key]["stock"] == {racks[1]: 4, racks[5]: 2}
    await expect(panel.locator(".totals strong").first).to_have_text("32")


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(320, "light"), (1440, "dark")], indirect=True)
async def test_move_from_plan(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(cellar, "rack", name="5")
    await change(cellar, "rack", name="Bas", capacity=2)
    await change(cellar, "rack", name="À ranger")
    source, target, loose = cellar.data["racks"]
    await change(cellar, "create", wine=WINE, rack=source, quantity=3)
    await change(
        cellar,
        "create",
        wine={"producer": "Maison Test", "color": "Blanc"},
        rack=loose,
        quantity=1,
    )
    key = next(iter(cellar.data["wines"]))
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("radio", name="Clayettes", exact=True).click()
    shelves = panel.locator(".shelf")
    cork = shelves.first.locator(".cork").first
    await expect(cork).to_have_text("2022")
    await expect(shelves.first).to_contain_text("Clayette 5")
    await expect(shelves.first).to_contain_text("3 bouteilles")
    await expect(shelves.last.locator(".cork").first).to_have_text("—")
    await expect(panel.locator(".rack-legend")).to_contain_text(
        "Millésime non renseigné"
    )
    if page.viewport_size["width"] > 600:
        await cork.drag_to(shelves.nth(1))
        await expect(shelves.nth(1)).to_contain_text("1 / 2 bouteilles")
        assert cellar.data["wines"][key]["stock"] == {source: 2, target: 1}
        await page.locator("ha-toast").get_by_role("button", name="Annuler").click()
        await expect(shelves.first).to_contain_text("3 bouteilles")
        await cork.press("Enter")
    else:
        await cork.tap()
    await panel.locator(".where").get_by_role("button", name="Déplacer").click()
    box = panel.locator(".wine-dialog")
    await expect(box.get_by_role("button", name="Départ")).to_contain_text("Clayette 5")
    amount = box.get_by_role("spinbutton", name="Quantité")
    await expect(amount).to_have_attribute("aria-valuenow", "3")
    await expect(amount).to_have_attribute("aria-valuemax", "3")
    await box.locator("ha-control-number-buttons").get_by_role("button").first.click()
    await box.get_by_role("button", name="Destination").click()
    await page.get_by_role("menuitem", name="Bas").click()
    await expect(amount).to_have_attribute("aria-valuenow", "2")
    await check_width(panel)
    await box.get_by_role("button", name="Déplacer", exact=True).click()
    await expect(box).to_have_count(0)
    await expect(shelves.nth(1)).to_contain_text("2 / 2 bouteilles")
    assert cellar.data["wines"][key]["stock"] == {source: 1, target: 2}
    await panel.get_by_role("link", name="Historique").click()
    await expect(panel.locator(".movement").first).to_contain_text("Déplacement")
    await expect(panel.locator(".movement").first).to_contain_text("Clayette 5 → Bas")
    await expect(panel.locator(".movement").first).to_contain_text("×2")
    await check_width(panel)


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(390, "dark"), (1440, "light")], indirect=True)
async def test_deep_plan_selection(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    for i in range(18):
        await change(cellar, "rack", name=f"Clayette {i}", capacity=10)
    rack = list(cellar.data["racks"])[12]
    await change(cellar, "create", wine=WINE, rack=rack, quantity=2)
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("radio", name="Clayettes", exact=True).click()
    cork = panel.locator(".cork:not(.slot)").first
    await cork.evaluate("c => c.scrollIntoView({block:'center',behavior:'instant'})")
    await expect(cork).to_be_in_viewport()
    original = await cork.element_handle()
    top = (await cork.bounding_box())["y"]
    await cork.click()
    await expect(panel.locator(".where")).to_be_in_viewport()
    await expect(panel.locator(".current")).to_have_count(2)
    assert await original.evaluate("el => el.isConnected")
    assert (await cork.bounding_box())["y"] == pytest.approx(top, abs=1)


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(1440, "light")], indirect=True)
async def test_engraving_and_grouped_drop(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(cellar, "rack", name="Haut")
    await change(cellar, "rack", name="Bas", capacity=1)
    source, target = cellar.data["racks"]
    await change(cellar, "create", wine=WINE, rack=source, quantity=25)
    key = next(iter(cellar.data["wines"]))
    for i, domain in enumerate(
        [
            " DOMAINE des Muriers ",
            "Maison du Lac",
            "La Source",
            "Domaine Clara",
            "Clos des Iris",
            "Le Moulin",
            "Maison Roy",
        ]
    ):
        wine = dict(WINE, producer=domain, vintage=2010 + i, wine="La Côte")
        await change(cellar, "create", wine=wine, rack=source, quantity=1)
    panel = await open_panel(page, hass, url)
    labels = panel.locator(".grid .cover")
    await expect(labels).to_have_count(8)
    estates = await labels.evaluate_all("els => els.map(el => el.dataset.estate)")
    assert estates[0] == estates[1] and len(set(estates)) >= 5
    await panel.get_by_role("radio", name="Clayettes", exact=True).click()
    shelves = panel.locator(".shelf")
    cork = shelves.first.locator(".cork").first
    await expect(cork).to_have_text("×25")
    await cork.drag_to(shelves.last)
    box = panel.locator(".wine-dialog")
    await expect(box.get_by_role("button", name="Destination")).to_contain_text("Bas")
    amount = box.get_by_role("spinbutton", name="Quantité")
    await expect(amount).to_have_attribute("aria-valuenow", "25")
    await expect(amount).to_have_attribute("aria-valuemax", "25")
    await box.get_by_role("button", name="Déplacer", exact=True).click()
    await expect(box).to_contain_text("Place insuffisante")
    assert cellar.data["wines"][key]["stock"] == {source: 25}
    await amount.press("Home")
    await box.get_by_role("button", name="Déplacer", exact=True).click()
    await expect(box).to_have_count(0)
    assert cellar.data["wines"][key]["stock"] == {source: 24, target: 1}


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(360, "dark"), (1440, "light")], indirect=True)
async def test_rate_from_history_and_opening(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(
        cellar,
        "create",
        wine={"producer": "Maison des Pins", "color": "Blanc"},
        quantity=2,
    )
    panel = await open_panel(page, hass, url)
    box = panel.locator(".tasting-dialog")
    minus = panel.locator(".step ha-icon-button").first
    await minus.click()
    await expect(
        box.get_by_role("button", name="Enregistrer la note", exact=True)
    ).to_be_disabled()
    await box.get_by_role("button", name="Plus tard").click()
    await expect(box).to_have_count(0)
    await expect(panel.locator(".totals strong").first).to_have_text("1")
    await panel.get_by_role("link", name="Historique").click()
    await panel.get_by_role("button", name="Noter", exact=True).click()
    await expect(box.get_by_role("button", name="Annuler la sortie")).to_have_count(0)
    await box.get_by_role("button", name="4 sur 5", exact=True).click()
    await box.get_by_role("textbox").fill("Bien équilibré")
    await box.get_by_role("button", name="Enregistrer").click()
    await expect(box).to_have_count(0)
    await expect(panel.locator(".review-note")).to_have_text("Bien équilibré")
    await panel.get_by_role("button", name="4 / 5", exact=True).click()
    await expect(box.get_by_role("textbox")).to_have_value("Bien équilibré")
    await box.get_by_role("textbox").fill("Bien équilibré, fruité")
    await box.get_by_role("button", name="Enregistrer").click()
    await expect(box).to_have_count(0)
    await expect(panel.locator(".review-note")).to_have_text("Bien équilibré, fruité")
    await check_width(panel)
    await panel.get_by_role("link", name="Ma cave").click()
    await expect(panel.locator(".rating")).to_have_text("4,0")
    await minus.click()
    await box.get_by_role("button", name="5 sur 5", exact=True).click()
    await box.get_by_role("button", name="Enregistrer").click()
    await expect(box).to_have_count(0)
    await panel.get_by_role("link", name="Historique").click()
    await expect(panel.locator(".review-row")).to_have_count(2)
    await panel.locator(".movement").first.click()
    await expect(panel.locator("ha-card.drawer")).to_contain_text(
        "Moyenne · 2 dégustations"
    )
    await expect(panel.locator("ha-card.drawer .rating")).to_have_text("4,5")
    reviews = panel.locator(".drawer .wine-review")
    await expect(reviews).to_have_count(2)
    await expect(reviews.last).to_contain_text("Bien équilibré, fruité")
    edit = reviews.last.get_by_role("button", name="Modifier", exact=True)
    await edit.press("Enter")
    clear = box.get_by_role("button", name="Supprimer le commentaire")
    await clear.click()
    await expect(box.get_by_role("textbox")).to_have_value("")
    await box.get_by_role("button", name="Annuler", exact=True).click()
    await expect(box).to_have_count(0)
    await expect(panel.locator(".review-note")).to_have_text("Bien équilibré, fruité")
    await panel.locator(".movement").first.click()
    await edit.click()
    await clear.click()
    await box.get_by_role("button", name="Enregistrer").click()
    await expect(box).to_have_count(0)
    await expect(panel.locator(".review-note")).to_have_count(0)
    assert cellar.data["history"][1]["tasting"] == {"rating": 4}
    assert cellar.data["history"][2]["tasting"] == {"rating": 5}
    assert len(cellar.data["history"]) == 3
    assert not next(iter(cellar.data["wines"].values()))["stock"]


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(360, "dark"), (1440, "light")], indirect=True)
async def test_legacy_rating_without_opening(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    wine = {"producer": "Les Roches", "color": "Rouge", "rating": 5, "remark": "Cadeau"}
    await change(cellar, "create", wine=wine, quantity=3)
    (key,) = cellar.data["wines"]
    before = cellar.data
    panel = await open_panel(page, hass, url)
    box = panel.locator(".tasting-dialog")
    edit = panel.get_by_role("button", name="Modifier l’avis antérieur")
    clear = box.get_by_role("button", name="Supprimer la note")
    save = box.get_by_role("button", name="Enregistrer")
    await panel.locator(".face").click()
    await expect(panel.locator(".drawer .rating")).to_have_text("5,0")
    await edit.press("Enter")
    await expect(box.locator(".stars .lit")).to_have_count(5)
    await clear.click()
    await expect(box.locator(".stars .lit")).to_have_count(0)
    await expect(clear).to_be_hidden()
    await expect(save).to_be_enabled()
    await box.get_by_role("button", name="Annuler").click()
    await expect(box).to_have_count(0)
    assert cellar.data == before

    await panel.locator(".face").click()
    await edit.click()
    await clear.click()
    await box.get_by_role("button", name="4 sur 5", exact=True).click()
    await expect(clear).to_be_visible()
    await save.click()
    await expect(box).to_have_count(0)
    await expect(panel.locator(".rating")).to_have_text("4,0")
    await panel.locator(".face").click()
    await edit.click()
    await clear.click()
    await check_width(panel)
    await save.click()
    await expect(box).to_have_count(0)
    await expect(panel.locator(".rating")).to_have_count(0)
    await panel.locator(".face").click()
    await expect(panel.locator("ha-card.drawer")).to_contain_text(
        "Aucune note de dégustation"
    )
    await expect(edit).to_have_count(0)
    expected = before["wines"][key].copy()
    del expected["rating"]
    assert cellar.data["wines"][key] == expected
    assert cellar.data["history"] == before["history"]


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(320, "light"), (1280, "dark")], indirect=True)
async def test_legacy_comment_from_wine(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=2)
    (key,) = cellar.data["wines"]
    (rack,) = cellar.data["racks"]
    await change(cellar, "drink", id=key, rack=rack, quantity=1)
    await change(cellar, "taste", id=key, movement=1, tasting={"rating": 3})
    before = cellar.data
    panel = await open_panel(page, hass, url)
    box = panel.locator(".wine-dialog")
    for comment in (WINE["notes"], "Poivré"):
        await panel.locator(".face").click()
        review = panel.locator(".wine-review").filter(has_text=comment)
        await review.get_by_role("button", name="Modifier").click()
        await expect(box.get_by_role("textbox")).to_have_value(comment)
        if comment == WINE["notes"]:
            await box.get_by_role("textbox").fill("Poivré")
        else:
            await box.get_by_role("button", name="Supprimer le commentaire").click()
        await box.get_by_role("button", name="Enregistrer").click()
        await expect(box).to_have_count(0)
    assert "notes" not in cellar.data["wines"][key]
    assert cellar.data["wines"][key]["rating"] == WINE["rating"]
    await panel.locator(".face").click()
    previous = panel.locator(".wine-review").filter(has_text="Note antérieure")
    await previous.get_by_role("button", name="Modifier").click()
    await expect(box.get_by_role("group", name="Note 4,5 sur 5")).to_be_visible()
    await box.get_by_role("button", name="Supprimer la note").click()
    await box.get_by_role("button", name="Enregistrer").click()
    await expect(box).to_have_count(0)
    await panel.locator(".face").click()
    await expect(previous).to_have_count(0)
    await expect(panel.locator(".drawer .rating")).to_have_text("3,0")
    assert "rating" not in cellar.data["wines"][key]
    assert cellar.snapshot()["wines"][key]["rating"] == 3
    assert cellar.data["wines"][key]["stock"] == {rack: 1}
    assert cellar.data["history"] == before["history"]
    assert before["wines"][key]["notes"] == WINE["notes"]


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(360, "dark"), (1280, "light")], indirect=True)
async def test_edit_long_domain(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    name = "Château des Hautes Terrasses de la Vallée des Mûriers"
    producer = name + " No. 3 d’Angélus"
    wine = dict(
        WINE,
        producer=producer,
        wine="N°3 d’Angélus",
        country="FR",
        purchase_date="2024-02-29",
    )
    await change(cellar, "create", wine=wine, quantity=1)
    panel = await open_panel(page, hass, url)
    await panel.locator(".face").click()
    if page.viewport_size["width"] >= 600:
        await expect(panel.locator(".drawer-frame")).to_be_focused()
        await page.keyboard.press("Tab")
        await expect(
            panel.get_by_role("separator", name="Largeur de la fiche")
        ).to_be_focused()
    await expect(panel.locator(".drawer header")).to_be_in_viewport(ratio=1)
    await panel.get_by_role("button", name="Modifier le vin").click()
    dialog = panel.locator(".wine-editor")
    domain = dialog.get_by_role("textbox", name="Domaine")
    await expect(domain).to_have_value(producer)
    await expect(dialog.locator(".duplicate")).to_contain_text("cuvée")
    assert await domain.evaluate("t => t.scrollHeight <= t.clientHeight + 1")
    for title in ("Service et carafage", "Accords par plat"):
        await expect(dialog.get_by_role("button", name=title)).to_have_attribute(
            "aria-expanded", "false"
        )
    await expect(dialog.locator(".taste")).to_have_count(0)
    await expect(dialog.get_by_text("Date d’achat")).to_have_count(0)
    await check_width(panel)
    await dialog.get_by_role("button", name="Corriger").press("Enter")
    await expect(domain).to_have_value(name)
    await expect(dialog.get_by_role("textbox", name="Cuvée")).to_have_value(
        wine["wine"]
    )
    await expect(dialog.locator(".duplicate")).to_be_hidden()
    await dialog.get_by_role("button", name="Choisir · Domaine").click()
    await page.get_by_role("menuitem", name=producer).click()
    await expect(domain).to_have_value(producer)
    await dialog.get_by_role("button", name="Corriger").click()
    await dialog.get_by_role("button", name="Service et carafage").click()
    await expect(dialog.get_by_role("textbox", name="Carafage")).to_have_value("30 min")
    await expect(dialog.locator(".editor-ai")).to_be_in_viewport()
    await dialog.get_by_role("button", name="Enregistrer").click()
    await expect(dialog).to_have_count(0)
    saved = next(iter(cellar.data["wines"].values()))
    assert saved["producer"] == name
    for field in wine.keys() - {"producer"}:
        assert saved[field] == wine[field]


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(1440, "dark")], indirect=True)
async def test_list_column_order(wine_server, page):
    """Sort by the displayed values, keeping missing years and scores last."""
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    for name in ("Est", "Ouest", "Nord"):
        await change(cellar, "rack", name=name)
    racks = list(cellar.data["racks"])
    for name, rack, count, fields in [
        ("Clos", 1, 3, {"vintage": 2020, "rating": 4.5, "start": 2030}),
        ("Domaine", 0, 1, {"vintage": 2018, "rating": 3, "end": 2026}),
        ("Maison", 2, 2, {"start": 2025}),
    ]:
        wine = {"producer": name, "color": "Rouge", "format": 75, **fields}
        await change(cellar, "create", wine=wine, rack=racks[rack], quantity=count)
    now = datetime(2026, 12, 26, tzinfo=UTC)
    entry.runtime_data.publish(now)
    await page.clock.set_fixed_time(now)
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("radio", name="Liste", exact=True).click()
    names = panel.locator(".list .summary strong")
    await expect(panel.locator(".list .unrated")).to_have_text("—")
    for column, expected in [
        ("Millésime", ["Domaine", "Clos", "Maison"]),
        ("Millésime", ["Clos", "Domaine", "Maison"]),
        ("Maturité", ["Domaine", "Maison", "Clos"]),
        ("Clayette", ["Domaine", "Clos", "Maison"]),
        ("Note", ["Clos", "Domaine", "Maison"]),
        ("Note", ["Domaine", "Clos", "Maison"]),
        ("Quantité", ["Clos", "Maison", "Domaine"]),
        ("Nom", ["Clos", "Domaine", "Maison"]),
    ]:
        heading = panel.locator(f'.legend [data-sort="{column}"]')
        await heading.press("Enter")
        await expect(heading).to_be_focused()
        await expect(heading).to_have_attribute("aria-pressed", "true")
        await expect(names).to_have_text(expected)


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(320, "dark"), (1440, "light")], indirect=True)
async def test_page_size_by_view(wine_server, page):
    """Grid and list keep independent page sizes even in read-only mode."""
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=3)
    (rack,) = cellar.data["racks"]
    for year in range(2000, 2012):
        await change(
            cellar, "create", wine=dict(WINE, vintage=year), rack=rack, quantity=1
        )
    before = cellar.data
    panel = await open_panel(page, hass, url, group="system-users")
    listing = panel.get_by_role("radio", name="Liste", exact=True)
    control = panel.locator(".list-options").get_by_role("button")
    rows = panel.locator(".list .wine")
    auto = 5 if page.viewport_size["width"] < 650 else 10

    async def choose(label):
        await control.click()
        await page.get_by_role("menuitem", name=label, exact=True).click()

    grid_auto = 4 if auto == 5 else 8
    cards = panel.locator(".grid .wine")
    await expect(control).to_have_accessible_name(f"Par page : Auto ({grid_auto})")
    await expect(cards).to_have_count(grid_auto)
    await choose("12 par page")
    await expect(cards).to_have_count(12)
    await check_width(panel)
    await listing.click()
    await expect(rows).to_have_count(auto)
    await expect(
        panel.locator(".toolbar > ha-icon-button + .list-options + .views")
    ).to_be_visible()
    await expect(control).to_have_accessible_name(f"Par page : Auto ({auto})")
    header = panel.locator(".legend")
    await expect(header.locator("button:visible")).to_have_count(2 if auto == 5 else 6)
    await expect(rows.first.locator(".vintage")).to_be_visible(visible=auto == 10)
    await expect(rows.first.locator(".summary .line small")).to_be_visible(
        visible=auto == 5
    )
    first_label = await rows.first.locator(".paper").element_handle()
    await check_width(panel)
    await control.press("Enter")
    await expect(
        page.get_by_role("menuitem", name=f"Auto · {auto} par page")
    ).to_be_focused()
    await page.keyboard.press("ArrowDown")
    await expect(
        page.get_by_role("menuitem", name="5 par page", exact=True)
    ).to_be_focused()
    await page.keyboard.press("Enter")
    await expect(control).to_have_accessible_name("Par page : 5")
    await expect(rows).to_have_count(5)
    assert await first_label.evaluate("el => el.isConnected")
    await expect(control).to_be_focused()
    next_page = panel.get_by_role("button", name="Page suivante")
    await next_page.click()
    await next_page.click()
    await panel.get_by_role("radio", name="Clayettes", exact=True).click()
    await listing.click()
    await expect(panel.locator(".pagination")).to_contain_text("3 / 3")
    await expect(rows).to_have_count(3)
    await expect(header.locator('[data-sort="Nom"]')).to_have_text("13 vins")
    await expect(header.locator('[data-sort="Quantité"]')).to_have_text("15 bouteilles")
    await choose("10 par page")
    await expect(panel.locator(".pagination")).to_contain_text("2 / 2")
    await expect(rows.first).to_contain_text("2009")
    await choose("Tous les vins")
    await expect(rows).to_have_count(13)
    await expect(control).to_have_accessible_name("Par page : Tous")
    await expect(next_page).to_have_count(0)
    await check_width(panel)
    await rows.last.evaluate(
        "el => el.scrollIntoView({block:'end', behavior:'instant'})"
    )
    await expect(header).to_be_in_viewport(ratio=0.99)
    await header.locator('[data-sort="Quantité"]').click()
    await expect(rows.first).to_be_in_viewport()
    search = panel.get_by_role("searchbox", name="Rechercher un vin")
    await search.fill("200")
    await expect(rows).to_have_count(10)
    await expect(header.locator('[data-sort="Nom"]')).to_have_text("10 vins")
    await expect(header.locator('[data-sort="Quantité"]')).to_have_text("10 bouteilles")
    await choose("5 par page")
    await expect(rows).to_have_count(5)
    await expect(search).to_have_value("200")
    await expect(panel.locator(".pagination")).to_contain_text("1 / 2")
    await expect(panel.locator(".totals strong").first).to_have_text("10")
    await next_page.click()
    await expect(panel.locator(".totals strong").first).to_have_text("10")
    await panel.get_by_role("radio", name="Grille", exact=True).click()
    await expect(panel.locator(".totals strong").first).to_have_text("10")
    await expect(control).to_have_accessible_name("Par page : 12")
    await expect(cards).to_have_count(10)
    await page.reload(wait_until="domcontentloaded")
    await expect(cards).to_have_count(12)
    await choose("Tous les vins")
    await expect(cards).to_have_count(13)
    await choose(f"Auto · {grid_auto} par page")
    await expect(cards).to_have_count(grid_auto)
    await listing.click()
    await expect(control).to_have_accessible_name("Par page : 5")
    await expect(rows).to_have_count(5)
    await page.set_viewport_size({"width": 1280 if auto == 5 else 390, "height": 850})
    await expect(rows).to_have_count(5)
    new_auto = 10 if auto == 5 else 5
    await choose(f"Auto · {new_auto} par page")
    await expect(rows).to_have_count(new_auto)
    await page.set_viewport_size({"width": 320 if auto == 5 else 1440, "height": 850})
    await expect(rows).to_have_count(auto)
    await expect(control).to_have_accessible_name(f"Par page : Auto ({auto})")
    await check_width(panel)
    assert cellar.data is before


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(320, "dark"), (1440, "light")], indirect=True)
async def test_service_free_text_and_fold(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=1)
    panel = await open_panel(page, hass, url)
    await panel.locator(".face").click()
    await panel.get_by_role("button", name="Modifier le vin").click()
    dialog = panel.locator(".wine-editor")
    toggle = dialog.get_by_role("button", name="Service et carafage")
    fields = dialog.locator(".service-fields")
    temp = fields.get_by_role("textbox", name="Température de service")
    decant = fields.get_by_role("textbox", name="Carafage")
    await toggle.click()
    await expect(temp).to_have_value(WINE["service"])
    await expect(decant).to_have_value(WINE["decant"])
    await expect(fields.locator("ha-selector-select")).to_have_count(0)
    await expect(fields.locator("ha-selector-text")).to_have_count(2)
    assert await fields.locator("ha-form").evaluate_all("""forms => forms.every(
        f => f.schema[0].selector.text.autocomplete === 'off')""")
    text = "Jeune, carafer 30 à 60 minutes si le vin paraît fermé. À maturité, goûter avant toute aération."
    await temp.fill("Servir à 17–18 °C")
    await page.keyboard.press("Tab")
    await expect(decant).to_be_focused()
    await decant.fill(text)
    # Read both rectangles in the same frame while the dialog scrolls to the field.
    assert await fields.locator("ha-form").evaluate_all("""rows => {
        const [a,b] = rows.map(row => row.getBoundingClientRect());
        return Math.abs(a.x - b.x) < 2 && Math.abs(a.width - b.width) < 4 &&
            b.top - a.bottom >= 9;
    }""")
    await check_width(panel)
    await fold_and_reopen(toggle)
    await expect(dialog.locator("[slot=secondary]")).to_have_count(1)
    await expect(decant).to_have_value(text)
    await temp.fill("")
    await toggle.click()
    await expect(dialog.locator("[slot=secondary]")).to_have_text(text)
    scores = dialog.get_by_role("button", name="Accords par plat")
    await scores.click()
    await fold_and_reopen(scores)
    await dialog.get_by_role("button", name="Enregistrer").click()
    await expect(dialog).to_have_count(0)
    (saved,) = cellar.data["wines"].values()
    assert "service" not in saved and saved["decant"] == text


@pytest.mark.asyncio
@pytest.mark.parametrize("mobile_page", ["chromium", "webkit"], indirect=True)
async def test_double_tap_covered_corks(wine_server, mobile_page):
    """The sticky summary can put Move or Open exactly under the finger."""
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    _, racks = await example(cellar)
    key = next(k for k, w in cellar.data["wines"].items() if w["wine"] == "Bellevue")
    await change(cellar, "add", id=key, rack=racks[-1], quantity=1)
    before = await cellar.store.async_load()
    page = mobile_page
    await page.set_viewport_size({"width": 320, "height": 844})
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("radio", name="Clayettes", exact=True).tap()
    corks = panel.locator(".shelf").last.locator(".cork[data-wine]")

    # Align the sticky action with the cork even when the toolbar wraps.
    # Measure after the fonts load, before sending any touch events to the cork.
    await page.evaluate("document.fonts.ready")
    target = corks.nth(3)
    await target.click()
    action = panel.get_by_role("button", name="Ouvrir ici", exact=True)
    await expect(action).to_be_visible()
    button_box = await action.bounding_box()
    close = panel.get_by_role("button", name="Fermer le résumé")
    await close.click()
    await expect(action).to_have_count(0)
    cork_box = await target.bounding_box()
    delta = (cork_box["y"] + cork_box["height"] / 2) - (
        button_box["y"] + button_box["height"] / 2
    )
    await page.set_viewport_size({"width": 320, "height": round(844 + delta)})

    async def double_tap(cork, covered_by=None):
        bounds = await cork.bounding_box()
        x, y = bounds["x"] + bounds["width"] / 2, bounds["y"] + bounds["height"] / 2
        await page.touchscreen.tap(x, y)
        await page.wait_for_timeout(90)
        await page.touchscreen.tap(x, y)
        # Keep accessibility and layout queries outside the interval between taps.
        action = (
            panel.get_by_role("button", name=covered_by, exact=True)
            if covered_by
            else cork
        )
        box = await action.bounding_box()
        assert box["x"] <= x <= box["x"] + box["width"]
        assert box["y"] <= y <= box["y"] + box["height"]
        await panel.evaluate("p => p._hass.callWS({type:'get_config'})")
        await hass.async_block_till_done()
        assert cellar.data == before == await cellar.store.async_load()
        await expect(panel.locator(".wine-dialog")).to_have_count(0)
        await expect(panel.locator(".occupation strong")).to_have_text("33 bouteilles")

    await double_tap(corks.nth(3), "Ouvrir ici")
    await expect(panel.locator(".where .details small").first).to_contain_text("75 cl")
    assert await panel.locator(".where .details small").first.evaluate(
        "el => el.scrollWidth <= el.clientWidth && el.scrollHeight <= el.clientHeight"
    )
    await close.tap()
    await double_tap(corks.nth(2), "Déplacer")
    move = panel.get_by_role("button", name="Déplacer", exact=True)
    # Even a delayed click belongs to the second nearby touch. Use real event
    # timestamps and a small offset. WebKit synthesizes a mouse click here.
    assert await move.evaluate("""async button => {
        const panel = button.getRootNode().host;
        const cork = panel.getRootNode().querySelector(".shelf:last-child .cork.current");
        const bounds = button.getBoundingClientRect();
        const point = { pointerType: "touch", pointerId: 7, bubbles: true, composed: true,
            cancelable: true, clientX: bounds.x + bounds.width/2, clientY: bounds.y + bounds.height/2 };
        cork.dispatchEvent(new PointerEvent("pointerup", point));
        const nearby = {...point, pointerId: 8, clientX: point.clientX + 8};
        button.dispatchEvent(new PointerEvent("pointerdown", nearby));
        button.dispatchEvent(new PointerEvent("pointerup", nearby));
        await new Promise(resolve => setTimeout(resolve, 400));
        return !button.dispatchEvent(new PointerEvent("click", {...nearby, pointerType: "mouse", detail: 1}));
    }""")
    assert cellar.data == before == await cellar.store.async_load()
    await expect(panel.locator(".wine-dialog")).to_have_count(0)
    await move.press("Enter")
    dialog = panel.locator(".wine-dialog")
    await expect(dialog.get_by_role("button", name="Départ")).to_contain_text(
        "Clayette 6"
    )
    await dialog.get_by_role("button", name="Annuler").click()
    await expect(dialog).to_have_count(0)
    await close.tap()
    await double_tap(panel.locator(".cork[data-wine]").first)
    await expect(panel.locator(".rack-name")).to_contain_text("Clayette 1")
    await panel.get_by_role("button", name="Ouvrir ici").tap()
    await expect(panel.locator(".occupation strong")).to_have_text("32 bouteilles")
    save = panel.get_by_role("button", name="Enregistrer la note", exact=True)
    await expect(save).to_be_in_viewport(ratio=1)
    assert await save.evaluate("el => el.scrollWidth <= el.clientWidth")
    await panel.get_by_role("button", name="Annuler la sortie").tap()
    await expect(panel.locator(".occupation strong")).to_have_text("33 bouteilles")
    assert cellar.data["wines"] == before["wines"]
    assert cellar.data["history"][-1]["cancelled_at"]


@pytest.mark.asyncio
async def test_paris_new_year_in_utc_browser(wine_server, page):
    from zoneinfo import ZoneInfo

    from test_sensor import counts

    hass, entry, url = wine_server
    cellar = entry.runtime_data
    wine = dict(WINE, start=2027, end=2030)
    await change(cellar, "create", wine=wine, quantity=2)
    before = await cellar.store.async_load()
    paris = ZoneInfo("Europe/Paris")
    cellar.publish(datetime(2026, 12, 31, 23, 59, tzinfo=paris))
    tab = await page.context.browser.new_page(timezone_id="UTC")
    await tab.clock.set_fixed_time(datetime(2026, 12, 31, 23, tzinfo=UTC))
    panel = await open_panel(tab, hass, url)
    await expect(panel.locator(".totals strong")).to_have_text(["2", "0", "0", "2"])
    await panel.locator(".face").click()
    marker = panel.locator(".drawer .scale i")
    await expect(marker).to_have_attribute("data-year", "2026")
    cellar.publish(datetime(2027, 1, 1, tzinfo=paris))
    assert counts(hass) == (2, 0, 2, 0)
    await expect(marker).to_have_attribute("data-year", "2027")
    await expect(panel.locator(".drawer .badge")).to_have_text("À déguster")
    await tab.keyboard.press("Escape")
    await expect(panel.locator(".totals strong")).to_have_text(["2", "0", "2", "0"])
    await panel.locator(".totals button").nth(2).click()
    await expect(panel.locator(".wine .badge")).to_have_text("À déguster")
    await panel.get_by_role("link", name="Statistiques").click()
    await expect(panel.locator(".maturity strong")).to_have_text(["0", "2", "0"])
    await panel.get_by_role("link", name="Sommelier").click()
    await expect(panel.locator(".pairing h3")).to_contain_text("Les Terrasses")
    assert cellar.data == before == await cellar.store.async_load()
    await tab.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(390, "light"), (1440, "dark")], indirect=True)
async def test_end_year_wave(wine_server, page, monkeypatch):
    """Filter the whole stock before paging, including a split reference."""
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    key, racks = await example(cellar)
    now = datetime(2026, 12, 30, tzinfo=UTC)
    monkeypatch.setattr(cellar, "publish", partial(cellar.publish, now))
    cellar.publish()
    panel = await open_panel(page, hass, url)
    years = panel.locator(".years button")
    peak = panel.locator(".peak")
    await expect(years).to_have_text(
        ["2026", "2027", "2028", "2029", "2030", "2031", "2032+"]
    )
    await expect(peak).to_have_text("11 bouteilles · 2032+")
    await expect(panel.locator(".grid .wave")).to_have_count(0)
    if page.viewport_size["width"] < 600:
        await years.nth(5).tap()
    else:
        await years.nth(5).press("Enter")
        await expect(years.nth(5)).to_be_focused()
    await expect(years.nth(5)).to_have_attribute("aria-pressed", "true")
    await expect(panel.locator(".wine")).to_have_count(2)
    await expect(panel.locator(".pagination")).to_contain_text(
        "9 bouteilles · 2 références"
    )
    await expect(panel.locator(".totals strong")).to_have_text(["32", "4", "20", "8"])
    await panel.locator(".face").first.click()
    scale = panel.locator(".aging .scale")
    await expect(scale.locator(".wave")).to_be_visible()
    await expect(scale.locator("time")).to_have_text(["2025", "2031"])
    await expect(scale.locator("i")).to_have_attribute("data-year", "2026")
    assert await scale.locator("i").evaluate(
        "el => getComputedStyle(el, '::before').whiteSpace === 'nowrap'"
    )
    await page.keyboard.press("Escape")
    await expect(panel.locator(".drawer")).to_have_count(0)
    await change(cellar, "drink", id=key, rack=racks[1], quantity=1)
    await expect(peak).to_have_text("8 bouteilles en 2031")
    await panel.get_by_role("radio", name="Liste").click()
    await expect(panel.locator(".legend")).to_contain_text("8 bouteilles")
    await peak.click()
    await expect(panel.locator(".legend")).to_contain_text("31 bouteilles")
    await peak.click()
    await expect(panel.locator(".legend")).to_contain_text("11 bouteilles")
    await expect(panel.locator(".wine")).to_have_count(3)
    await panel.locator(".totals button").nth(1).click()
    await expect(peak).to_have_text("4 bouteilles en 2026")
    await peak.click()
    await panel.locator("main > ha-button").filter(has_text="Priorité").click()
    await expect(peak).to_have_text("11 bouteilles · 2032+")
    await check_width(panel)


@pytest.mark.asyncio
async def test_partial_drinking_windows(wine_server, page):
    """Include older deadlines and leave undated stock out of the wave."""
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=dict(WINE, start=2025, end=2025), quantity=2)
    undated = dict(WINE, wine="Sans échéance")
    del undated["end"]
    (rack,) = cellar.data["racks"]
    await change(cellar, "create", wine=undated, rack=rack, quantity=1)
    cellar.publish(datetime(2026, 12, 30, tzinfo=UTC))
    panel = await open_panel(page, hass, url)
    await expect(panel.locator(".totals strong").first).to_have_text("3")
    await expect(panel.locator(".peak")).to_have_text("2 bouteilles · ≤ 2026")
    await panel.locator(".end-years .line button").first.click()
    dialog = panel.locator(".wine-dialog")
    await expect(dialog).to_contain_text("Sans date de fin de garde · 1 bouteille")
    await dialog.locator(".year-details ha-list-item-button").first.click()
    await expect(panel.locator(".wine")).to_have_count(1)
    await panel.locator(".face").click()
    await expect(panel.locator(".aging .dates")).to_have_text("2025")
    await expect(panel.locator(".aging .wave")).to_be_visible()
    await page.keyboard.press("Escape")
    await panel.locator(".years button").first.tap()
    await expect(panel.locator(".wine")).to_have_count(2)
    await panel.get_by_role("searchbox", name="Rechercher un vin").fill("sans echeance")
    await expect(panel.locator(".end-years")).to_be_hidden()
    await panel.locator(".face").click()
    await expect(panel.locator(".aging .dates")).to_have_text("À partir de 2025")
    await expect(panel.locator(".aging .wave")).to_have_count(0)
