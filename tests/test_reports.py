"""J4 history, monthly balances and navigation in Home Assistant."""

import os
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from homeassistant.util import dt as dt_util
from playwright.async_api import async_playwright, expect
from test_cellar import WINE, change, example
from test_panel import check_width, open_panel


async def sample(cellar):
    """Nine bottles carried over, 40 added and 17 removed in the last year."""
    key, racks = await example(cellar)
    for (wid, wine), price, region in zip(
        list(cellar.data["wines"].items()),
        [18, 22, 12, 37, 14, 32, 25, 25],
        [
            "Rhône",
            "Loire",
            "Provence",
            " RHONE ",
            "Beaujolais",
            "Champagne",
            "Bourgogne",
            "Bordeaux",
        ],
        strict=True,
    ):
        edited = dict(wine, price=price, region=region)
        del edited["stock"]
        await change(cellar, "edit", id=wid, wine=edited)
    for n in [3, 2, 2, 2, 2, 2, 2]:
        await change(cellar, "add", id=key, rack=racks[5], quantity=n)
        await change(cellar, "drink", id=key, rack=racks[5], quantity=n)
    await change(cellar, "add", id=key, rack=racks[5], quantity=2, price=19)
    await change(cellar, "drink", id=key, rack=racks[5], quantity=1)
    await change(cellar, "drink", id=key, rack=racks[5], quantity=1)
    cellar.data["history"][-1]["action"] = "out"  # A withdrawal without a tasting.
    months = [dt_util.now().date().replace(day=1)]
    for _ in range(12):
        months.insert(0, (months[0] - timedelta(days=1)).replace(day=1))
    for i, move in enumerate(cellar.data["history"]):
        month = months[0 if i < 3 else 1 + (i - 3) * 12 // 23]
        move["date"] = month.isoformat() + "T11:00:00+00:00"


@pytest.mark.asyncio
async def test_history_pages_after_undo(wine_server):
    from custom_components.wine_manager.reports import report

    _, entry, _ = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=1)
    key = next(iter(cellar.data["wines"]))
    rack = next(iter(cellar.data["racks"]))
    for n in range(2, 14):
        await change(cellar, "add", id=key, rack=rack, quantity=n)

    def history(page):
        return report(cellar.data, dt_util.now(), "all", page=page, size=6)

    assert [m["delta"] for m in history(0)["items"]] == list(range(13, 7, -1))
    assert [m["delta"] for m in history(1)["items"]] == list(range(7, 1, -1))
    assert [m["delta"] for m in history(2)["items"]] == [1]
    await change(cellar, "undo")
    last = history(2)
    assert last["page"] == 1 and last["total"] == 12
    assert [m["delta"] for m in last["items"]] == list(range(6, 0, -1))


@pytest.mark.asyncio
async def test_local_month_and_undo(wine_server):
    from custom_components.wine_manager.reports import report

    _, entry, _ = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=3)
    key = next(iter(cellar.data["wines"]))
    rack = next(iter(cellar.data["racks"]))
    await change(cellar, "drink", id=key, rack=rack, quantity=1)
    await change(cellar, "add", id=key, rack=rack, quantity=2, price=14)
    await change(cellar, "undo")
    for move, hour in zip(cellar.data["history"], [21, 22, 23], strict=True):
        move["date"] = f"2026-03-31T{hour}:30:00+00:00"
    now = datetime(2026, 4, 2, tzinfo=ZoneInfo("Europe/Paris"))
    summary = report(cellar.data, now)
    assert len(summary["months"]) == 12
    assert summary["months"][0]["stock"] == 0
    assert summary["months"][-2:] == [
        {"month": "2026-03", "stock": 3, "in": 3, "out": 0},
        {"month": "2026-04", "stock": 2, "in": 0, "out": 1},
    ]
    page = report(cellar.data, now, "2026-04", page=7)
    assert page["page"] == 0 and page["total"] == 1
    assert page["flow"] == {
        "2026-03": {"in": 3, "out": 0},
        "2026-04": {"in": 0, "out": 1},
    }
    assert report(cellar.data, now, "current", "in")["flow"] == page["flow"]
    assert report(cellar.data, now, "all")["flow"] == {"2026": {"in": 3, "out": 1}}
    assert page["items"] == [
        {
            "date": "2026-04-01",
            "wine": key,
            "rack": rack,
            "action": "drink",
            "movement": 1,
            "delta": -1,
        }
    ]
    assert report(cellar.data, now, "current", "in")["total"] == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(390, "light"), (1440, "dark")], indirect=True)
