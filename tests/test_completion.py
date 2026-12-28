"""Bulk completion against HA's storage, AI Task and admin panel."""

import asyncio

import pytest
from homeassistant.core import Context
from playwright.async_api import expect
from test_cellar import WINE, change, example
from test_panel import check_width, open_panel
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
        await dialog.get_by_role("button", name="Outils de la cave").click()
        await dialog.get_by_role("button", name="Compléter les fiches").click()

    await open_job()
    await expect(dialog.get_by_role("button", name="Lancer")).to_be_disabled()
    empty = dialog.get_by_role("checkbox", name="Compléter aussi les champs vides")
    await empty.press("Space")
    await expect(body).to_contain_text("8 fiches à compléter dont 1 sans stock")
    await expect(body).to_contain_text("automatiquement")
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
    reader.result = {"country": "FR", "power": 86}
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
    await expect(empty).not_to_be_checked()
    await empty.press("Space")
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
        job.start(initial["revision"], initial["token"], Context(), ["missing"])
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
        job.start(status["revision"], status["token"], Context(), ["missing"])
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
        "remark": "Cadeau de Camille",
        "country": "FR",
        "classification": "Cru",
        "region": "Rhône",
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
    status = job.status(["missing"])
    assert status["available"] == 3
    job.start(status["revision"], status["token"], Context(), ["missing"])
    await wait_until(lambda: not job.status()["running"])
    result = job.status()
    assert result["skipped"] == result["failed"] == result["updated"] == 1
    assert len(reader.calls) == 3 and "private details" not in caplog.text
    last = reader.calls[-1]
    assert set(last.structure.schema) == {"aromas"}
    for private in [
        "source_url",
        WINE["notes"],
        full["remark"],
        "price",
        "rating",
        "stock",
    ]:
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
    job.start(status["revision"], status["token"], Context(), ["missing"])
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
    job.start(status["revision"], status["token"], Context(), ["missing"])
    await wait_until(lambda: reader.calls)
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert gate.cancelled() and len(reader.calls) == 1
    assert entry.runtime_data.data == cellar.data
    assert entry.runtime_data.completion.status()["token"] != status["token"]


@pytest.mark.asyncio
@pytest.mark.parametrize("page", [(360, "dark"), (1440, "light")], indirect=True)
async def test_review_drinking_windows(wine_server, reader, page):
    hass, entry, url = wine_server
    cellar = entry.runtime_data
    await example(cellar)
    before = cellar.data
    panel = await open_panel(page, hass, url)
    dialog = panel.locator(".wine-dialog")
    body = dialog.locator(".completion")
    close = dialog.locator("ha-dialog-footer").get_by_role("button", name="Fermer")

    async def open_job():
        await panel.get_by_role("button", name="Réglages").click()
        await dialog.get_by_role("button", name="Outils de la cave").click()
        await dialog.get_by_role("button", name="Compléter les fiches").click()

    await open_job()
    await expect(body.get_by_role("checkbox")).to_have_count(7)
    await expect(body.get_by_role("checkbox", name="Source")).to_have_count(0)
    await expect(body.get_by_role("checkbox", checked=True)).to_have_count(0)
    await body.get_by_role("checkbox", name="Période de dégustation").press("Space")
    await expect(body).to_contain_text("7 fiches à compléter")
    await expect(body).to_contain_text("millésimés")
    assert not reader.calls
    reader.result = {"start": "2032", "end": "2038", "region": "Bordeaux", "price": 7}
    await dialog.get_by_role("button", name="Lancer").click()
    await expect(body).to_contain_text("2025 – 2031 → 2032 – 2038")
    await check_width(panel)
    await close.click()
    await expect(dialog).to_have_count(0)
    await open_job()
    await dialog.get_by_role("button", name="Page suivante").click()
    await expect(body).to_contain_text("Ch. de Lorme")
    assert len(reader.calls) == 7
    assert all(set(task.structure.schema) == {"start", "end"} for task in reader.calls)
    prompt = reader.calls[0].instructions
    assert WINE["producer"] in prompt and "2022" in prompt
    assert "2025" not in prompt and "2031" not in prompt
    assert "score_fish" not in prompt and "carafage" not in prompt
    assert "site officiel du domaine" in prompt and "millésime" in prompt
    assert cellar.data is before and await cellar.store.async_load() == before
    if page.viewport_size["width"] < 600:
        await dialog.get_by_role("button", name="Abandonner").click()
        await expect(dialog.get_by_role("button", name="Lancer")).to_be_disabled()
        assert cellar.data is before
    else:
        await dialog.get_by_role("button", name="Tout appliquer").click()
        await expect(body).to_contain_text("7 fiches enrichies")
        assert cellar.data["revision"] == before["revision"] + 1
        assert cellar.data["history"] == before["history"]
        assert cellar.data == await cellar.store.async_load()
        for wine_id, wine in before["wines"].items():
            expected = (
                {**wine, "start": 2032, "end": 2038} if wine.get("vintage") else wine
            )
            assert cellar.data["wines"][wine_id] == expected
    assert len(reader.calls) == 7
    await check_width(panel)


