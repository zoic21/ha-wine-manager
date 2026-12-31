"""Check the panel inside the Home Assistant frontend."""

import asyncio
import json
import os

import pytest
from homeassistant.components import frontend
from playwright.async_api import async_playwright, expect


async def open_panel(page, hass, url, *, group="system-admin"):
    # Home Assistant automatically makes the first user the owner.
    if group != "system-admin":
        await hass.auth.async_create_user("Owner", group_ids=["system-admin"])
    user = await hass.auth.async_create_user("Test", group_ids=[group])
    assert user.is_admin == (group == "system-admin")
    refresh = await hass.auth.async_create_refresh_token(user, client_id=url + "/")
    tokens = {
        "hassUrl": url,
        "clientId": url + "/",
        "access_token": hass.auth.async_create_access_token(refresh),
        "expires": 4102444800000,
        "expires_in": 1800,
        "refresh_token": refresh.token,
        "token_type": "Bearer",
    }
    await page.add_init_script(
        f"if (location.origin === {json.dumps(url)}) {{"
        f"localStorage.setItem('hassTokens', JSON.stringify({json.dumps(tokens)}));"
        "localStorage.setItem('selectedLanguage', JSON.stringify('fr'));}"
    )
    page.set_default_timeout(10000)
    await page.goto(url + "/wine-manager", wait_until="domcontentloaded")
    config = hass.data[frontend.DATA_PANELS]["wine-manager"].config["_panel_custom"]
    panel = page.locator(config["name"])
    # HA loads and registers custom panels lazily on a cold browser. Keep the
    # usual ten-second deadline for rendering the cellar once HA attaches it.
    await panel.wait_for(state="attached", timeout=30000)
    await panel.locator("ha-card").first.wait_for()
    return panel


async def check_width(panel):
    assert await panel.evaluate("""panel =>
        [panel, ...panel.shadowRoot.querySelectorAll('h1, main, .actions, .views, ha-chip-set, ha-list-nav, ha-card, ha-form')]
          .every(el => el.scrollWidth <= el.clientWidth + 1)""")


async def fold_and_reopen(button):
    """Pointer focus must not leave the header grey. Keyboard toggle still works."""
    await expect(button).to_have_attribute("aria-expanded", "true")
    await button.click()
    await expect(button).to_have_attribute("aria-expanded", "false")
    await expect(button).to_be_focused()
    assert await button.evaluate("""button =>
        getComputedStyle(button.parentElement).backgroundColor === "rgba(0, 0, 0, 0)" """)
    await button.press("Enter")
    await expect(button).to_have_attribute("aria-expanded", "true")


