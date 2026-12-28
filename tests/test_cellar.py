"""Exercise the stock rules against real HA storage."""

import asyncio
from pathlib import Path
from unicodedata import normalize
from unittest.mock import AsyncMock

import probatio as vol
import pytest
from homeassistant.exceptions import HomeAssistantError

WINE = {
    "wine": "Les Terrasses",
    "producer": "Domaine des Mûriers",
    "vintage": 2022,
    "format": 75,
    "color": "Rouge",
    "area": "Crozes-Hermitage",
    "grapes": "Syrah",
    "start": 2025,
    "end": 2031,
    "rating": 4.5,
    "price": 18,
    "service": "16–18 °C",
    "decant": "30 min",
    "pairing": "Agneau rôti",
    "notes": "Des fruits noirs.",
}


async def change(cellar, action, **kwargs):
    return await cellar.update(
        cellar.data["revision"], {"action": action, **kwargs}, "owner"
    )


async def example(cellar):
    """The eight references and six shelves of the J2 acceptance test."""
    for i, size in enumerate([8, 10, 6, 4, 6, 6], 1):
        await change(cellar, "rack", name=f"Clayette {i}", capacity=size)
    racks = list(cellar.data["racks"])
    await change(cellar, "create", wine=WINE, rack=racks[1], quantity=4)
    key = next(iter(cellar.data["wines"]))
    await change(cellar, "add", id=key, rack=racks[3], quantity=2)
    for name, color, year, area, score, start, end, rack, count in [
        ("Sancerre", "Blanc", 2023, "Val de Loire", 4, 2025, 2029, 1, 3),
        ("L’Estivale", "Rosé", 2025, "Côtes de Provence", 4, 2025, 2026, 1, 4),
        ("Orion", "Rouge", 2020, "Côte-Rôtie", 5, 2030, 2035, 5, 2),
        ("Gamay", "Rouge", 2023, "Morgon", 4, 2025, 2029, 3, 5),
        ("Bellevue", "Bulles", None, "Champagne brut", 4.5, 2024, 2031, 6, 3),
        ("Chablis", "Blanc", 2024, "Bourgogne", 4, 2028, 2034, 2, 6),
        ("Ch. de Lorme", "Rouge", 2018, "Saint-Émilion", 4.5, 2022, 2032, 5, 3),
    ]:
        wine = {
            "producer": "Domaine des Pins",
            "wine": name,
            "color": color,
            "area": area,
            "format": 75,
            "rating": score,
            "start": start,
            "end": end,
        }
        if year:
            wine["vintage"] = year
        await change(cellar, "create", wine=wine, rack=racks[rack - 1], quantity=count)
    return key, racks


@pytest.mark.asyncio
async def test_movements(wine_server):
    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    key, racks = await example(cellar)

    def stock():
        return cellar.data["wines"][key]["stock"]

    assert stock() == {racks[1]: 4, racks[3]: 2}
    request = {"action": "drink", "id": key, "rack": racks[1], "quantity": 1}
    revision = cellar.data["revision"]
    outcomes = await asyncio.gather(
        *(cellar.update(revision, request, "owner") for _ in range(2)),
        return_exceptions=True,
    )
    assert sum(isinstance(x, ValueError) for x in outcomes) == 1
    assert stock() == {racks[1]: 3, racks[3]: 2}
    assert sum(sum(w["stock"].values()) for w in cellar.data["wines"].values()) == 31
    assert [m["delta"] for m in cellar.data["history"] if m["action"] == "drink"] == [
        -1
    ]
    await change(cellar, "undo")
    assert await hass.config_entries.async_reload(entry.entry_id)
    cellar = entry.runtime_data
    assert stock() == {racks[1]: 4, racks[3]: 2}
    assert sum(sum(w["stock"].values()) for w in cellar.data["wines"].values()) == 32
    assert cellar.data["history"][-1]["cancelled_at"]
    with pytest.raises(ValueError):
        await change(cellar, "undo")
    await change(cellar, "drink", id=key, rack=racks[3], quantity=1)
    assert stock() == {racks[1]: 4, racks[3]: 1}
    before = await cellar.store.async_load()
    for action, rack, qty in [
        ("drink", racks[3], 2),
        ("drink", racks[0], 1),
        ("add", racks[1], 1),
        ("add", "0" * 32, 1),
    ]:
        with pytest.raises(ValueError):
            await change(cellar, action, id=key, rack=rack, quantity=qty)
    for qty in (0, -1, False, 1.2):
        with pytest.raises(vol.Invalid):
            await change(cellar, "add", id=key, rack=racks[3], quantity=qty)
    assert cellar.data == before == await cellar.store.async_load()


