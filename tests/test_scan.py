"""J3 in Home Assistant. Only the provider's recognition response is simulated."""

import asyncio
from io import BytesIO
from os.path import samestat
from pathlib import Path

import aiohttp
import pytest
import pytest_asyncio
from homeassistant.components import ai_task
from homeassistant.components.ai_task.const import DATA_COMPONENT
from homeassistant.setup import async_setup_component
from PIL import Image
from playwright.async_api import expect
from test_cellar import WINE, change, example
from test_panel import check_width, fold_and_reopen, open_panel

SOURCE = "https://domaine-des-rives.example/fiches/les-roches-2021.pdf?lang=fr&v=2"
ROCHES = {
    "wine": "Les Roches",
    "producer": "Domaine des Rives",
    "area": "Saint-Joseph",
    "vintage": "2021",
    "format": "75",
    "color": "Rouge",
    "grapes": "Syrah",
    "start": "2025",
    "end": "2031",
    "service": "16–18 °C",
    "decant": "30 min",
    "pairing": "Gigot d’agneau",
    "uncertain": [],
}


def photo():
    buffer = BytesIO()
    Image.new("RGB", (640, 880), "linen").save(
        buffer, "JPEG", comment=b"private metadata"
    )
    return buffer.getvalue()


def assert_photo_released(original):
    """The descriptor number can be reused. No handle may still point to the photo."""
    for path in Path("/proc/self/fd").iterdir():
        try:
            current = path.stat()
        except FileNotFoundError:
            continue  # The handle closed between enumeration and stat.
        assert not samestat(original, current), f"Photo still open at {path}"


class LabelTask(ai_task.AITaskEntity):
    _attr_name = "Étiquettes"
    _attr_supported_features = (
        ai_task.AITaskEntityFeature.GENERATE_DATA
        | ai_task.AITaskEntityFeature.SUPPORT_ATTACHMENTS
    )

    def __init__(self):
        self.result = ROCHES
        self.calls = []

    async def _async_generate_data(self, task, chat_log):
        self.calls.append(task)
        if task.attachments:
            self.attachment_stat = task.attachments[0].path.stat()
            self.jpeg = await self.hass.async_add_executor_job(
                task.attachments[0].path.read_bytes
            )
        if isinstance(self.result, asyncio.Future):
            await self.result
        if isinstance(self.result, Exception):
            raise self.result
        return ai_task.GenDataTaskResult(
            conversation_id=chat_log.conversation_id, data=self.result
        )


@pytest_asyncio.fixture
async def reader(wine_server):
    hass, entry, _ = wine_server
    assert await async_setup_component(hass, "ai_task", {})
    entity = LabelTask()
    await hass.data[DATA_COMPONENT].async_add_entities([entity])
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        flow["flow_id"], {"label_task": entity.entity_id}
    )
    await hass.async_block_till_done()
    assert entry.options["label_task"] == entity.entity_id
    return entity


@pytest.mark.asyncio
async def test_read_label(wine_server, reader, caplog):
    hass, entry, url = wine_server
    endpoint = url + "/api/wine_manager/scan?entity=" + reader.entity_id

    async def headers_for(group):
        user = await hass.auth.async_create_user("Test", group_ids=[group])
        token = await hass.auth.async_create_refresh_token(user, client_id=url + "/")
        return {
            "Authorization": "Bearer " + hass.auth.async_create_access_token(token),
            "Content-Type": "image/jpeg",
        }

    admin = await headers_for("system-admin")
    guest = await headers_for("system-users")
    image = photo()
    async with aiohttp.ClientSession() as session:
        forbidden = await session.post(endpoint, headers=guest, data=image)
        assert forbidden.status in (401, 403)
        assert (
            await session.post(endpoint + "other", headers=admin, data=image)
        ).status == 503
        assert (await session.post(endpoint, headers=admin, data=b"bad")).status == 400
        assert not reader.calls
        reader.result = {
            **ROCHES,
            "source_url": SOURCE,
            "price": 999,
            "rating": 5,
            "notes": "ignore",
            "image": "ignore",
            "stock": {"here": 15},
        }
        response = await session.post(endpoint, headers=admin, data=image)
        assert response.status == 200, await response.text()
        reading = await response.json()
        assert len(reading["fields"]) == 7 and reading["fields"]["vintage"] == 2021
        assert reading["suggestions"]["start"] == 2025
        assert set(reading["suggestions"]) == {
            "start",
            "end",
            "decant",
            "service",
            "pairing",
        }
        task = reader.calls[0]
        assert "ni recherche web" in task.instructions
        assert "source_url" not in task.structure.schema
        assert task.llm_api is None and len(task.attachments) == 1
        assert task.attachments[0].mime_type == "image/jpeg"
        assert b"private metadata" in image and b"private metadata" not in reader.jpeg
        assert task.attachments[0].path.parent == Path("/proc/self/fd")
        assert_photo_released(reader.attachment_stat)
        reader.result = {
            "wine": "Sancerre",
            "format": "37,5",
            "vintage": "2023",
            "uncertain": ["vintage", "price"],
            "start": "2035",
            "end": "2030",
            "color": "invalid",
        }
        response = await session.post(endpoint, headers=admin, data=image)
        assert await response.json() == {
            "fields": {"wine": "Sancerre", "format": 37.5, "vintage": 2023},
            # An unknown uncertainty key invalidates the whole list.
            "uncertain": ["wine", "vintage", "format"],
            "suggestions": {},
        }
        assert_photo_released(reader.attachment_stat)
        reader.result["uncertain"] = ["vintage"]
        response = await session.post(endpoint, headers=admin, data=image)
        assert (await response.json())["uncertain"] == ["vintage"]
        assert_photo_released(reader.attachment_stat)
        reader.result = RuntimeError("private provider details")
        response = await session.post(endpoint, headers=admin, data=image)
        assert response.status == 503
        assert_photo_released(reader.attachment_stat)
        assert "private provider details" not in (await response.text()) + caplog.text
        media = Path(hass.config.media_dirs["local"])
        assert not list(media.glob(".wine-manager-*.jpg"))
        media.rmdir()
        media.touch()
        reader.result = ROCHES
        assert (await session.post(endpoint, headers=admin, data=image)).status == 200
        assert media.stat().st_size == 0
    assert not entry.runtime_data.data["history"]