async def test_reports(wine_server, page):
    hass, entry, url = wine_server
    await sample(entry.runtime_data)
    now = datetime(2026, 12, 26, tzinfo=UTC)
    entry.runtime_data.publish(now)
    await page.clock.set_fixed_time(now)
    panel = await open_panel(page, hass, url, group="system-users")
    stats = panel.get_by_role("link", name="Statistiques")
    await stats.click()
    await expect(panel.locator(".overview strong")).to_have_text(
        ["32", "687 €", "80 %"]
    )
    await expect(panel.locator(".overview")).to_contain_text("8 références")
    await expect(panel.locator(".overview")).to_contain_text("21,47 € / btl")
    await expect(panel.locator(".maturity strong")).to_have_text(["4", "20", "8"])
    await expect(panel.locator(".balance span")).to_have_text(
        ["9 → 32 bouteilles", "40 entrées", "17 sorties"]
    )
    await check_width(panel)
    await panel.get_by_role("radio", name="6 mois").click()
    await expect(panel.locator(".balance span")).to_have_text(
        ["32 → 32 bouteilles", "10 entrées", "10 sorties"]
    )
    await panel.get_by_role("radio", name="1 an").click()

    await expect(panel.locator(".breakdown strong")).to_have_text(["16", "9", "4", "3"])
    ring = panel.locator(".donut svg")
    tooltip = panel.locator(".donut ha-tooltip[open]")

    async def point(x, y, expected):
        bounds = await ring.bounding_box()
        position = {"x": bounds["width"] * x, "y": bounds["height"] * y}
        if page.viewport_size["width"] < 600:
            await ring.tap(position=position)
            drawer = panel.locator(".report-details")
            name, count, _ = expected.split(" · ")
            await expect(drawer.locator("h2")).to_have_text(name)
            await expect(drawer).to_contain_text(count)
            await drawer.get_by_role("button", name="Fermer").click()
            await expect(drawer).to_have_count(0)
        else:
            await ring.hover(position=position)
            await expect(tooltip).to_have_text(expected)
            await expect(tooltip.locator('[part="body"]')).to_be_visible()

    await point(0.79, 0.21, "Rouge · 16 bouteilles · 50 %")
    for name, category in [("Par région", "Rhône"), ("Par millésime", "Non millésimé")]:
        await panel.locator(".groups ha-dropdown").get_by_role("button").click()
        await page.get_by_role("menuitem", name=name).click()
        await expect(panel.locator(".breakdown")).to_contain_text(category)
        if name == "Par région":
            await expect(panel.locator(".breakdown strong")).to_have_text(
                ["8", "6", "5", "4", "3", "3", "3"]
            )
            await point(0.79, 0.21, "Rhône · 8 bouteilles · 25 %")
    await point(0.79, 0.21, "2023 · 8 bouteilles · 25 %")
    await point(0.85, 0.74, "2022 · 6 bouteilles · 19 %")
    await ring.click()
    await expect(tooltip).to_have_count(0)
    await ring.locator("circle").first.focus()
    await expect(tooltip).to_have_text("2023 · 8 bouteilles · 25 %")
    await page.keyboard.press("Escape")
    await expect(tooltip).to_have_count(0)

    await panel.locator(".trend-footer").get_by_role("button").click()
    await page.get_by_role("menuitem").last.click()
    await expect(panel.locator(".balance")).to_contain_text("33 → 32 bouteilles")
    await panel.get_by_role("button", name="Voir l’historique").click()
    await expect(panel.locator(".movement")).to_have_count(1)
    await expect(panel.locator(".movement")).to_contain_text("Cadeau")
    await panel.locator(".movement").get_by_role("button").press("Enter")
    await expect(panel.locator("ha-card.drawer")).to_contain_text("Les Terrasses")
    await expect(panel.locator("ha-card.drawer")).not_to_contain_text(
        "Ouvrir une bouteille"
    )
    await page.keyboard.press("Escape")
    await panel.locator(".journal ha-dropdown").get_by_role("button").click()
    await page.get_by_role("menuitem", name="Toutes les dates").click()
    await expect(panel.locator(".report-filter")).to_contain_text("26 mouvements")
    totals = panel.locator(".flow-numbers strong")
    await expect(totals).to_have_text(["49", "17", "+32"])
    await panel.get_by_role("button", name="Page suivante").click()
    await expect(panel.locator(".report-pages")).to_contain_text("2 /")
    await panel.get_by_role("radio", name="Sorties").click()
    await expect(panel.locator(".report-filter")).to_contain_text("9 mouvements")
    await expect(panel.locator(".movement .gain")).to_have_count(0)
    await expect(totals).to_have_text(["49", "17", "+32"])
    await panel.get_by_role("radio", name="Sorties").press("ArrowLeft")
    await page.keyboard.press("Enter")
    await expect(panel.locator(".report-filter")).to_contain_text("17 mouvements")
    await expect(panel.get_by_role("radio", name="Entrées")).to_be_focused()
    await expect(panel.locator(".movement .loss")).to_have_count(0)
    await expect(panel.locator(".movement").first).to_contain_text("19 € l’unité")
    await check_width(panel)

    await stats.click()
    await panel.get_by_role("button", name="À ouvrir en priorité").click()
    await expect(panel.locator(".report-details")).to_contain_text("Estivale")
    await panel.get_by_role("button", name="Voir dans Ma cave").click()
    await expect(panel.locator(".face")).to_have_count(1)
    await expect(panel.locator(".face")).to_contain_text("Estivale")
    await expect(panel.locator(".totals .selected")).to_contain_text("Priorité")
    await expect(panel.locator(".totals strong")).to_have_text(["32", "4", "20", "8"])
    await expect(panel.locator(".pagination")).to_contain_text(
        "4 bouteilles · 1 référence"
    )
    await page.go_back()
    await panel.locator(".deadlines button").first.click()
    await panel.get_by_role("button", name="Toutes les fins de garde").click()
    await panel.get_by_role("button", name="Tout voir dans Ma cave").click()
    await expect(panel.locator(".face").first).to_contain_text("Estivale")