@pytest.mark.asyncio
async def test_panel_accent_follows_theme(wine_server, page):
    """Keep the plum palette local and update an open dialog without a reload."""
    from test_cellar import example

    hass, entry, url = wine_server
    await example(entry.runtime_data)
    panel = await open_panel(page, hass, url)
    await panel.evaluate("""p => {
        p.style.setProperty("--signature-card-border-radius", "24px");
        p.style.setProperty("--signature-card-border-color", "rgb(80, 72, 92)");
        p.style.setProperty("--signature-card-box-shadow", "none");
        p.style.setProperty("--signature-icon-border-radius", "9px");
    }""")
    tile = panel.locator(".grid .wine").first
    await expect(tile).to_have_css("border-radius", "24px")
    await expect(tile).to_have_css("border-color", "rgb(80, 72, 92)")
    await expect(tile).to_have_css("box-shadow", "none")
    await expect(tile.locator(".cover")).to_have_css("border-radius", "18px")
    await expect(panel.locator(".toolbar > ha-icon-button")).to_have_css(
        "border-radius", "9px"
    )
    await expect(tile.locator(".step small")).to_be_visible()
    assert await tile.locator(".step ha-icon-button").evaluate_all("""buttons =>
        buttons.length === 2 && buttons.every(b =>
            getComputedStyle(b, "::before").borderRadius === "9px" &&
            b.offsetWidth >= 44 && b.offsetHeight >= 44)
    """)
    await panel.get_by_role("button", name="Réglages").click()
    dialog = panel.locator(".settings-dialog")
    await dialog.get_by_role("radio", name="Liste").click()
    save = dialog.get_by_role("button", name="Enregistrer")
    await expect(save).to_be_enabled()
    for scheme, accent, fill in [
        ("light", "rgb(120, 64, 152)", "rgb(120, 64, 152)"),
        ("dark", "rgb(205, 160, 234)", "rgb(140, 81, 172)"),
    ]:
        await page.emulate_media(color_scheme=scheme)
        await expect(panel.locator(".totals strong").first).to_have_css("color", accent)
        await expect(panel.locator(".actions ha-icon-button").last).to_have_css(
            "background-color", fill
        )
        await expect(save).to_have_css("background-color", fill)
        await expect(save).to_have_css("color", "rgb(255, 255, 255)")
        assert await panel.evaluate("""p => {
            const style = getComputedStyle(p);
            return style.getPropertyValue("--ha-color-text-link").trim() ===
                style.getPropertyValue("--primary-color").trim();
        }""")
        assert await panel.evaluate("""p =>
            !getComputedStyle(document.documentElement).getPropertyValue('--wine-fill')
            && getComputedStyle(p.parentElement).getPropertyValue('--primary-color')
               !== getComputedStyle(p).getPropertyValue('--primary-color')""")
    await page.keyboard.press("Escape")
    await expect(dialog).to_have_count(0)
    await panel.get_by_role("link", name="Statistiques").click()
    await expect(panel.locator(".evolution")).to_have_css("border-radius", "24px")
    await expect(panel.locator(".stock-wave")).to_have_css("stroke", accent)
    await expect(panel.locator(".balance .flow-out")).not_to_have_css("color", accent)
    await expect(panel.locator(".stats .report-title ha-icon-button")).to_have_css(
        "color", accent
    )
    await panel.get_by_role("link", name="Historique").click()
    selector = panel.locator(".report-filter ha-control-select")
    assert await selector.evaluate("""el => {
        const style = getComputedStyle(el);
        return style.getPropertyValue("--control-select-background").trim() ===
            style.getPropertyValue("--primary-color").trim();
    }""")
    await panel.get_by_role("link", name="Sommelier").click()
    await expect(panel.locator(".meal-title ha-icon-button")).to_have_css(
        "border-radius", "9px"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "width,theme", [(360, "dark"), (390, "light"), (1280, "dark"), (1440, "light")]
)
async def test_panel(wine_server, width, theme):
    hass, entry, url = wine_server
    errors = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        page = await browser.new_page(
            viewport={"width": width, "height": 844},
            is_mobile=width < 600,
            has_touch=width < 600,
            color_scheme=theme,
        )
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        panel = await open_panel(page, hass, url)
        dialog = panel.locator(".wine-dialog")
        shell = panel.locator("hass-tabs-subpage")
        nav = shell.get_by_role("navigation")
        await expect(nav.get_by_role("link")).to_have_count(4)
        await expect(shell.locator("ha-menu-button")).to_have_count(1)
        await expect(shell.locator("ha-icon-button-arrow-prev")).to_have_count(0)
        if width < 600:
            await shell.evaluate(
                "el => el.style.setProperty('--safe-area-inset-bottom', '34px')"
            )
        bounds = await nav.bounding_box()
        if width < 600:
            assert (
                abs(bounds["y"] + bounds["height"] - page.viewport_size["height"]) < 1
            )
            assert bounds["height"] >= 90
        else:
            assert abs(bounds["y"]) < 1
        assert await nav.evaluate("el => el.scrollWidth <= el.clientWidth + 1")

        async def active(name):
            await expect(nav.get_by_role("link", name=name)).to_have_attribute(
                "aria-current", "page"
            )
            await expect(nav.locator('a[aria-current="page"]')).to_have_count(1)

        await active("Ma cave")

        def button(label):
            return panel.get_by_role("button", name=label, exact=True)

        await expect(panel.get_by_text("Votre cave est vide")).to_be_visible()
        await expect(panel.locator(".measures")).to_be_empty()
        await expect(
            panel.get_by_role("radio", name="Grille", exact=True)
        ).to_be_checked()
        await check_width(panel)
        await panel.get_by_role("radio", name="Clayettes", exact=True).click()
        await expect(panel.get_by_text("Aucune clayette")).to_be_visible()
        await panel.get_by_role("radio", name="Grille", exact=True).click()

        await button("Ajouter").press("Enter")
        await dialog.get_by_role("textbox", name="Cuvée").fill("Les Terrasses " * 12)
        await dialog.get_by_role("spinbutton", name="Quantité").press("ArrowUp")
        await expect(
            dialog.get_by_role("spinbutton", name="Quantité")
        ).to_have_attribute("aria-valuenow", "2")
        await check_width(panel)
        await page.keyboard.press("Escape")
        await expect(dialog).to_have_count(0)
        await button("Scanner une étiquette").click()
        await expect(
            dialog.get_by_text("La lecture d’étiquette", exact=False)
        ).to_be_visible()
        await (
            dialog.locator("ha-dialog-footer")
            .get_by_role("button", name="Fermer")
            .click()
        )
        await expect(dialog).to_have_count(0)

        for name, heading in [
            ("Sommelier", "Que boire ce soir ?"),
            ("Historique", "Mouvements"),
            ("Statistiques", "Évolution du stock"),
        ]:
            await nav.get_by_role("link", name=name).press("Enter")
            await active(name)
            await expect(panel.get_by_role("heading", name=heading)).to_be_visible()
            if name == "Historique":
                await expect(panel.locator(".no-report")).to_have_text(
                    "Aucun mouvement sur cette période."
                )
            if name == "Statistiques":
                await expect(panel.locator(".overview strong")).to_have_text(
                    ["0", "—", "—"]
                )
            await check_width(panel)
            await page.go_back()
            await active("Ma cave")
            await expect(panel.get_by_text("Votre cave est vide")).to_be_visible()

        await button("Réglages").click()
        await dialog.get_by_role("button", name="Cave et capteurs").click()
        capacity = dialog.get_by_role("spinbutton")
        await capacity.fill("4.5")
        await button("Enregistrer").click()
        await expect(
            dialog.get_by_text("Indiquez un nombre entier", exact=False)
        ).to_be_visible()
        assert not entry.options
        await capacity.fill("48")
        await check_width(panel)
        await dialog.get_by_role("button", name="Affichage").click()
        await dialog.get_by_role("radio", name="Liste").click()
        await button("Enregistrer").click()
        await expect(panel.get_by_text("0 / 48 bouteilles")).to_be_visible()
        await page.reload(wait_until="domcontentloaded")
        await expect(
            panel.get_by_role("radio", name="Liste", exact=True)
        ).to_be_checked()
        await button("Réglages").click()
        await dialog.get_by_role("button", name="Cave et capteurs").click()
        await dialog.get_by_role("spinbutton").fill("24")
        async with page.expect_response(
            lambda response: (
                response.request.method == "DELETE"
                and "/config/config_entries/options/flow/" in response.url
            )
        ) as cancelled:
            await button("Annuler").click()
        assert (await cancelled.value).ok
        await expect(dialog).to_have_count(0)
        assert entry.options["capacity"] == 48
        assert not hass.config_entries.options.async_progress()
        assert await hass.config_entries.async_reload(entry.entry_id)
        await expect(panel).to_have_count(1)
        await expect(panel.get_by_text("0 / 48 bouteilles")).to_be_visible()
        assert not errors
        await browser.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(320, "dark"), (1280, "light")], indirect=True)