@pytest.mark.asyncio
async def test_references_and_capacity(wine_server, monkeypatch):
    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=1)
    rack = next(iter(cellar.data["racks"]))
    key = next(iter(cellar.data["wines"]))
    for variant in (
        {"wine": " LES  TERRASSES "},
        {"producer": normalize("NFD", WINE["producer"])},
    ):
        with pytest.raises(ValueError, match="existe déjà"):
            await change(
                cellar, "create", wine={**WINE, **variant}, rack=rack, quantity=1
            )
    with pytest.raises(ValueError, match="existe déjà"):
        await change(cellar, "rack", name="Clayette  1")
    for extra in ({"vintage": 2023}, {"format": 150}):
        await change(cellar, "create", wine={**WINE, **extra}, rack=rack, quantity=1)
    assert len(cellar.data["wines"]) == 3
    with pytest.raises(ValueError):
        await change(cellar, "rack", id=rack, name="Ma clayette", capacity=2)
    await change(cellar, "edit", id=key, wine={**WINE, "price": 12, "rating": 3})
    assert cellar.data["wines"][key]["stock"] == {rack: 1}
    with pytest.raises(vol.Invalid):
        await change(cellar, "gift", id=key, rack=rack, quantity=1)
    await change(cellar, "drink", id=key, rack=rack, quantity=1)
    assert not cellar.data["wines"][key]["stock"]
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"capacity": 1}
    )
    assert result["errors"] == {"capacity": "capacity_below_stock"}
    await hass.config_entries.options.async_configure(flow["flow_id"], {"capacity": 2})
    await hass.async_block_till_done()
    cellar = entry.runtime_data
    with pytest.raises(ValueError):
        await change(cellar, "add", id=key, rack=rack, quantity=1)
    before = await cellar.store.async_load()
    monkeypatch.setattr(cellar.store, "async_save", AsyncMock())
    with pytest.raises(ValueError, match="enregistrer"):
        await change(
            cellar, "drink", id=list(cellar.data["wines"])[1], rack=rack, quantity=1
        )
    assert cellar.data == before


@pytest.mark.asyncio
async def test_failed_undo_preserves_stock_and_history(wine_server, monkeypatch):
    _, entry, _ = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=2)
    key = next(iter(cellar.data["wines"]))
    rack = next(iter(cellar.data["racks"]))
    await change(cellar, "drink", id=key, rack=rack, quantity=1)
    before = await cellar.store.async_load()
    with pytest.raises(ValueError, match="annulé"):
        await cellar.update(before["revision"], {"action": "undo"}, "other")
    assert cellar.data == before == await cellar.store.async_load()
    monkeypatch.setattr(cellar.store, "async_save", AsyncMock())
    with pytest.raises(ValueError, match="enregistrer"):
        await change(cellar, "undo")
    assert cellar.data == before