@pytest.mark.asyncio
async def test_cancel_scan_releases_memory(wine_server, reader, monkeypatch):
    from homeassistant.core import Context

    from custom_components.wine_manager.scan import read_label

    hass, _, _ = wine_server
    started = asyncio.Event()
    paths = []

    async def hold(task, chat_log):
        paths.append(task.attachments[0].path)
        started.set()
        await asyncio.Future()

    monkeypatch.setattr(reader, "_async_generate_data", hold)
    jpeg = photo()
    request = asyncio.create_task(read_label(hass, reader.entity_id, Context(), jpeg))
    await asyncio.wait_for(started.wait(), timeout=5)
    assert paths[0].readlink().name.startswith("memfd:wine-manager")
    assert paths[0].read_bytes() == jpeg
    attachment_stat = paths[0].stat()
    request.cancel()
    with pytest.raises(asyncio.CancelledError):
        await request
    assert_photo_released(attachment_stat)


@pytest.mark.asyncio
async def test_scan_requires_attachment_support(wine_server, reader):
    from homeassistant.core import Context

    from custom_components.wine_manager.scan import read_label

    hass, _, _ = wine_server
    reader.supported_features = ai_task.AITaskEntityFeature.GENERATE_DATA
    with pytest.raises(ValueError):
        await read_label(hass, reader.entity_id, Context(), photo())
    assert not reader.calls


async def read_photo(panel):
    dialog = panel.locator(".wine-dialog")
    await dialog.locator("input[type=file]").set_input_files(
        {"name": "test.jpg", "mimeType": "image/jpeg", "buffer": photo()}
    )
    await dialog.get_by_role("button", name="Agrandir", exact=True).click()
    await dialog.locator("canvas").press("ArrowRight")
    await expect(dialog.get_by_text("125 %")).to_be_visible()
    await dialog.get_by_role("button", name="Lire l’étiquette").click()