@pytest.mark.asyncio
async def test_long_region_in_single_segment(wine_server, page):
    hass, entry, url = wine_server
    region = "Saint-" + "R" * 490
    await change(
        entry.runtime_data, "create", wine=dict(WINE, region=region), quantity=1
    )
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("link", name="Statistiques").click()
    await panel.locator(".groups ha-dropdown").get_by_role("button").click()
    await page.get_by_role("menuitem", name="Par région").click()
    await expect(panel.locator(".breakdown")).to_contain_text(region)
    arc = panel.locator(".donut circle")
    await expect(arc).to_have_attribute("aria-label", region + " · 1 bouteille · 100 %")
    await arc.focus()
    tooltip = panel.locator(".donut ha-tooltip[open]")
    await expect(tooltip).to_contain_text("… · 1 bouteille · 100 %")
    await check_width(panel)


@pytest.mark.asyncio
async def test_missing_data_and_empty_wine(wine_server, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=2)
    rack = next(iter(cellar.data["racks"]))
    key = next(iter(cellar.data["wines"]))
    unknown = {"producer": "Sans prix", "format": 75, "color": "Blanc"}
    await change(cellar, "create", rack=rack, wine=unknown, quantity=3)
    await change(
        cellar,
        "create",
        rack=rack,
        wine=dict(unknown, wine="Offert", price=0, color="Rosé"),
        quantity=1,
    )
    panel = await open_panel(page, hass, url)
    badges = panel.locator(".grid .meta .badge")
    await expect(badges).to_have_count(3)
    # A theme with a taller line height exposes the missing date's empty line.
    await panel.locator(".grid").evaluate("el => el.style.lineHeight = '20px'")
    assert await badges.evaluate_all("""([dated, unknown]) => {
        const center = el => {
            const rect = el.getBoundingClientRect();
            return rect.top + rect.height / 2;
        };
        return Math.abs(center(dated) - center(unknown)) < 1;
    }""")
    await page.set_viewport_size({"width": 320, "height": 850})
    await panel.get_by_role("link", name="Statistiques").click()
    await expect(panel.locator(".overview strong")).to_have_text(["6", "36 €", "—"])
    assert await panel.locator(".metric strong").evaluate_all("""values => {
        const tops = values.map(el => el.getBoundingClientRect().top);
        return Math.max(...tops) - Math.min(...tops) < 1;
    }""")
    await expect(panel.locator(".overview")).to_contain_text("12 € / btl")
    await expect(panel.locator(".overview")).to_contain_text("Prix connus · 3 / 6")
    await expect(panel.locator(".maturity.stage4")).to_contain_text("Non renseignée")
    await panel.get_by_role("radio", name="Valeur", exact=True).click()
    await expect(panel.locator(".breakdown strong")).to_have_text(["36 €", "—", "0 €"])
    await expect(panel.locator(".breakdown small")).to_have_text(["100 %", "—", "0 %"])
    await expect(panel.locator(".donut circle")).to_have_count(1)
    await change(cellar, "drink", id=key, rack=rack, quantity=2)
    await expect(panel.locator(".overview strong")).to_have_text(["4", "0 €", "—"])
    await expect(panel.locator(".groups .no-report")).to_contain_text("0 €")
    await expect(panel.locator(".donut")).to_have_count(0)
    await expect(panel.locator(".deadlines")).to_contain_text("À préciser")
    await panel.get_by_role("link", name="Historique").click()
    await change(cellar, "add", id=key, rack=rack, quantity=2)
    await change(cellar, "edit", id=key, wine=dict(WINE, format=150))
    await change(cellar, "drink", id=key, rack=rack, quantity=2)
    await change(
        cellar,
        "taste",
        id=key,
        movement=len(cellar.data["history"]) - 1,
        tasting={"rating": 4, "notes": "Fruits noirs"},
    )
    await expect(panel.locator(".review-note")).to_have_text("Fruits noirs")
    await expect(panel.get_by_role("button", name="Noter", exact=True)).to_have_count(1)
    for width in (320, 360, 390):
        await page.set_viewport_size({"width": width, "height": 844})
        titles = panel.locator('.movement [part="headline"]')
        await expect(titles.first).to_contain_text("Les Terrasses 2022 · 150 cl")
        assert await titles.evaluate_all("""titles => titles.every(title =>
            title.scrollHeight <= title.clientHeight + 1 && title.scrollWidth <= title.clientWidth + 1
        )""")
        await check_width(panel)
    await panel.locator(".movement").first.click()
    await expect(panel.locator("ha-card.drawer")).to_contain_text(
        "0 bouteilles en cave"
    )
    await expect(panel.locator("ha-card.drawer")).not_to_contain_text(
        "Ouvrir une bouteille"
    )
    await expect(
        panel.locator("ha-card.drawer").get_by_role("button", name="Ajouter")
    ).to_be_visible()


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(390, "light"), (1440, "dark")], indirect=True)
async def test_history_wave(wine_server, page):
    """Select a month without losing the yearly context or counting transfers."""
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=4)
    await change(cellar, "rack", name="Réserve", capacity=8)
    key = next(iter(cellar.data["wines"]))
    rack, reserve = cellar.data["racks"]
    await change(cellar, "add", id=key, rack=rack, quantity=8)
    await change(cellar, "drink", id=key, rack=rack, quantity=3)
    await change(cellar, "move", id=key, rack=rack, destination=reserve, quantity=2)
    await change(cellar, "add", id=key, rack=rack, quantity=6)
    year = dt_util.now().year
    for move, month in zip(cellar.data["history"], [0, 1, 4, 4, 9], strict=True):
        move["date"] = (
            f"{year if month else year - 1}-{month or 12:02d}-10T12:00:00+00:00"
        )
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("link", name="Historique").click()
    ticks = panel.locator(".flow-axis button")
    totals = panel.locator(".flow-numbers strong")
    await expect(ticks).to_have_count(12)
    await expect(totals).to_have_text(["14", "3", "+11"])
    april = ticks.nth(3)
    if page.viewport_size["width"] < 600:
        await april.tap()
    else:
        await ticks.nth(2).press("ArrowRight")
        await expect(april).to_be_focused()
        await expect(totals).to_have_text(["0", "3", "−3"])
        await expect(panel.locator(".movement")).to_have_count(4)
        await page.keyboard.press("Enter")
        await expect(april).to_be_focused()
    await expect(april).to_have_attribute("aria-pressed", "true")
    await expect(totals).to_have_text(["0", "3", "−3"])
    await expect(panel.locator(".movement")).to_have_count(2)
    await expect(panel.locator(".movement").first).to_contain_text("×2")
    await expect(ticks.first.locator(".flow-in").first).to_be_visible()
    await panel.get_by_role("radio", name="Entrées", exact=True).click()
    await expect(panel.locator(".no-report")).to_be_visible()
    await expect(totals).to_have_text(["0", "3", "−3"])
    await april.click()
    await expect(totals).to_have_text(["14", "3", "+11"])
    await expect(panel.locator(".movement")).to_have_count(2)
    await ticks.nth(8).click()
    await expect(totals).to_have_text(["6", "0", "+6"])
    await change(cellar, "undo")
    await expect(totals).to_have_text(["0", "0", "0"])
    await panel.get_by_role("button", name="Revenir à l’année entière").click()
    await expect(totals).to_have_text(["8", "3", "+5"])
    await panel.locator(".journal ha-dropdown").get_by_role("button").click()
    await page.get_by_role("menuitem", name="Toutes les dates").click()
    await expect(ticks).to_have_text([str(year - 1), str(year)])
    await expect(totals).to_have_text(["12", "3", "+9"])
    await ticks.first.click()
    await expect(ticks).to_have_count(12)
    await expect(totals).to_have_text(["4", "0", "+4"])
    await check_width(panel)


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(390, "light"), (1440, "dark")], indirect=True)
async def test_interactive_statistics(wine_server, page):
    """Project today's bottles without mixing cumulative and annual deadlines."""
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await sample(cellar)
    cellar.publish(datetime(2026, 12, 26, tzinfo=UTC))
    panel = await open_panel(page, hass, url, group="system-users")
    await panel.get_by_role("link", name="Statistiques").click()
    months = panel.locator(".stock-months button")
    await expect(months).to_have_count(12)
    await expect(panel.locator(".stock-marker text")).to_have_text("32")
    strokes = panel.locator(".stock-wave g")
    await expect(strokes).to_have_count(12)
    size = await strokes.last.get_attribute("data-amplitude")
    await panel.get_by_role("radio", name="6 mois").click()
    await expect(months).to_have_count(6)
    await expect(strokes.last).to_have_attribute("data-amplitude", size)
    if page.viewport_size["width"] < 600:
        await months.last.tap()
    else:
        await months.first.drag_to(months.nth(3))
        await expect(months.nth(3)).to_have_attribute("aria-pressed", "true")
        await months.nth(4).press("ArrowRight")
        await expect(months.last).to_be_focused()
        await expect(panel.locator(".balance")).to_contain_text("33 → 32 bouteilles")
        await page.keyboard.press("Enter")
    await expect(months.last).to_have_attribute("aria-pressed", "true")
    await expect(panel.locator(".balance span")).to_have_text(
        ["33 → 32 bouteilles", "0 entrées", "1 sortie"]
    )
    await months.last.press("Escape")
    await expect(panel.get_by_role("button", name="Voir l’historique")).to_have_count(0)
    await expect(panel.locator(".balance")).to_contain_text("32 → 32 bouteilles")

    drawer = panel.locator(".report-details")
    for title, detail in [
        ("En cave", "8 références"),
        ("Valeur", "687 €"),
        ("Remplissage", "8 places libres"),
    ]:
        await panel.locator(".overview").get_by_role("button", name=title).click()
        await expect(drawer).to_contain_text(detail)
        await check_width(panel)
        await drawer.get_by_role("button", name="Fermer").click()
        await expect(drawer).to_have_count(0)

    years = panel.locator(".projection button")
    await expect(years).to_have_count(7)
    await years.nth(2).press("ArrowRight")
    await expect(panel.locator(".maturity strong")).to_have_text(["12", "18", "2"])
    await page.keyboard.press("Enter")
    await expect(years.nth(3)).to_have_attribute("aria-pressed", "true")
    await panel.locator(".deadlines button").first.click()
    await expect(drawer).to_contain_text("Fin de garde en 2029")
    await expect(drawer).to_contain_text("8 bouteilles · 2 références")
    await expect(drawer.locator(".wine-row")).to_have_count(2)
    await page.keyboard.press("Escape")
    await panel.locator(".maturity.stage1").click()
    await expect(drawer).to_contain_text("12 bouteilles · 3 références")
    await expect(drawer.get_by_role("button", name="Voir dans Ma cave")).to_have_count(
        0
    )
    await drawer.locator(".wine-row").first.click()
    await expect(panel.locator("ha-card.wine-detail")).to_contain_text("Estivale")
    await page.keyboard.press("Escape")

    value = panel.get_by_role("radio", name="Valeur", exact=True)
    await value.evaluate("el => el.scrollIntoView({block:'center',behavior:'instant'})")
    top = (await value.bounding_box())["y"]
    await value.click()
    await expect(panel.locator(".breakdown strong")).to_have_text(
        ["327 €", "216 €", "96 €", "48 €"]
    )
    await page.evaluate("() => new Promise(requestAnimationFrame)")
    assert (await value.bounding_box())["y"] == pytest.approx(top, abs=2)
    await panel.locator(".breakdown button").first.click()
    await expect(drawer).to_contain_text("16 bouteilles · 4 références · 327 €")
    await expect(drawer.locator(".wine-row")).to_have_count(4)
    await change(
        cellar,
        "add",
        id=next(iter(cellar.data["wines"])),
        rack=list(cellar.data["racks"])[5],
        quantity=1,
    )
    await expect(drawer).to_have_count(0)
    await expect(panel.locator(".overview strong").first).to_have_text("33")
    await expect(panel.locator(".breakdown strong").first).to_have_text("345 €")
    await check_width(panel)