@pytest.mark.asyncio
@pytest.mark.parametrize("error", [HomeAssistantError, asyncio.CancelledError])
async def test_interrupted_verification(wine_server, monkeypatch, error):
    """A committed drink cannot disappear when the next delivery arrives."""
    from custom_components.wine_manager.cellar import UnconfirmedWrite

    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=6)
    (key,) = cellar.data["wines"]
    (rack,) = cellar.data["racks"]
    with monkeypatch.context() as patch:
        patch.setattr(cellar.store, "async_load", AsyncMock(side_effect=error))
        with pytest.raises(
            asyncio.CancelledError
            if error is asyncio.CancelledError
            else UnconfirmedWrite
        ):
            await change(cellar, "drink", id=key, rack=rack, quantity=1)
    with pytest.raises(UnconfirmedWrite, match="Rechargez"):
        await change(cellar, "add", id=key, rack=rack, quantity=2)
    assert (await cellar.store.async_load())["wines"][key]["stock"] == {rack: 5}
    assert await hass.config_entries.async_reload(entry.entry_id)
    cellar = entry.runtime_data
    await change(cellar, "add", id=key, rack=rack, quantity=2)
    assert cellar.data["wines"][key]["stock"] == {rack: 7}
    assert [m["delta"] for m in cellar.data["history"]] == [6, -1, 2]
    assert await cellar.store.async_load() == cellar.data


@pytest.mark.asyncio
async def test_corrupt_storage_on_upgrade(wine_server):
    """A failed first upgrade and a second reload must both preserve the backup."""
    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=2)
    path = Path(cellar.store.path)
    saved = await hass.async_add_executor_job(path.read_bytes)
    hass.config_entries.async_update_entry(entry, data={})
    await hass.async_add_executor_job(path.write_bytes, saved[:20])
    for _ in range(2):
        assert not await hass.config_entries.async_reload(entry.entry_id)
        assert not hass.config_entries.async_loaded_entries("wine_manager")
        assert not path.exists()
    await hass.async_add_executor_job(path.write_bytes, saved)
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert entry.runtime_data.data == cellar.data
    assert entry.data["initialized"]
    await hass.async_add_executor_job(path.unlink)
    assert not await hass.config_entries.async_reload(entry.entry_id)
    assert not path.exists()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "damage", [{"history": None}, {"wines": {"incomplete": {"stock": {}}}}]
)
async def test_invalid_inventory_is_not_replaced(wine_server, damage):
    hass, entry, _ = wine_server
    store = entry.runtime_data.store
    broken = {"revision": 8, "wines": {}, "racks": {}, "history": [], **damage}
    await store.async_save(broken)
    assert not await hass.config_entries.async_reload(entry.entry_id)
    assert await store.async_load() == broken


@pytest.mark.asyncio
async def test_restart_after_undo(tmp_path, monkeypatch, unused_tcp_port):
    from conftest import run_server

    async with run_server(tmp_path, monkeypatch, unused_tcp_port) as (_, entry, _):
        cellar = entry.runtime_data
        key, racks = await example(cellar)
        await change(cellar, "drink", id=key, rack=racks[1], quantity=1)
        await change(cellar, "undo")
        expected = cellar.data
        original = entry.entry_id

    async with run_server(tmp_path, monkeypatch, unused_tcp_port) as (_, entry, _):
        assert entry.entry_id == original
        assert entry.runtime_data.data == expected
        assert entry.runtime_data.data["wines"][key]["stock"] == {
            racks[1]: 4,
            racks[3]: 2,
        }


@pytest.mark.asyncio
async def test_capacity_during_write(wine_server, monkeypatch):
    """Lowering capacity must take an in-flight delivery into account."""
    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=1)
    key = next(iter(cellar.data["wines"]))
    rack = next(iter(cellar.data["racks"]))
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    save = cellar.store.async_save
    writing = asyncio.Event()
    release = asyncio.Event()

    async def delayed_save(data):
        writing.set()
        await release.wait()
        await save(data)

    monkeypatch.setattr(cellar.store, "async_save", delayed_save)
    delivery = asyncio.create_task(change(cellar, "add", id=key, rack=rack, quantity=1))
    await writing.wait()
    configure = asyncio.create_task(
        hass.config_entries.options.async_configure(flow["flow_id"], {"capacity": 1})
    )
    await asyncio.sleep(0)
    release.set()
    await delivery
    result = await configure
    assert result.get("errors") == {"capacity": "capacity_below_stock"}
    assert "capacity" not in entry.options
    assert cellar.data["wines"][key]["stock"] == {rack: 2}