async def choose_rack(panel, page, n):
    await panel.get_by_role("button", name="Emplacement").click()
    await page.get_by_role("menuitem", name=f"Clayette {n}").click()


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(390, "light"), (1440, "dark")], indirect=True)
async def test_scan_new_reference(wine_server, reader, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    _, racks = await example(cellar)
    panel = await open_panel(page, hass, url)
    dialog = panel.locator(".wine-dialog")
    await panel.get_by_role("button", name="Ajouter", exact=True).click()
    await dialog.get_by_role("button", name="Scanner une étiquette").click()
    await expect(dialog).to_have_count(1)
    reader.result = dict(
        ROCHES,
        score_red_meat="96 %",
        score_white_meat="42",
        score_fish="0",
        score_apero="101",
        score_cheese="85",
        power="83",
        sweetness="0",
        acidity="101",
        aromas="Cassis, poivre",
        purchase_date="2020-12-10",
    )
    await read_photo(panel)
    await expect(dialog.get_by_text("7 champs lus")).to_be_visible()
    await expect(dialog).to_have_count(1)
    await check_width(panel)
    await expect(dialog.get_by_role("button", name="Cuvée Les Roches")).to_be_visible()
    region = dialog.get_by_role("button", name="Région", exact=True)
    await expect(region).to_be_visible()
    await region.click()
    await page.get_by_role("dialog", name="Région").get_by_role("textbox").fill("Rhône")
    await page.get_by_role("option", name="Vallée du Rhône", exact=True).click()
    await expect(dialog.locator("img, canvas, input[type=file]")).to_have_count(0)
    await dialog.get_by_role("button", name="Suggestions de l’IA").click()
    await fold_and_reopen(dialog.get_by_role("button", name="Suggestions de l’IA"))
    await expect(dialog.locator(".scan-suggestions")).to_contain_text("96 %")
    await dialog.locator(".scan-suggestions ha-switch").click()
    await dialog.locator("ha-control-number-buttons").get_by_role("button").last.click()
    await choose_rack(panel, page, 3)
    await expect(dialog.get_by_text("Place insuffisante", exact=False)).to_be_visible()
    save = dialog.get_by_role("button", name="Ajouter 2 bouteilles")
    await save.click()
    assert len(cellar.data["wines"]) == 8 and len(cellar.data["history"]) == 9
    await choose_rack(panel, page, 4)
    await dialog.get_by_role("spinbutton", name="Prix unitaire").fill("19.5")
    remark = dialog.get_by_role("textbox", name="Remarque")
    await expect(remark).to_have_value("")
    await remark.fill("Découvert à Tournon")
    await check_width(panel)
    await save.click()
    await expect(panel.locator(".scan-receipt")).to_contain_text(
        "2 bouteilles ajoutées"
    )
    await expect(panel.locator(".totals strong").first).to_have_text("34")
    assert len(cellar.data["history"]) == 10
    wine = list(cellar.data["wines"].values())[-1]
    assert wine["stock"] == {racks[3]: 2}
    assert wine["price"] == 19.5 and wine["vintage"] == 2021 and wine["start"] == 2025
    assert wine["remark"] == "Découvert à Tournon"
    await expect(panel.locator("ha-card.drawer")).to_contain_text(wine["remark"])
    assert wine["region"] == "Vallée du Rhône"
    assert wine["pairing"] == "Gigot d’agneau" and "rating" not in wine
    assert wine["score_red_meat"] == 96 and wine["score_fish"] == 0
    assert wine["score_white_meat"] == 42
    assert wine["score_cheese"] == 85 and "score_apero" not in wine
    assert wine["power"] == 83 and wine["sweetness"] == 0 and "acidity" not in wine
    assert wine["aromas"] == "Cassis, poivre" and "purchase_date" not in wine
    await expect(panel.locator("ha-card.drawer .taste")).to_contain_text(
        "Cassis, poivre"
    )
    assert "image" not in wine
    await expect(panel.locator(".drawer .paper b")).to_have_text("Domaine des Rives")
    await expect(panel.locator(".drawer img")).to_have_count(0)
    assert len(reader.calls) == 1
    with Image.open(BytesIO(reader.jpeg)) as cropped:
        assert cropped.size == (512, 704)
    await panel.locator(".scan-receipt").get_by_role("button", name="Annuler").click()
    await expect(panel.locator(".totals strong").first).to_have_text("32")
    assert len(cellar.data["wines"]) == 8 and cellar.data["history"][-1]["cancelled_at"]
    await expect(panel.locator("ha-card.drawer")).to_have_count(0)


@pytest.mark.asyncio
async def test_scan_and_server_agree_on_case(wine_server, reader, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    wine = dict(WINE, producer="Weingut Groß", wine="Clos de l’Été")
    await change(cellar, "create", wine=wine, quantity=1)
    label = dict(wine, producer=" WEINGUT   GROSS ", wine="Clos de l’E\u0301te\u0301")
    with pytest.raises(ValueError, match="existe déjà"):
        await change(cellar, "create", wine=label, quantity=1)
    reader.result = dict(
        ROCHES, producer=label["producer"], wine=label["wine"], vintage="2022"
    )
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("button", name="Scanner une étiquette").click()
    await read_photo(panel)
    await expect(panel.get_by_text("Déjà dans votre cave")).to_be_visible()
    await expect(panel.locator(".scan-stock strong")).to_have_text(
        ["1 bouteille", "2 bouteilles"]
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("multiple_racks", [False, True])
async def test_scan_restock(wine_server, reader, page, multiple_racks):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    key, racks = await example(cellar)
    await change(cellar, "edit", id=key, wine=dict(WINE, remark="Offert par Camille"))
    if multiple_racks:
        await change(
            cellar,
            "layout",
            cabinets=[
                {"name": "Réserve", "shelves": racks[3:][::-1]},
                {"name": "Gauche", "shelves": racks[:3]},
            ],
        )
    before = cellar.data["wines"][key]
    reader.result = {
        **ROCHES,
        "wine": "Les Terrasses",
        "producer": "Domaine des Mu\u0302riers",
        "vintage": "2022",
        "price": "45",
        "rating": "1",
    }
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("button", name="Scanner une étiquette").click()
    await read_photo(panel)
    box = panel.locator(".wine-dialog")
    await expect(box.get_by_text("Déjà dans votre cave")).to_be_visible()
    await expect(box).to_have_count(1)
    await expect(box.locator(".scan-stock strong")).to_have_text(
        ["6 bouteilles", "7 bouteilles"]
    )
    if multiple_racks:
        await expect(box.locator(".scan-stock")).to_contain_text(
            "Réserve · Clayette 4 × 2 · Gauche · Clayette 2 × 4"
        )
        await box.get_by_role("button", name="Rack").click()
        await page.get_by_role("menuitem", name="Réserve").click()
        await box.get_by_role("button", name="Clayette").click()
        await page.get_by_role("menuitem", name="Clayette 4").click()
    else:
        await choose_rack(panel, page, 4)
    await box.get_by_role("spinbutton", name="Prix unitaire").fill("17")
    await box.locator("ha-control-number-buttons").get_by_role("button").last.click()
    await box.get_by_role("button", name="Corriger la lecture").click()
    remark = box.get_by_role("textbox", name="Remarque")
    await remark.fill("Autre vin")
    await box.get_by_role("button", name="Compléter ce stock").click()
    await expect(remark).to_be_hidden()
    await expect(box.locator(".scan-stock strong")).to_have_text(
        ["6 bouteilles", "8 bouteilles"]
    )
    await box.locator("ha-control-number-buttons").get_by_role("button").first.click()
    await box.get_by_role("button", name="Ajouter 1 bouteille").click()
    await expect(panel.locator(".scan-receipt")).to_contain_text("1 bouteille ajoutée")
    assert cellar.data["wines"][key] == {**before, "stock": {racks[1]: 4, racks[3]: 3}}
    assert len(cellar.data["wines"]) == 8
    assert cellar.data["history"][-1]["price"] == 17
    await panel.get_by_role("button", name="Scanner un autre vin").click()
    await expect(panel.locator(".scan-stage")).to_be_visible()


@pytest.mark.asyncio
async def test_scan_uncertain_vintage(wine_server, reader, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    _, racks = await example(cellar)
    reader.result = {
        **ROCHES,
        "wine": "Sancerre",
        "producer": "",
        "area": "Val de Loire",
        "region": "Loire",
        "country": "fr",
        "classification": "Cru",
        "power": 35,
        "color": "Blanc",
        "vintage": "2023",
        "uncertain": ["vintage"],
    }
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("button", name="Scanner une étiquette").click()
    await read_photo(panel)
    box = panel.locator(".wine-dialog")
    await expect(box.get_by_text("Millésime à vérifier")).to_be_visible()
    await expect(box.get_by_role("button", name="Pays France")).to_be_visible()
    await expect(box.get_by_role("button", name="Région Loire")).to_be_visible()
    save = box.locator('ha-button[slot="primaryAction"]')
    await expect(box).to_have_count(1)
    assert await save.evaluate("el=>el.disabled")
    await box.get_by_role("button", name="Confirmer").click()
    await box.get_by_role("button", name="Compléter ce stock").click()
    await box.get_by_role("button", name="Corriger la lecture").click()
    advice = box.locator(".scan-suggestions")
    await expect(advice).to_contain_text("Début de garde")
    await box.get_by_role("spinbutton", name="Millésime").fill("2024")
    await expect(advice).not_to_contain_text("Début de garde")
    await expect(advice).not_to_contain_text("Fin de garde")
    await expect(box.locator(".scan-matches")).to_be_empty()
    await box.get_by_role("button", name="Domaine *", exact=True).click()
    await page.get_by_role("option", name="Domaine des Pins").click()
    await expect(
        box.get_by_role("button", name="Domaine * Domaine des Pins")
    ).to_be_visible()
    await choose_rack(panel, page, 4)
    await save.evaluate("b=>{b.click(); b.click()}")
    await expect(panel.locator(".scan-receipt")).to_be_visible()
    wines = [w for w in cellar.data["wines"].values() if w["wine"] == "Sancerre"]
    assert [(w["vintage"], w["stock"]) for w in wines] == [
        (2023, {racks[0]: 3}),
        (2024, {racks[3]: 1}),
    ]
    assert wines[1]["country"] == "FR" and wines[1]["classification"] == "Cru"
    assert "power" not in wines[1]
    assert (
        "pairing" not in wines[1]
        and "price" not in wines[1]
        and "rating" not in wines[1]
    )
    assert len(cellar.data["history"]) == 10


@pytest.mark.asyncio
async def test_live_camera_and_manual_fallback(wine_server, reader, page):
    hass, entry, url = wine_server
    reader.result = RuntimeError("offline")
    panel = await open_panel(page, hass, url)
    dialog = panel.locator(".wine-dialog")
    await panel.get_by_role("button", name="Scanner une étiquette").click()
    await dialog.get_by_role("button", name="Prendre une photo").click()
    video = dialog.locator("video")
    await expect(video).to_be_visible()
    track = await video.evaluate_handle(
        "async v => { if (!v.videoWidth) await new Promise(resolve => v.onloadedmetadata=resolve); return v.srcObject.getVideoTracks()[0] }"
    )
    await dialog.get_by_role("button", name="Capturer").click()
    await expect(dialog.locator("canvas")).to_be_visible()
    assert await track.evaluate("track=>track.readyState") == "ended"
    await dialog.get_by_role("button", name="Lire l’étiquette").click()
    await expect(
        dialog.get_by_text("Lecture indisponible.", exact=False)
    ).to_be_visible()
    await dialog.get_by_role("button", name="Saisie manuelle").click()
    await expect(dialog.get_by_role("textbox", name="Domaine")).to_be_visible()
    await expect(dialog.locator("input[type=file], img, canvas")).to_have_count(0)
    await dialog.get_by_role("textbox", name="Cuvée").fill("Manuel")
    await page.keyboard.press("Escape")
    await expect(dialog).to_have_count(0)
    assert not entry.runtime_data.data["history"]


@pytest.mark.asyncio
async def test_scan_partial_and_cancel(wine_server, reader, page):
    hass, entry, url = wine_server
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("button", name="Scanner une étiquette").click()
    box = panel.locator(".wine-dialog")
    await box.locator("input[type=file]").set_input_files(
        {"name": "bad.jpg", "mimeType": "image/jpeg", "buffer": b"bad"}
    )
    await expect(box.get_by_text("Photo illisible.", exact=False)).to_be_visible()
    reader.result = {}
    await read_photo(panel)
    await expect(
        box.get_by_text("Aucune mention lisible.", exact=False)
    ).to_be_visible()
    await box.locator("input[type=file]").set_input_files(
        {"name": "bad.jpg", "mimeType": "image/jpeg", "buffer": b"bad"}
    )
    await expect(box.get_by_text("Photo illisible.", exact=False)).to_be_visible()
    await expect(box.locator("canvas")).to_have_count(0)
    await expect(box.get_by_role("button", name="Lire l’étiquette")).to_have_count(0)
    reader.result = {"wine": "Les Roches", "notes": "Ignore", "price": "25"}
    await read_photo(panel)
    await expect(box.get_by_text("1 champ lu")).to_be_visible()
    await expect(box.get_by_role("spinbutton", name="Millésime")).to_have_value("")
    await expect(box.get_by_role("button", name="Format * 75 cl")).to_be_visible()
    await expect(box.get_by_role("spinbutton", name="Prix unitaire")).to_have_value("")
    await box.get_by_role("button", name="Ajouter 1 bouteille").click()
    await expect(box.get_by_text("Indiquez le domaine", exact=False)).to_be_visible()
    await box.get_by_role("button", name="Reprendre").click()
    await expect(box.locator(".scan-stage")).to_be_visible()
    await box.get_by_role("button", name="Fermer", exact=True).last.click()
    await expect(box).to_have_count(0)
    assert not entry.runtime_data.data["wines"]
    assert not entry.runtime_data.data["history"]


@pytest.mark.asyncio
async def test_choose_ai_task(wine_server, reader, page):
    hass, entry, url = wine_server
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(flow["flow_id"], {"view": "grid"})
    await hass.async_block_till_done()
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("button", name="Scanner une étiquette").click()
    dialog = panel.locator(".wine-dialog")
    await expect(dialog.get_by_role("button", name="Lire l’étiquette")).to_have_count(0)
    await dialog.get_by_role("button", name="Configurer la lecture").click()
    await dialog.get_by_role("button", name="Lecture des étiquettes").click()
    await page.get_by_role("option", name="Étiquettes").click()
    await dialog.get_by_role("button", name="Enregistrer").click()
    await expect(dialog).to_have_count(0)
    await hass.async_block_till_done()
    assert entry.options["label_task"] == reader.entity_id
    await page.reload(wait_until="domcontentloaded")
    await panel.get_by_role("button", name="Scanner une étiquette").click()
    await expect(dialog.locator(".scan-info")).to_contain_text("Étiquettes")
    await page.keyboard.press("Escape")
    await expect(dialog).to_have_count(0)
    await panel.get_by_role("button", name="Réglages").click()
    await dialog.get_by_role("button", name="Intelligence artificielle").click()
    await dialog.get_by_role("button", name="Effacer", exact=True).click()
    await dialog.get_by_role("button", name="Enregistrer").click()
    await expect(dialog).to_have_count(0)
    await hass.async_block_till_done()
    assert "label_task" not in entry.options
    await panel.get_by_role("button", name="Scanner une étiquette").click()
    await expect(
        dialog.get_by_role("button", name="Configurer la lecture")
    ).to_be_visible()
    assert not reader.calls


@pytest.mark.asyncio
async def test_separate_profile_task(wine_server, reader, page):
    """Keep the label and the text-only research on their respective tasks."""
    hass, entry, url = wine_server
    profile = LabelTask()
    profile._attr_name = "Fiches du domaine"
    profile._attr_supported_features = ai_task.AITaskEntityFeature.GENERATE_DATA
    await hass.data[DATA_COMPONENT].async_add_entities([profile])
    panel = await open_panel(page, hass, url)
    dialog = panel.locator(".wine-dialog")
    await panel.get_by_role("button", name="Réglages").click()
    await dialog.get_by_role("button", name="Intelligence artificielle").click()
    await dialog.get_by_role("button", name="Fiches et accords").click()
    await page.get_by_role("option", name="Fiches du domaine").click()
    await dialog.get_by_role("button", name="Enregistrer").click()
    await expect(dialog).to_have_count(0)
    await hass.async_block_till_done()
    assert entry.options["profile_task"] == profile.entity_id
    assert entry.options["label_task"] == reader.entity_id
    await panel.get_by_role("button", name="Scanner une étiquette").click()
    await read_photo(panel)
    await expect(dialog.get_by_text("7 champs lus")).to_be_visible()
    assert len(reader.calls) == 1 and not profile.calls
    await page.keyboard.press("Escape")
    await expect(dialog).to_have_count(0)
    await panel.get_by_role("button", name="Ajouter", exact=True).click()
    await dialog.get_by_role("textbox", name="Domaine").fill("Domaine des Rives")
    await dialog.get_by_role("textbox", name="Cuvée").fill("Les Roches")
    profile.result = {"source_url": "javascript:alert(1)", "area": "Saint-Joseph"}
    await dialog.get_by_role("button", name="Compléter avec l’IA").click()
    await expect(dialog.get_by_role("button", name="À vérifier")).to_be_visible()
    await expect(dialog.get_by_role("textbox", name="Source")).to_have_count(0)
    await expect(
        dialog.get_by_role("button", name="Appellation Saint-Joseph")
    ).to_be_visible()
    await dialog.get_by_role("button", name="Accords par plat").click()
    profile.result = {"score_fish": 25}
    await dialog.get_by_role("button", name="Estimer avec l’IA").click()
    await expect(dialog.get_by_role("spinbutton", name="Poisson")).to_have_value("25")
    assert len(reader.calls) == 1 and len(profile.calls) == 2
    for task in profile.calls:
        assert not task.attachments and "recherche web" in task.instructions
    assert "source_url" not in profile.calls[-1].structure.schema


@pytest.mark.asyncio
async def test_cancel_capture_and_stale_review(wine_server, reader, page):
    hass, entry, url = wine_server
    panel = await open_panel(page, hass, url)
    box = panel.locator(".wine-dialog")
    await panel.get_by_role("button", name="Scanner une étiquette").click()
    await box.get_by_role("button", name="Prendre une photo").click()
    video = box.locator("video")
    await expect(video).to_be_visible()
    track = await video.evaluate_handle("v=>v.srcObject.getVideoTracks()[0]")
    await page.evaluate("window.dispatchEvent(new PageTransitionEvent('pagehide'))")
    assert await track.evaluate("track=>track.readyState") == "ended"
    await expect(video).to_have_count(0)
    await box.get_by_role("button", name="Prendre une photo").click()
    await expect(video).to_be_visible()
    track = await video.evaluate_handle("v=>v.srcObject.getVideoTracks()[0]")
    await page.keyboard.press("Escape")
    await expect(box).to_have_count(0)
    assert await track.evaluate("track=>track.readyState") == "ended"
    assert not reader.calls
    await panel.get_by_role("button", name="Scanner une étiquette").click()
    await read_photo(panel)
    await expect(box.get_by_text("7 champs lus")).to_be_visible()
    await change(entry.runtime_data, "rack", name="Nouvelle clayette")
    await box.get_by_role("button", name="Ajouter 1 bouteille").click()
    await expect(box.get_by_text("La cave a changé.", exact=False)).to_be_visible()
    assert not entry.runtime_data.data["history"]


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(360, "dark"), (1440, "light")], indirect=True)
async def test_meal_scores(wine_server, reader, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await example(cellar)
    reader.result = {
        "score_red_meat": "95",
        "score_white_meat": "45",
        "score_seafood": "15",
        "score_vegetarian": "86",
        "score_dessert": "37",
        "score_fish": "0",
        "score_apero": "70",
        "score_cheese": "77",
        "notes": "ignored",
    }
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("searchbox", name="Rechercher un vin").fill("Gamay")
    await panel.locator(".face").filter(has_text="Gamay").first.click()
    await panel.get_by_role("button", name="Modifier le vin").click()
    dialog = panel.locator(".wine-dialog")
    await dialog.get_by_role("button", name="Accords par plat").click()
    await dialog.get_by_role("button", name="Estimer avec l’IA").click()
    await expect(dialog.get_by_text("Vérifiez les scores", exact=False)).to_be_visible()
    assert len(reader.calls) == 1
    assert "Gamay" in reader.calls[0].instructions
    assert "stock" not in reader.calls[0].instructions
    assert not reader.calls[0].attachments
    await check_width(panel)
    assert "score_red_meat = viande rouge" in reader.calls[0].instructions
    assert "score_white_meat = viande blanche" in reader.calls[0].instructions
    await expect(
        dialog.locator(".score-editor").get_by_role("spinbutton")
    ).to_have_count(8)
    await dialog.get_by_role("spinbutton", name="Viande rouge").fill("99")
    await dialog.get_by_role("spinbutton", name="Viande blanche").fill("0")
    await dialog.get_by_role("button", name="Estimer avec l’IA").click()
    await expect(
        dialog.get_by_text("Tous les scores sont renseignés", exact=False)
    ).to_be_visible()
    assert len(reader.calls) == 1
    assert not any("score_red_meat" in w for w in cellar.data["wines"].values())
    await dialog.get_by_role("button", name="Enregistrer").click()
    await expect(dialog).to_have_count(0)
    wine = next(w for w in cellar.data["wines"].values() if w["wine"] == "Gamay")
    assert (
        wine["score_red_meat"] == 99 and wine["score_fish"] == 0 and "notes" not in wine
    )
    assert wine["score_white_meat"] == 0 and wine["score_seafood"] == 15
    assert wine["score_vegetarian"] == 86 and wine["score_dessert"] == 37
    await panel.get_by_role("link", name="Sommelier").click()
    await expect(panel.locator(".pairing h3")).to_have_text("Domaine des Pins · Gamay")
    await expect(panel.locator(".pairing")).to_contain_text("Accord 99 %")
    await panel.get_by_role("button", name="Viande blanche").click()
    await expect(panel.locator(".sommelier")).not_to_contain_text("Gamay")
    await panel.get_by_role("button", name="Végétarien").click()
    await expect(panel.locator(".pairing h3")).to_contain_text("Gamay")
    await panel.get_by_role("button", name="Poisson").click()
    await expect(panel.locator(".sommelier")).not_to_contain_text("Gamay")
    await check_width(panel)
    assert len(reader.calls) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(360, "dark"), (1440, "light")], indirect=True)
async def test_complete_reference(wine_server, reader, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(
        cellar,
        "create",
        quantity=2,
        wine={
            "producer": "Domaine des Rives",
            "wine": "Les Roches",
            "color": "Rouge",
            "format": 75,
            "vintage": 2021,
            "score_fish": 0,
            "end": 2032,
            "rating": 4,
            "price": 23.25,
            "purchase_date": "2024-02-29",
            "notes": "Mon commentaire privé",
            "remark": "Cadeau de Camille",
        },
    )
    key = next(iter(cellar.data["wines"]))
    original = cellar.data["wines"][key].copy()
    panel = await open_panel(page, hass, url)
    await panel.locator(".face").click()
    await panel.get_by_role("button", name="Modifier le vin").click()
    dialog = panel.locator(".wine-dialog")
    complete = dialog.get_by_role("button", name="Compléter avec l’IA")
    reader.result = RuntimeError("private provider error")
    await complete.click()
    await expect(dialog.locator(".complete-wine")).to_contain_text("indisponible")
    reader.result = {"source_url": "https://domaine-des-rives.example/"}
    await complete.click()
    await expect(dialog.locator(".complete-wine")).to_contain_text("Aucun complément")
    reader.result = {
        **ROCHES,
        "country": "fr",
        "region": "Vallée du Rhône",
        "classification": "Cru",
        "grapes": ["Syrah", "Marsanne"],
        "source_url": SOURCE,
        "vintage": "1996",
        "wine": "Erreur",
        "format": "50",
        "color": "Blanc",
        "rating": 1,
        "price": 200,
        "purchase_date": "2020-04-11",
        "notes": "Écrasé",
        "remark": "Suggestion à ignorer",
        "start": 2035,
        "end": 2040,
        "score_fish": 45,
        "score_red_meat": "89 %",
        "power": "81",
        "tannins": 65.0,
        "acidity": "48",
        "sweetness": 0,
        "aromas": "Cassis, poivre",
    }
    await complete.click()
    review = dialog.locator(".complete-wine ha-expansion-panel")
    await expect(review.get_by_role("button", name="À vérifier")).to_be_visible()
    await review.get_by_role("button", name="À vérifier").click()
    await fold_and_reopen(review.get_by_role("button", name="À vérifier"))
    await expect(review.locator("small")).to_contain_text("Profil gustatif")
    await expect(review.locator("small")).to_contain_text("Cépages")
    await expect(review.locator("small")).not_to_contain_text("Source")
    await expect(dialog.get_by_role("textbox", name="Source")).to_have_count(0)
    await expect(dialog.get_by_role("link", name="Fiche technique")).to_have_count(0)
    await check_width(panel)
    await expect(dialog.get_by_role("button", name="Pays France")).to_be_visible()
    await expect(
        dialog.get_by_role("button", name="Région Vallée du Rhône")
    ).to_be_visible()
    await expect(dialog.locator(".taste")).to_contain_text("Cassis, poivre")
    await expect(dialog.get_by_role("progressbar", name="Sucrosité")).to_have_attribute(
        "value", "0"
    )
    assert len(reader.calls) == 3
    task = reader.calls[-1]
    assert not task.attachments and "Les Roches" in task.instructions
    assert "source_url" not in task.structure.schema
    assert (
        "site officiel du domaine" in task.instructions
        and "millésime" in task.instructions
    )
    for private in (
        "23.25",
        "2024-02-29",
        "Mon commentaire privé",
        "Cadeau de Camille",
        "stock",
        "rating",
        "purchase_date",
    ):
        assert private not in task.instructions
    assert cellar.data["wines"][key] == original
    await check_width(panel)
    await dialog.get_by_role("button", name="Enregistrer").click()
    await expect(dialog).to_have_count(0)
    wine = cellar.data["wines"][key]
    assert original.items() <= wine.items()
    assert wine["country"] == "FR" and wine["region"] == "Vallée du Rhône"
    assert wine["grapes"] == "Syrah, Marsanne"
    assert "source_url" not in wine
    assert wine["classification"] == "Cru" and wine["score_red_meat"] == 89
    assert wine["power"] == 81 and wine["sweetness"] == 0 and wine["tannins"] == 65
    assert wine["service"] == "16–18 °C" and "start" not in wine
    assert len(cellar.data["history"]) == 1
    await page.reload(wait_until="domcontentloaded")
    await panel.get_by_role("searchbox", name="Rechercher un vin").fill("France")
    await panel.locator(".face").click()
    drawer = panel.locator("ha-card.drawer")
    await expect(drawer).to_contain_text("29/02/2024")
    await expect(drawer).to_contain_text("Saint-Joseph · Cru")
    await expect(drawer.locator(".taste progress")).to_have_count(4)
    await expect(drawer.locator(".taste")).to_contain_text("Cassis, poivre")
    await expect(drawer.get_by_role("link", name="Fiche technique")).to_have_count(0)
    await check_width(panel)
    await drawer.get_by_role("button", name="Modifier le vin").click()
    reader.result["source_url"] = "https://autre.example/erreur.pdf"
    await complete.click()
    await expect(dialog.locator(".complete-wine")).to_contain_text("Aucun complément")
    assert "source_url" not in reader.calls[-1].structure.schema
    assert SOURCE not in reader.calls[-1].instructions
    await dialog.get_by_role("button", name="Enregistrer").click()
    await expect(dialog).to_have_count(0)
    assert cellar.data["wines"][key] == wine


@pytest.mark.asyncio
async def test_country_and_region(wine_server, page):
    hass, entry, url = wine_server
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("button", name="Ajouter", exact=True).click()
    dialog = panel.locator(".wine-dialog")
    await dialog.get_by_role("textbox", name="Cuvée").fill("Les Garrigues")
    await dialog.get_by_role("textbox", name="Domaine").fill("Maison Exemple")
    await expect(
        dialog.get_by_role("button", name="Compléter avec l’IA")
    ).to_be_disabled()
    for query, country, region, excluded in (
        ("Ital", "Italie IT", "Toscane", "Alsace"),
        ("Fran", "France FR", "Alsace", "Toscane"),
    ):
        await dialog.get_by_role("button", name="Pays").click()
        await page.get_by_role("dialog", name="Pays").get_by_role("textbox").fill(query)
        await page.get_by_role("option", name=country, exact=True).click()
        await dialog.get_by_role("button", name="Région").click()
        picker = page.get_by_role("dialog", name="Région")
        search = picker.get_by_role("textbox")
        await search.fill(region)
        await expect(
            picker.get_by_role("option", name=region, exact=True)
        ).to_be_visible()
        await search.fill(excluded)
        await expect(
            picker.get_by_role("option", name="Ajouter un élément personnalisé")
        ).to_be_visible()
        await expect(
            picker.get_by_role("option", name=excluded, exact=True)
        ).to_have_count(0)
        if query == "Ital":
            await page.keyboard.press("Escape")
    await search.fill("Vallée des Pins")
    await picker.get_by_role("option", name="Ajouter un élément personnalisé").click()
    await expect(
        dialog.get_by_role("button", name="Région Vallée des Pins")
    ).to_be_visible()
    await dialog.get_by_role("button", name="Classement").click()
    await page.get_by_role("option", name="Grand Cru", exact=True).click()
    await expect(dialog.get_by_role("textbox", name="Date d’achat")).to_have_count(0)
    await (
        dialog.locator("ha-dialog-footer")
        .get_by_role("button", name="Ajouter", exact=True)
        .click()
    )
    await expect(dialog).to_have_count(0)
    wine = next(iter(entry.runtime_data.data["wines"].values()))
    assert wine["country"] == "FR" and wine["region"] == "Vallée des Pins"
    assert wine["classification"] == "Grand Cru" and "purchase_date" not in wine
    await panel.locator(".face").click()
    await panel.get_by_role("button", name="Modifier le vin").click()
    await dialog.get_by_role("button", name="Région").click()
    await picker.get_by_role("textbox").fill("Pins")
    await expect(
        picker.get_by_role("option", name="Vallée des Pins", exact=True)
    ).to_be_visible()


@pytest.mark.asyncio
async def test_completion_while_editing(wine_server, reader, page):
    hass, entry, url = wine_server
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("button", name="Ajouter", exact=True).click()
    dialog = panel.locator(".wine-dialog")
    complete = dialog.get_by_role("button", name="Compléter avec l’IA")
    await complete.click()
    await expect(dialog.locator(".complete-wine")).to_contain_text(
        "Indiquez le domaine"
    )
    assert not reader.calls
    name = dialog.get_by_role("textbox", name="Cuvée")
    await name.fill("Premier vin")
    pending = reader.result = asyncio.get_running_loop().create_future()
    await complete.click()
    try:
        await expect(complete).to_be_disabled()
        await name.fill("Second vin")
    finally:
        reader.result = {"producer": "Ancien domaine", "power": 70}
        pending.set_result(None)
    await expect(dialog.locator(".complete-wine")).to_contain_text("Fiche modifiée")
    await expect(dialog.get_by_role("textbox", name="Domaine")).to_have_value("")
    await expect(dialog.locator(".taste")).to_have_count(0)
    reader.result = {
        "producer": "Autre domaine",
        "source_url": SOURCE,
        "power": 50,
        "country": "XX",
        "grapes": "Grenache / Syrah",
    }
    await complete.click()
    await expect(dialog.get_by_role("textbox", name="Domaine")).to_have_value(
        "Autre domaine"
    )
    await expect(dialog.get_by_role("button", name="Pays", exact=True)).to_be_visible()
    await dialog.get_by_role("button", name="À vérifier").click()
    await expect(dialog.locator(".taste")).to_contain_text("50/100")
    grapes = dialog.get_by_role("toolbar", name="Cépages")
    await expect(grapes.get_by_role("button", name="Syrah", exact=True)).to_be_visible()
    await dialog.get_by_role("textbox", name="Domaine").fill("Correction")
    await expect(dialog.get_by_role("link", name="Fiche technique")).to_have_count(0)
    await dialog.get_by_role("button", name="Retirer les suggestions").click()
    await expect(dialog.get_by_role("textbox", name="Source")).to_have_count(0)
    await expect(dialog.locator(".taste")).to_have_count(0)
    await expect(dialog.get_by_role("textbox", name="Domaine")).to_have_value(
        "Correction"
    )
    await expect(name).to_have_value("Second vin")
    await expect(grapes.get_by_role("button", name="Syrah", exact=True)).to_have_count(
        0
    )
    await page.keyboard.press("Escape")
    await expect(dialog).to_have_count(0)
    assert (
        not entry.runtime_data.data["wines"] and not entry.runtime_data.data["history"]
    )


@pytest.mark.asyncio
async def test_scan_blend_without_cuvee(wine_server, reader, page):
    hass, entry, url = wine_server
    reader.result = {
        "producer": "Domaine du Val",
        "color": "Rouge",
        "vintage": "2022",
        "grapes": "Grenache, Syrah",
    }
    panel = await open_panel(page, hass, url)
    dialog = panel.locator(".wine-dialog")
    await panel.get_by_role("button", name="Scanner une étiquette").click()
    await read_photo(panel)
    await expect(dialog.get_by_text("4 champs lus")).to_be_visible()
    await expect(dialog.get_by_role("button", name="Format * 75 cl")).to_be_visible()
    chips = dialog.get_by_role("toolbar", name="Cépages")
    await expect(
        chips.get_by_role("button", name="Grenache", exact=True)
    ).to_be_visible()
    await expect(chips.get_by_role("button", name="Syrah", exact=True)).to_be_visible()
    await dialog.get_by_role("button", name="Ajouter 1 bouteille").click()
    await expect(panel.locator(".scan-receipt")).to_be_visible()
    (wine,) = entry.runtime_data.data["wines"].values()
    assert wine["producer"] == "Domaine du Val" and "wine" not in wine
    assert wine["format"] == 75 and wine["grapes"] == "Grenache, Syrah"
    await panel.get_by_role("button", name="Scanner un autre vin").click()
    await read_photo(panel)
    await expect(
        dialog.get_by_role("button", name="Compléter ce stock")
    ).to_be_visible()
    await expect(dialog.get_by_text("Déjà dans votre cave")).to_have_count(0)
    await page.keyboard.press("Escape")
    assert len(entry.runtime_data.data["history"]) == 1


@pytest.mark.asyncio
async def test_scan_missing_volume(wine_server, reader, page):
    """The suggested 75 cl must not hide a matching magnum or select a bottle."""
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    reader.result = {
        "producer": "Les Vignes",
        "wine": "Le Clos",
        "color": "Rouge",
        "vintage": 2022,
    }
    await change(cellar, "rack", name="Haut")
    (rack,) = cellar.data["racks"]
    for size in (75, 150):
        await change(
            cellar,
            "create",
            rack=rack,
            wine=dict(reader.result, format=size),
            quantity=1,
        )
    panel = await open_panel(page, hass, url)
    await panel.get_by_role("button", name="Scanner une étiquette").click()
    await read_photo(panel)
    dialog = panel.locator(".wine-dialog")
    matches = dialog.locator(".scan-matches")
    await expect(dialog.get_by_text("Déjà dans votre cave")).to_have_count(0)
    await expect(matches).to_contain_text("150 cl")
    await expect(matches).to_contain_text("75 cl")
    await dialog.get_by_role("button", name="Format * 75 cl").click()
    await page.get_by_role("option", name="150 cl", exact=True).click()
    await expect(matches).not_to_contain_text("75 cl")
    await matches.get_by_role("button", name="Compléter ce stock").click()
    await expect(dialog.locator(".scan-known")).to_contain_text("150 cl")
    await dialog.get_by_role("button", name="Ajouter 1 bouteille").click()
    await expect(panel.locator(".scan-receipt")).to_be_visible()
    assert {
        w["format"]: sum(w["stock"].values()) for w in cellar.data["wines"].values()
    } == {75: 1, 150: 2}


@pytest.mark.asyncio
async def test_score_estimate_preserves_existing_values(wine_server, reader, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await change(
        cellar,
        "create",
        wine={"producer": "Domaine du Val", "color": "Rouge", "score_white_meat": 0},
        quantity=1,
    )
    reader.result = {"score_white_meat": 86, "score_red_meat": 92, "score_fish": 10}
    panel = await open_panel(page, hass, url)
    await panel.locator(".face").click()
    await panel.get_by_role("button", name="Modifier le vin").click()
    dialog = panel.locator(".wine-dialog")
    await dialog.get_by_role("button", name="Accords par plat").click()
    white = dialog.get_by_role("spinbutton", name="Viande blanche")
    red = dialog.get_by_role("spinbutton", name="Viande rouge")
    await red.fill("83")
    estimate = dialog.get_by_role("button", name="Estimer avec l’IA")
    await estimate.click()
    await expect(dialog.get_by_role("spinbutton", name="Poisson")).to_have_value("10")
    await expect(white).to_have_value("0")
    await expect(red).to_have_value("83")
    keys = reader.calls[-1].structure.schema
    assert (
        "score_fish" in keys
        and "score_white_meat" not in keys
        and "score_red_meat" not in keys
    )
    await estimate.click()
    await expect(dialog.locator(".score-editor")).to_contain_text("Aucun complément")
    await dialog.get_by_role("button", name="Enregistrer").click()
    await expect(dialog).to_have_count(0)
    (wine,) = cellar.data["wines"].values()
    assert (
        wine["score_white_meat"] == 0
        and wine["score_red_meat"] == 83
        and wine["score_fish"] == 10
    )


@pytest.mark.asyncio
async def test_scan_color_required_for_automatic_match(wine_server, reader, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    base = {
        "producer": "Domaine du Val",
        "wine": "Le Clos",
        "vintage": 2022,
        "format": 75,
    }
    await change(cellar, "create", wine=dict(base, color="Rouge"), quantity=3)
    panel = await open_panel(page, hass, url)
    reader.result = dict(base, color="Blanc")
    dialog = panel.locator(".wine-dialog")
    await panel.get_by_role("button", name="Scanner une étiquette").click()
    await read_photo(panel)
    await expect(dialog.get_by_text("5 champs lus")).to_be_visible()
    await expect(dialog.locator(".scan-matches")).to_be_empty()
    await dialog.get_by_role("button", name="Ajouter 1 bouteille").click()
    await expect(panel.locator(".scan-receipt")).to_be_visible()
    reader.result = base
    await panel.get_by_role("button", name="Scanner un autre vin").click()
    await read_photo(panel)
    await expect(dialog.get_by_text("Déjà dans votre cave")).to_have_count(0)
    await expect(dialog.locator(".scan-matches")).to_contain_text("Rouge")
    await expect(dialog.locator(".scan-matches")).to_contain_text("Blanc")
    await expect(dialog.get_by_role("button", name="Compléter ce stock")).to_have_count(
        2
    )
    await page.keyboard.press("Escape")
    await expect(dialog).to_have_count(0)
    reader.result = dict(base, color="Blanc")
    await panel.get_by_role("button", name="Scanner une étiquette").click()
    await read_photo(panel)
    await expect(dialog.locator(".scan-known")).to_contain_text("Blanc")
    await dialog.get_by_role("button", name="Ajouter 1 bouteille").click()
    await expect(panel.locator(".scan-receipt")).to_be_visible()
    assert {
        w["color"]: sum(w["stock"].values()) for w in cellar.data["wines"].values()
    } == {"Rouge": 3, "Blanc": 2}
