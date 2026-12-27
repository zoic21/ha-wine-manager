"""Bulk completion against HA's storage, AI Task and admin panel."""

import asyncio

import pytest
from homeassistant.core import Context
from playwright.async_api import expect
from test_cellar import WINE, change, example
from test_panel import check_width, open_panel
from test_scan import SOURCE
from test_scan import reader as reader  # noqa: PLC0414 - share the AI Task fixture.


async def wait_until(predicate):
    async with asyncio.timeout(5):
        while not predicate():
            await asyncio.sleep(0.01)


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(360, "dark"), (1440, "light")], indirect=True)
async def test_complete_all(wine_server, reader, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    key, racks = await example(cellar)
    second = list(cellar.data["wines"])[1]
    await change(cellar, "drink", id=second, rack=racks[0], quantity=3)
    before = cellar.data
    panel = await open_panel(page, hass, url)
    dialog = panel.locator(".wine-dialog")
    close = dialog.locator("ha-dialog-footer").get_by_role("button", name="Fermer")
    body = dialog.locator(".completion")

    async def open_job():
        await panel.get_by_role("button", name="Réglages").click()
        await dialog.get_by_role("button", name="Compléter tous les vins").click()

    await open_job()
    await expect(body).to_contain_text("8 fiches à compléter dont 1 sans stock")
    await check_width(panel)
    assert not reader.calls
    gate = reader.result = asyncio.Future()
    await dialog.get_by_role("button", name="Lancer").click()
    await expect(body.get_by_role("progressbar")).to_be_visible()
    await expect(body).to_contain_text("Les Terrasses")
    await close.click()
    await expect(dialog).to_have_count(0)
    await open_job()
    await expect(body).to_contain_text("0 / 8")
    assert len(reader.calls) == 1
    stop = page.viewport_size["width"] < 600
    if stop:
        await dialog.get_by_role("button", name="Arrêter").click()
        await expect(body).to_contain_text("Arrêt après")
    reader.result = {"country": "FR", "source_url": SOURCE, "power": 86}
    gate.set_result(None)
    n = 1 if stop else 8
    await expect(body).to_contain_text(
        "Traitement arrêté" if stop else "Traitement terminé"
    )
    await expect(body).to_contain_text(f"{n} / 8")
    assert len(reader.calls) == n
    assert cellar.data["history"] == before["history"]
    assert cellar.data["revision"] == before["revision"] + 1
    assert cellar.data["wines"][key] == {**before["wines"][key], **reader.result}
    assert ("country" in cellar.data["wines"][second]) == (not stop)
    await dialog.get_by_role("button", name="Nouvel aperçu").click()
    await expect(body).to_contain_text("8 fiches à compléter")
    await close.click()
    await expect(dialog).to_have_count(0)
    await check_width(panel)
    assert len(reader.calls) == n


@pytest.mark.asyncio
async def test_confirmed_snapshot_and_concurrent_edit(wine_server, reader):
    _, entry, _ = wine_server
    cellar = entry.runtime_data
    key, racks = await example(cellar)
    job = cellar.completion
    initial = job.status()
    await change(cellar, "drink", id=key, rack=racks[1], quantity=1)
    with pytest.raises(ValueError):
        job.start(initial["revision"], initial["token"], Context())
    assert not reader.calls
    review = {"rating": 3.5, "notes": "Mon avis sur la bouteille"}
    await change(
        cellar,
        "taste",
        movement=len(cellar.data["history"]) - 1,
        id=key,
        tasting=review,
    )
    gate = reader.result = asyncio.Future()
    status = job.status()
    for _ in range(2):
        job.start(status["revision"], status["token"], Context())
    await wait_until(lambda: reader.calls)
    await change(cellar, "edit", id=key, wine={**WINE, "region": "Saisie manuelle"})
    job.stop(status["token"])  # Stale stop from a different run.
    reader.result = {"region": "Autre région"}
    gate.set_result(None)
    await wait_until(lambda: not job.status()["running"])
    assert job.status()["updated"] == 7 and job.status()["skipped"] == 1
    assert len(reader.calls) == 8
    assert cellar.data["wines"][key]["region"] == "Saisie manuelle"
    assert cellar.data["history"][-1]["tasting"] == review
    assert cellar.snapshot()["wines"][key]["rating"] == review["rating"]
    assert all(review["notes"] not in task.instructions for task in reader.calls)
    assert cellar.data["wines"][key]["stock"] == {racks[1]: 3, racks[3]: 2}


@pytest.mark.asyncio
async def test_profile_only_failures_and_duplicates(
    wine_server, reader, monkeypatch, caplog
):
    from custom_components.wine_manager.cellar import RATINGS

    _, entry, _ = wine_server
    cellar = entry.runtime_data
    full = {
        **WINE,
        **dict.fromkeys(RATINGS, 0),
        "aromas": "Cassis",
        "country": "FR",
        "classification": "Cru",
        "region": "Rhône",
        "source_url": SOURCE,
    }
    cellar.remember_profile("owner", full)
    cellar.remember_profile("owner", {"aromas": ""})
    await change(cellar, "create", quantity=2, wine=full)
    rack = next(iter(cellar.data["racks"]))
    for wine in [
        {**WINE, "wine": ""},
        {**WINE, "wine": "Échec"},
        {**full, "wine": "Rives", "aromas": ""},
    ]:
        await change(cellar, "create", quantity=2, rack=rack, wine=wine)
    original = cellar.data
    generate = reader._async_generate_data

    async def respond(task, chat_log):
        reader.result = [
            {"wine": WINE["wine"]},
            RuntimeError("private details"),
            {
                "aromas": "Fruits noirs",
                "price": 7,
                "power": 50,
                "score_fish": 65,
                "source_url": "https://autre.example/fiche",
            },
        ][len(reader.calls)]
        return await generate(task, chat_log)

    monkeypatch.setattr(reader, "_async_generate_data", respond)
    job = cellar.completion
    status = job.status()
    assert status["available"] == 3
    job.start(status["revision"], status["token"], Context())
    await wait_until(lambda: not job.status()["running"])
    result = job.status()
    assert result["skipped"] == result["failed"] == result["updated"] == 1
    assert len(reader.calls) == 3 and "private details" not in caplog.text
    last = reader.calls[-1]
    assert set(last.structure.schema) == {"aromas"}
    for private in [SOURCE, WINE["notes"], "price", "rating", "stock"]:
        assert private not in last.instructions
    assert not last.attachments
    wines = list(cellar.data["wines"].values())
    assert wines[:-1] == list(original["wines"].values())[:-1]
    assert wines[-1] == {
        **full,
        "wine": "Rives",
        "aromas": "Fruits noirs",
        "stock": {rack: 2},
    }


@pytest.mark.asyncio
async def test_failed_save_keeps_confirmed_batches(wine_server, reader, monkeypatch):
    _, entry, _ = wine_server
    cellar = entry.runtime_data
    await change(cellar, "rack", name="Clayette")
    rack = next(iter(cellar.data["racks"]))
    for year in range(2010, 2021):
        await change(
            cellar, "create", wine={**WINE, "vintage": year}, quantity=1, rack=rack
        )
    original = cellar.data
    save = cellar.store.async_save

    async def fail_second(data):
        if data["revision"] > original["revision"] + 1:
            raise OSError
        await save(data)

    monkeypatch.setattr(cellar.store, "async_save", fail_second)
    reader.result = {"country": "FR"}
    job = cellar.completion
    status = job.status()
    job.start(status["revision"], status["token"], Context())
    await wait_until(lambda: not job.status()["running"])
    assert job.status()["updated"] == 10 and "stockage" in job.status()["error"]
    assert cellar.data == await cellar.store.async_load()
    assert cellar.data["history"] == original["history"]
    assert [w.get("country") for w in cellar.data["wines"].values()] == ["FR"] * 10 + [
        None
    ]


@pytest.mark.asyncio
async def test_reload_cancels_pending_request(wine_server, reader):
    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    await example(cellar)
    gate = reader.result = asyncio.Future()
    job = cellar.completion
    status = job.status()
    job.start(status["revision"], status["token"], Context())
    await wait_until(lambda: reader.calls)
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert gate.cancelled() and len(reader.calls) == 1
    assert entry.runtime_data.data == cellar.data
    assert entry.runtime_data.completion.status()["token"] != status["token"]