@pytest.mark.asyncio
async def test_capacity_after_unload(wine_server):
    """An options form can outlive the loaded cellar."""
    hass, entry, _ = wine_server
    await change(entry.runtime_data, "create", wine=WINE, quantity=2)
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    assert await hass.config_entries.async_unload(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"capacity": 1}
    )
    assert result.get("errors") == {"capacity": "capacity_below_stock"}
    assert "capacity" not in entry.options


@pytest.mark.asyncio
async def test_optional_details_and_ai_only_profile(wine_server):
    _, entry, _ = wine_server
    cellar = entry.runtime_data
    for invalid in (
        {"source_url": "https://domaine.example/vin"},
        {"country": "XX"},
        {"country": "France"},
        {"purchase_date": "2025-02-29"},
        {"purchase_date": "20260701"},
        {"classification": "a" * 501},
        {"remark": "a" * 4001},
        {"power": True},
        {"sweetness": -1},
        {"tannins": 101},
        {"acidity": 0.1},
    ):
        with pytest.raises(vol.Invalid):
            await change(cellar, "create", wine={**WINE, **invalid}, quantity=1)
    estimate = {"power": 86, "sweetness": 0, "aromas": "Fruits noirs"}
    wine = dict(WINE, country="fr", purchase_date="2024-02-29", classification="Cru")
    cellar.remember_profile("another_admin", estimate)
    with pytest.raises(ValueError, match="profil gustatif"):
        await change(cellar, "create", wine={**wine, **estimate}, quantity=1)
    assert not cellar.data["wines"]
    cellar.remember_profile("owner", estimate)
    await change(cellar, "create", wine={**wine, **estimate}, quantity=1)
    key = next(iter(cellar.data["wines"]))
    with pytest.raises(ValueError, match="profil gustatif"):
        await change(cellar, "edit", id=key, wine=dict(wine, power=85))
    await change(cellar, "edit", id=key, wine=dict(wine, rating=3.5))
    saved = (await cellar.store.async_load())["wines"][key]
    assert estimate.items() <= saved.items()
    assert saved["purchase_date"] == "2024-02-29" and saved["country"] == "FR"
    assert saved["classification"] == "Cru" and saved["rating"] == 3.5


@pytest.mark.asyncio
async def test_producer_without_cuvee(wine_server):
    _, entry, _ = wine_server
    cellar = entry.runtime_data
    for wine in ({"wine": "Seule"}, {"producer": "  ", "wine": "Seule"}):
        with pytest.raises(vol.Invalid):
            await change(cellar, "create", wine={**wine, "color": "Rouge"}, quantity=1)
    base = {
        "producer": "Domaine du Val",
        "color": "Rouge",
        "area": "Saint-Joseph",
        "vintage": 2021,
    }
    await change(cellar, "create", wine=base, quantity=1)
    key = next(iter(cellar.data["wines"]))
    assert cellar.data["wines"][key]["format"] == 75
    assert "wine" not in cellar.data["wines"][key]
    rack = next(iter(cellar.data["racks"]))
    with pytest.raises(vol.Invalid):
        await change(
            cellar,
            "edit",
            id=key,
            wine={"wine": "Seule", "color": "Blanc", "format": 75},
        )
    with pytest.raises(ValueError, match="existe déjà"):
        await change(
            cellar,
            "create",
            wine={**base, "wine": "  ", "producer": " domaine du Val  ", "format": 75},
            quantity=1,
            rack=rack,
        )
    for variant in (
        {"area": "Condrieu"},
        {"color": "Blanc"},
        {"wine": "Les Roches"},
        {"format": 150},
    ):
        await change(cellar, "create", wine={**base, **variant}, quantity=1, rack=rack)
    assert len(cellar.data["wines"]) == 5