@pytest.mark.asyncio
async def test_webkit_mobile_scroll(wine_server):
    """WebKit used to clamp the page at the bottom of the unit selector."""
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await sample(cellar)
    async with async_playwright() as pw:
        browser = await pw.webkit.launch(executable_path=os.getenv("WEBKIT_PATH"))
        page = await browser.new_page(
            viewport={"width": 402, "height": 874},
            is_mobile=True,
            has_touch=True,
            device_scale_factor=3,
        )
        panel = await open_panel(page, hass, url)
        await panel.get_by_role("link", name="Statistiques").tap()
        await expect(panel.locator(".stock-months button")).to_have_count(12)
        main = panel.locator("main")
        mode = panel.locator(".groups ha-control-select")
        legend = panel.locator(".breakdown")

        async def position():
            await page.evaluate(
                "() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))"
            )
            return (await mode.bounding_box())["y"]

        async def bottom():
            await main.evaluate(
                "el => el.scrollIntoView({block: 'end', behavior: 'instant'})"
            )
            assert (await main.bounding_box())["y"] < 0
            return await position()

        top = await bottom()
        for name, total in [("Valeur", "687 €"), ("Bouteilles", "32")]:
            await mode.get_by_role("radio", name=name).tap()
            await expect(panel.locator(".donut strong")).to_have_text(total)
            assert await position() == pytest.approx(top, abs=1)

        await panel.locator(".groups ha-dropdown").get_by_role("button").tap()
        await page.get_by_role("menuitem", name="Par région").tap()
        await expect(legend.locator("button")).to_have_count(7)
        top = await bottom()
        await legend.evaluate("el => el.scrollTop = 35")
        await mode.get_by_role("radio", name="Valeur").tap()
        await expect(panel.locator(".donut strong")).to_have_text("687 €")
        assert await position() == pytest.approx(top, abs=1)
        assert await legend.evaluate("el => el.scrollTop") == 35

        # On resume HA can resend the panel configuration and the cellar snapshot.
        await panel.evaluate("""p => {
            p.panel = {config: structuredClone(p.config)};
            p.updateInventory(structuredClone(p.data));
        }""")
        await expect(panel.locator(".stock-months button")).to_have_count(12)
        assert await position() == pytest.approx(top, abs=1)
        assert await legend.evaluate("el => el.scrollTop") == 35
        await change(
            cellar,
            "add",
            id=next(iter(cellar.data["wines"])),
            rack=list(cellar.data["racks"])[5],
            quantity=1,
        )
        await expect(panel.locator(".stock-marker text")).to_have_text("33")
        assert await position() == pytest.approx(top, abs=1)
        assert await legend.evaluate("el => el.scrollTop") == 35
        await browser.close()