async def test_settings_loading(wine_server, page):
    """Keep the settings sheet stable and cancellable during the first request."""
    hass, entry, url = wine_server
    panel = await open_panel(page, hass, url)
    endpoint = "**/config/config_entries/options/flow"
    started, release = asyncio.Event(), asyncio.Event()

    async def delayed(route):
        response = await route.fetch()
        started.set()
        await release.wait()
        await route.fulfill(response=response)

    await page.route(endpoint, delayed)
    dialog = panel.locator(".wine-dialog")
    settings = panel.get_by_role("button", name="Réglages")
    cancel = dialog.get_by_role("button", name="Annuler")
    save = dialog.get_by_role("button", name="Enregistrer")
    loading = dialog.get_by_text("Chargement des réglages…")
    export = dialog.get_by_role("button", name="Exporter la cave")
    await settings.click()
    try:
        await asyncio.wait_for(started.wait(), 5)
        await expect(loading).to_be_visible()
        await expect(export).to_be_hidden()
        await expect(save).to_be_disabled()
        await cancel.click(trial=True)
        before = await dialog.locator("ha-dialog-header").bounding_box()
    finally:
        release.set()
    await expect(loading).to_be_hidden()
    await expect(save).to_be_disabled()
    await expect(dialog.get_by_role("radio", name="Grille")).to_be_checked()
    await expect(export).to_be_hidden()
    await dialog.get_by_role("button", name="Cave et capteurs").press("Enter")
    await expect(dialog.get_by_role("spinbutton")).to_be_visible()
    await dialog.get_by_role("button", name="Outils de la cave").click()
    await expect(export).to_be_visible()
    after = await dialog.locator("ha-dialog-header").bounding_box()
    assert abs(before["y"] - after["y"]) <= 1
    await check_width(panel)
    await cancel.click()
    await expect(dialog).to_have_count(0)

    started.clear()
    release.clear()
    await settings.click()
    try:
        await asyncio.wait_for(started.wait(), 5)
        await cancel.click()
        await expect(dialog).to_have_count(0)
    finally:
        release.set()
    async with asyncio.timeout(5):
        while hass.config_entries.options.async_progress():
            await asyncio.sleep(0.05)
    assert not entry.options
    await expect(dialog).to_have_count(0)