@pytest.mark.asyncio
async def test_named_cuvee_two_colors(wine_server):
    _, entry, _ = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=3)
    (rack,) = cellar.data["racks"]
    await change(
        cellar, "create", wine=dict(WINE, color="Blanc"), rack=rack, quantity=2
    )
    red, white = cellar.data["wines"]
    with pytest.raises(ValueError, match="existe déjà"):
        await change(cellar, "edit", id=white, wine=WINE)
    assert cellar.data["wines"][red]["stock"] == {rack: 3}
    assert cellar.data["wines"][white]["stock"] == {rack: 2}
    assert cellar.data["wines"][white]["color"] == "Blanc"


@pytest.mark.asyncio
async def test_transfer_is_one_reversible_movement(wine_server):
    from homeassistant.util import dt as dt_util

    from custom_components.wine_manager.backup import manifest, validate
    from custom_components.wine_manager.reports import report

    hass, entry, _ = wine_server
    key, racks = await example(entry.runtime_data)
    hass.config_entries.async_update_entry(entry, options={"capacity": 32})
    await hass.async_block_till_done()
    cellar = entry.runtime_data
    before = await cellar.store.async_load()
    now = dt_util.now()
    for target, n in [(racks[3], 1), (racks[1], 3), (racks[5], 3), ("0" * 32, 1)]:
        with pytest.raises(ValueError):
            await change(
                cellar, "move", id=key, rack=racks[3], destination=target, quantity=n
            )
    assert cellar.data == before == await cellar.store.async_load()
    request = {
        "action": "move",
        "id": key,
        "rack": racks[1],
        "destination": racks[3],
        "quantity": 2,
    }
    await cellar.update(before["revision"], request, "owner")
    with pytest.raises(ValueError, match="changé"):
        await cellar.update(before["revision"], request, "owner")
    assert cellar.data["wines"][key]["stock"] == {racks[1]: 2, racks[3]: 4}
    assert len(cellar.data["history"]) == len(before["history"]) + 1
    assert report(cellar.data, now) == report(before, now)
    for direction in ("in", "out"):
        assert report(cellar.data, now, "all", direction) == report(
            before, now, "all", direction
        )
    item = report(cellar.data, now, "all")["items"][0]
    assert item["action"] == "move" and item["destination"] == racks[3]
    assert item["rack"] == racks[1] and item["delta"] == -2
    doc = manifest(cellar.data)
    validate(doc, 32)
    for target in [racks[1], racks[5], "0" * 32]:
        doc["history"][-1]["destination"] = target
        with pytest.raises(ValueError):
            validate(doc, 32)
    assert await hass.config_entries.async_reload(entry.entry_id)
    cellar = entry.runtime_data
    await change(cellar, "undo")
    assert cellar.data["wines"] == before["wines"]
    assert report(cellar.data, now, "all") == report(before, now, "all")
    validate(manifest(cellar.data), 32)