@pytest.mark.asyncio
async def test_incomplete_windows_and_combined_fields(wine_server, reader):
    from custom_components.wine_manager.cellar import PROFILE, SCORES

    _, entry, _ = wine_server
    cellar = entry.runtime_data
    full = {
        **WINE,
        **dict.fromkeys(SCORES, 0),
        **dict.fromkeys(PROFILE, 60),
        "aromas": "Cassis",
        "country": "FR",
        "classification": "Cru",
        "region": "Rhône",
    }
    cellar.remember_profile("owner", full)
    await change(cellar, "create", quantity=2, wine=full)
    job = cellar.completion
    old = cellar.data
    assert not job.status(["missing"])["available"]
    assert job.status(["period"])["available"] == 1

    async def run(groups, result):
        reader.result = result
        job.start(old["revision"], job.token, Context(), groups)
        await wait_until(lambda: not job.progress["running"])
        assert cellar.data is old
        return job.status()

    await run([], {})
    assert not reader.calls
    for result in [
        {"start": 2027},
        {"end": 2033},
        {"start": "?", "end": "2034"},
        {"start": 2021, "end": 2032},
        {"start": 2032, "end": 2028},
        {"start": 2025, "end": 2031},
        {"start": "", "end": None},
        RuntimeError("unavailable"),
    ]:
        assert "preview" not in await run(["period"], result)

    changed = {
        "service": "14 °C",
        "grapes": "Syrah, Marsanne",
        "power": 0,
        "aromas": "Poivre",
        "score_fish": 65,
        "pairing": "Canard",
    }
    groups = ["service", "grapes", "profile", "pairing", "decant"]
    status = await run(
        groups,
        {
            **changed,
            "decant": "Inconnu",
            "source_url": "https://autre.example/",
            "start": 2028,
            "region": "Autre région",
            "rating": 2,
        },
    )
    task = reader.calls[-1]
    assert set(task.structure.schema) == {
        "service",
        "grapes",
        *PROFILE,
        *SCORES,
        "pairing",
        "decant",
    }
    assert (
        "source_url" not in task.instructions
        and WINE["service"] not in task.instructions
    )
    assert status["preview"][0]["after"] == changed
    assert status["preview"][0]["before"]["score_fish"] == 0
    await job.resolve(status["token"], True)
    assert next(iter(cellar.data["wines"].values())) == {
        **next(iter(old["wines"].values())),
        **changed,
    }


@pytest.mark.asyncio
async def test_stopped_review_never_saves_or_survives_reload(wine_server, reader):
    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    await example(cellar)
    original = cellar.data
    job = cellar.completion
    gate = reader.result = asyncio.Future()
    job.start(original["revision"], job.token, Context(), ["period", "missing"])
    await wait_until(lambda: reader.calls)
    job.stop(job.token)
    reader.result = {"start": 2027, "end": 2032}
    gate.set_result(None)
    await wait_until(lambda: not job.progress["running"])
    status = job.status()
    assert status["stopped"] and len(reader.calls) == 1
    assert status["preview"][0]["after"] == reader.result
    assert cellar.data is original
    assert await hass.config_entries.async_reload(entry.entry_id)
    new = entry.runtime_data
    assert "preview" not in new.completion.status()
    await new.completion.resolve(status["token"], True)
    assert new.data == original


@pytest.mark.asyncio
async def test_combined_review_is_bound_to_the_run_and_original_wines(
    wine_server, reader, monkeypatch
):
    _, entry, _ = wine_server
    cellar = entry.runtime_data
    await change(cellar, "rack", name="Clayette")
    rack = next(iter(cellar.data["racks"]))
    for year in range(2010, 2021):
        await change(
            cellar,
            "create",
            wine={**WINE, "vintage": year, "score_fish": 0},
            quantity=1,
            rack=rack,
        )
    old = cellar.data
    job = cellar.completion
    gate = reader.result = asyncio.Future()
    groups = ["period", "missing"]
    job.start(old["revision"], job.token, Context(), groups)
    await wait_until(lambda: reader.calls)
    running = job.token
    reader.result = {
        "country": "FR",
        "service": "18 °C",
        "start": 2026,
        "end": 2031,
        "score_fish": 85,
    }
    gate.set_result(None)
    await wait_until(lambda: not job.progress["running"])
    assert len(reader.calls) == 11 and cellar.data is old
    status = job.status()
    token = status["token"]
    assert status["preview"][0]["after"] == {
        "country": "FR",
        "start": 2026,
        "end": 2031,
    }
    await job.resolve(running, True)
    job.start(old["revision"], token, Context(), groups)
    assert len(reader.calls) == 11 and job.status() == status
    key = next(iter(old["wines"]))
    await change(cellar, "edit", id=key, wine={**WINE, "vintage": 2010, "end": 2039})
    edited = cellar.data

    async def fail_save(data):
        raise OSError

    with monkeypatch.context() as patch:
        patch.setattr(cellar.store, "async_save", fail_save)
        with pytest.raises(OSError):
            await job.resolve(token, True)
    assert cellar.data is edited and job.status() == status
    await asyncio.gather(*(job.resolve(token, True) for _ in range(2)))
    assert job.status()["skipped"] == 1 and job.status()["updated"] == 10
    assert "preview" not in job.status()
    assert cellar.data["revision"] == edited["revision"] + 1
    assert cellar.data["wines"][key] == edited["wines"][key]
    assert len(reader.calls) == 11


@pytest.mark.asyncio
async def test_missing_fields_never_save_a_window_before_the_vintage(
    wine_server, reader
):
    _, entry, _ = wine_server
    cellar = entry.runtime_data
    await change(
        cellar,
        "create",
        wine={"producer": "Domaine", "vintage": 2023, "color": "Rouge"},
        quantity=1,
    )
    job = cellar.completion
    reader.result = {"start": 2010, "end": 2014, "region": "Bordeaux"}
    job.start(cellar.data["revision"], job.token, Context(), ["missing"])
    await wait_until(lambda: not job.progress["running"])
    (wine,) = cellar.data["wines"].values()
    assert wine["region"] == "Bordeaux"
    assert "start" not in wine and "end" not in wine