@pytest.mark.asyncio
async def test_settings_load_error(wine_server, page):
    """A failed request replaces the spinner with an actionable error."""
    hass, _, url = wine_server
    panel = await open_panel(page, hass, url)
    await page.route(
        "**/config/config_entries/options/flow", lambda route: route.fulfill(status=503)
    )
    await panel.get_by_role("button", name="Réglages").click()
    dialog = panel.locator(".wine-dialog")
    await expect(
        dialog.get_by_text("Impossible de charger", exact=False)
    ).to_be_visible()
    await expect(dialog.locator("ha-spinner")).to_have_count(0)
    await expect(dialog.get_by_role("button", name="Enregistrer")).to_be_disabled()
    await dialog.get_by_role("button", name="Annuler").click()
    await expect(dialog).to_have_count(0)


@pytest.mark.asyncio
async def test_panel_during_slow_reload(wine_server, page, monkeypatch):
    """Keep the URL available, but don't publish an empty snapshot during reload."""
    from test_cellar import WINE, change

    from custom_components.wine_manager.cellar import Cellar

    hass, entry, url = wine_server
    await change(entry.runtime_data, "create", wine=WINE, quantity=6)
    panel = await open_panel(page, hass, url)
    started, release = asyncio.Event(), asyncio.Event()
    load = Cellar.load

    async def delayed_load(cellar):
        started.set()
        await release.wait()
        await load(cellar)

    monkeypatch.setattr(Cellar, "load", delayed_load)
    reload_task = asyncio.create_task(hass.config_entries.async_reload(entry.entry_id))
    try:
        await asyncio.wait_for(started.wait(), 5)
        assert "wine-manager" in hass.data[frontend.DATA_PANELS]
        await page.reload(wait_until="domcontentloaded")
        await expect(panel.locator("hass-tabs-subpage")).to_be_visible()
        await expect(panel.get_by_text("Votre cave est vide")).to_have_count(0)
    finally:
        release.set()
        assert await reload_task
    await expect(panel.locator(".totals strong").first).to_have_text("6")


@pytest.mark.asyncio
async def test_readings_and_access(wine_server):
    hass, entry, url = wine_server
    opts = {
        "view": "racks",
        "temperature": "sensor.cave",
        "humidity": "sensor.humidity",
    }
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(flow["flow_id"], opts)
    await hass.async_block_till_done()
    hass.states.async_set(
        "sensor.cave",
        "13",
        {"device_class": "temperature", "unit_of_measurement": "°C"},
    )
    hass.states.async_set("sensor.humidity", "unavailable")
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        page = await browser.new_page(
            viewport={"width": 320, "height": 640}, is_mobile=True
        )
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        panel = await open_panel(page, hass, url, group="system-users")
        await expect(panel.get_by_text("Aucune clayette")).to_be_visible()
        shell = panel.locator("hass-tabs-subpage")
        await shell.get_by_role("link", name="Historique").click()
        await expect(panel.get_by_role("heading", name="Mouvements")).to_be_visible()
        await shell.locator("ha-icon-button-arrow-prev").click()
        await expect(panel.get_by_text("Aucune clayette")).to_be_visible()
        await expect(panel.get_by_role("button", name="Réglages")).to_have_count(0)
        measures = panel.locator(".measures")
        await expect(measures).to_contain_text("13")
        await expect(measures.locator("ha-button")).to_have_count(1)
        hass.states.async_set(
            "sensor.humidity",
            "62",
            {"device_class": "humidity", "unit_of_measurement": "%"},
        )
        await expect(measures).to_contain_text("62")
        await check_width(panel)
        hass.states.async_set("sensor.cave", "unknown")
        hass.states.async_remove("sensor.humidity")
        await expect(measures).to_be_empty()
        await shell.locator("ha-icon-button-arrow-prev").click()
        await page.wait_for_url("**/home/**")
        assert not errors
        await browser.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(320, "light"), (1280, "dark")], indirect=True)