@pytest.mark.asyncio
async def test_tastings_follow_the_opening(wine_server):
    from homeassistant.util import dt as dt_util

    from custom_components.wine_manager.cellar import valid_inventory
    from custom_components.wine_manager.reports import report

    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    await change(
        cellar, "create", wine=dict(WINE, purchase_date="2020-02-29"), quantity=3
    )
    (key,) = cellar.data["wines"]
    (rack,) = cellar.data["racks"]
    await change(cellar, "create", wine=dict(WINE, vintage=2019), rack=rack, quantity=1)
    other = list(cellar.data["wines"])[1]
    await change(cellar, "drink", id=key, rack=rack, quantity=1)
    await change(cellar, "undo")
    for n in (1, 2):
        await change(cellar, "drink", id=key, rack=rack, quantity=n)

    async def rate(index, score, wid=key):
        return await change(
            cellar,
            "taste",
            movement=index,
            id=wid,
            tasting={"rating": score, "notes": "  Excellent  "},
        )

    stale = cellar.data["revision"]
    for index in (0, 2, 5):
        with pytest.raises(ValueError):
            await rate(index, 4)
    with pytest.raises(ValueError):
        await rate(3, 4, other)
    for score in (-1, 5.1, True):
        with pytest.raises(vol.Invalid):
            await rate(3, score)
    assert cellar.data["revision"] == stale
    previous = cellar.data
    await rate(4, 4)
    assert "tasting" not in previous["history"][4]
    with pytest.raises(ValueError, match="changé"):
        await cellar.update(
            stale,
            {"action": "taste", "movement": 4, "id": key, "tasting": {"rating": 1}},
            "owner",
        )
    await rate(3, 2)
    assert cellar.snapshot()["wines"][key]["rating"] == 3
    await rate(3, 5)
    assert len(cellar.data["history"]) == 5
    await change(
        cellar, "edit", id=key, wine={"color": "Rouge", "producer": "Autre domaine"}
    )
    assert await hass.config_entries.async_reload(entry.entry_id)
    cellar = entry.runtime_data
    w = cellar.snapshot()["wines"][key]
    assert not w["stock"] and w["tasting_count"] == 2
    assert w["legacy_rating"] == WINE["rating"] and w["notes"] == WINE["notes"]
    assert w["purchase_date"] == "2020-02-29"
    assert w["rating"] == 4.5
    page = report(cellar.data, dt_util.now(), "all", direction="out")
    assert [m["movement"] for m in page["items"]] == [4, 3]
    assert page["items"][1]["tasting"] == {"rating": 5, "notes": "Excellent"}
    assert page["items"][0]["tasting"]["rating"] == 4
    assert report(cellar.data, dt_util.now(), "all", tastings_for=other)["total"] == 0
    older = report(cellar.data, dt_util.now(), "all", page=1, size=1, tastings_for=key)
    assert older["total"] == 2 and older["items"] == [page["items"][1]]
    for invalid in (None, {}, {"rating": "5"}, {"rating": 6}, {"rating": True}):
        bad_move = dict(cellar.data["history"][-1], tasting=invalid)
        assert not valid_inventory(dict(cellar.data, history=[bad_move]))


@pytest.mark.asyncio
async def test_legacy_rating_is_optional_and_independent(wine_server):
    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=dict(WINE, remark="Cadeau"), quantity=3)
    (key,) = cellar.data["wines"]
    before = cellar.data
    for bad in (-1, 5.1, True, "5"):
        with pytest.raises(vol.Invalid):
            await change(cellar, "legacy_comment", id=key, notes="", rating=bad)
    assert cellar.data == before

    await change(cellar, "legacy_comment", id=key, notes="  Cerise  ", rating=0)
    await change(cellar, "legacy_comment", id=key, notes="")
    wine = cellar.data["wines"][key]
    assert wine["rating"] == 0 and "notes" not in wine
    await change(cellar, "legacy_comment", id=key, notes="  Cerise  ", rating=None)
    assert await hass.config_entries.async_reload(entry.entry_id)
    cellar = entry.runtime_data
    expected = dict(before["wines"][key], notes="Cerise")
    del expected["rating"]
    assert cellar.snapshot()["wines"][key] == expected
    assert cellar.data["history"] == before["history"]
    assert before["wines"][key]["rating"] == WINE["rating"]


@pytest.mark.asyncio
async def test_comment_without_a_rating(wine_server):
    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    wine = {"producer": "Les Roches", "color": "Blanc", "notes": "Citron"}
    await change(cellar, "create", wine=wine, quantity=1)
    (key,) = cellar.data["wines"]
    revision = cellar.data["revision"]
    with pytest.raises(vol.Invalid):
        await change(cellar, "legacy_comment", id=key, notes="x" * 4001)
    assert cellar.data["revision"] == revision
    await change(cellar, "legacy_comment", id=key, notes="   ")
    assert await hass.config_entries.async_reload(entry.entry_id)
    cellar = entry.runtime_data
    saved = cellar.snapshot()["wines"][key]
    assert "notes" not in saved and "rating" not in saved
    with pytest.raises(ValueError, match="introuvable"):
        await change(cellar, "legacy_comment", id=key, notes="Citron")


@pytest.mark.asyncio
async def test_reload_refuses_inconsistent_stock_without_overwriting_it(wine_server):
    """A readable JSON file can still be unusable for the next stock movement."""
    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=2)
    original = cellar.data
    (key,) = original["wines"]
    (rack,) = original["racks"]
    for damage in (
        {"wines": {key: dict(original["wines"][key], stock={rack: 3})}},
        {"racks": {rack: {"name": "Clayette 1"}}},
        {"history": [dict(original["history"][0], date="hier")]},
        {"history": [dict(original["history"][0], wine="f" * 32)]},
        {"history": []},
    ):
        broken = {**original, **damage}
        await cellar.store.async_save(broken)
        assert not await hass.config_entries.async_reload(entry.entry_id)
        assert await cellar.store.async_load() == broken
    await cellar.store.async_save(original)
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert entry.runtime_data.data == original


@pytest.mark.asyncio
async def test_bad_creation_flag_cannot_erase_previous_stock(wine_server):
    """A restock can never remove the previous bottles on undo."""
    _, entry, _ = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=2)
    (key,) = cellar.data["wines"]
    (rack,) = cellar.data["racks"]
    await change(cellar, "add", id=key, rack=rack, quantity=1)
    previous = cellar.data
    previous["history"][-1]["created"] = True
    await cellar.store.async_save(previous)
    with pytest.raises(ValueError, match="annulé"):
        await change(cellar, "undo")
    assert cellar.data is previous
    assert (await cellar.store.async_load())["wines"][key]["stock"] == {rack: 3}


@pytest.mark.asyncio
@pytest.mark.parametrize("restock", [False, True])
async def test_undo_preserves_tasted_wine(wine_server, restock):
    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=1)
    (key,) = cellar.data["wines"]
    (rack,) = cellar.data["racks"]
    await change(cellar, "drink", id=key, rack=rack, quantity=1)
    await change(cellar, "taste", id=key, movement=1, tasting={"rating": 4})
    if restock:
        await change(cellar, "add", id=key, rack=rack, quantity=1)
    damaged = await cellar.store.async_load()
    if restock:
        damaged["history"][-1]["created"] = True
    else:
        damaged["history"][-1]["revision"] = damaged["revision"]
    await cellar.store.async_save(damaged)
    assert await hass.config_entries.async_reload(entry.entry_id)
    cellar = entry.runtime_data
    with pytest.raises(ValueError, match="annulé"):
        await change(cellar, "undo")
    assert cellar.data == damaged == await cellar.store.async_load()
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert entry.runtime_data.data == damaged
    assert entry.runtime_data.snapshot()["wines"][key]["rating"] == 4


@pytest.mark.asyncio
async def test_capacity_after_unconfirmed_delivery(wine_server, monkeypatch):
    from custom_components.wine_manager.cellar import UnconfirmedWrite

    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    await change(cellar, "create", wine=WINE, quantity=1)
    (key,) = cellar.data["wines"]
    (rack,) = cellar.data["racks"]
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    with monkeypatch.context() as patch:
        patch.setattr(cellar.store, "async_load", AsyncMock(side_effect=OSError))
        with pytest.raises(UnconfirmedWrite):
            await change(cellar, "add", id=key, rack=rack, quantity=10)
    result = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"capacity": 2}
    )
    assert result["errors"] == {"capacity": "stock_unconfirmed"}
    assert "capacity" not in entry.options
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert entry.runtime_data.counts["total"] == 11