async def test_settings_sections(wine_server, page):
    """Keep edits across sections, and allow tools again after a full revert."""
    hass, entry, url = wine_server
    hass.states.async_set(
        "sensor.cellar",
        "13",
        {"device_class": "temperature", "friendly_name": "Cave " * 22},
    )
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("button", name="Réglages").click()
    dialog = panel.locator(".settings-dialog")

    def button(name):
        return dialog.get_by_role("button", name=name)

    save = button("Enregistrer")
    await expect(save).to_be_disabled()
    await dialog.get_by_role("radio", name="Clayettes").click()
    await dialog.get_by_role("radio", name="Monogramme").check()
    await expect(save).to_be_enabled()
    await button("Cave et capteurs").click()
    await fold_and_reopen(button("Cave et capteurs"))
    capacity = dialog.get_by_role("spinbutton")
    await expect(capacity).to_be_visible()
    # Compare in one frame, including after a rapid close and reopen.
    assert await button("Cave et capteurs").evaluate("""button => {
        const panel = button.getRootNode().host;
        const form = panel.querySelector("ha-form");
        const bounds = form.getBoundingClientRect();
        const top = bounds.top + parseFloat(getComputedStyle(form).paddingTop);
        return top - button.getBoundingClientRect().bottom >= 12 &&
            bounds.bottom <= panel.getBoundingClientRect().bottom + 1;
    }""")
    await expect(button("Affichage")).to_have_accessible_name(
        "Affichage Clayettes · Monogramme"
    )
    await dialog.get_by_role("spinbutton").fill("120")
    await dialog.locator("ha-switch").click()
    await dialog.get_by_role("button", name="Température").click()
    tools = button("Outils de la cave")
    desktop = page.viewport_size["width"] >= 600
    if desktop:
        # HA exposes the options before picker-opened. Wait for the save lock,
        # then switch sections as this picker closes, before it commits the value.
        await expect(save).to_be_disabled()
        await dialog.locator(
            ".settings-sections ha-expansion-panel[expanded]"
        ).evaluate(
            """(section, button) => section.addEventListener(
                "wa-hide", () => button.click(), {capture: true, once: true})""",
            await tools.element_handle(),
        )
    await page.get_by_role("option", name="Cave").click()
    if not desktop:
        await button("Effacer").wait_for()
        await check_width(panel)
        # Selecting a sensor can change the form height. It must not cover the next header.
        assert await dialog.locator(
            ".settings-sections ha-expansion-panel[expanded] > ha-form"
        ).evaluate(
            """form => form.getBoundingClientRect().bottom <=
                form.parentElement.nextElementSibling.getBoundingClientRect().top"""
        )
        await tools.click()
    await expect(tools).to_have_attribute("aria-expanded", "true")
    await check_width(panel)
    await expect(button("Cave et capteurs")).to_have_accessible_name(
        "Cave et capteurs 120 bouteilles · Température"
    )
    await expect(button("Sauvegardes automatiques")).to_be_disabled()
    await expect(button("Importer la cave")).to_be_disabled()
    await expect(button("Compléter les fiches")).to_be_disabled()
    await expect(button("Corriger les fiches")).to_be_disabled()
    await expect(button("Exporter la cave")).to_be_enabled()
    await save.click()
    await expect(dialog).to_have_count(0)
    await hass.async_block_till_done()
    assert dict(entry.options) == {
        "view": "racks",
        "label_style": "monogram",
        "show_conditions": False,
        "capacity": 120,
        "temperature": "sensor.cellar",
    }
    await panel.get_by_role("button", name="Réglages").click()
    await expect(dialog.get_by_role("radio", name="Clayettes")).to_be_checked()
    await expect(dialog.get_by_role("radio", name="Monogramme")).to_be_checked()
    await dialog.get_by_role("radio", name="Gravure").check()
    await expect(save).to_be_enabled()
    await dialog.get_by_role("radio", name="Monogramme").check()
    await expect(save).to_be_disabled()
    await button("Outils de la cave").press("Space")
    await expect(button("Sauvegardes automatiques")).to_be_enabled()
    await expect(button("Importer la cave")).to_be_enabled()
    await page.keyboard.press("Escape")
    await expect(dialog).to_have_count(0)
