"""Bottle counts and device registration in a real Home Assistant instance."""

from datetime import datetime

import pytest
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from test_cellar import change

from custom_components.wine_manager import sensor

ENTITIES = (
    "sensor.wine_manager_bouteilles_en_cave",
    "sensor.wine_manager_bouteilles_prioritaires",
    "sensor.wine_manager_bouteilles_a_deguster",
    "sensor.wine_manager_bouteilles_a_garder",
)


def counts(hass):
    return tuple(int(hass.states.get(entity_id).state) for entity_id in ENTITIES)


@pytest.mark.asyncio
async def test_cellar_device_and_counts(wine_server, backup_client):
    hass, entry, _ = wine_server
    cellar = entry.runtime_data
    devices = dr.async_get(hass)
    entities = er.async_get(hass)
    (device,) = dr.async_entries_for_config_entry(devices, entry.entry_id)
    assert (
        device.name == "Wine Manager"
        and device.entry_type == dr.DeviceEntryType.SERVICE
    )
    registered = er.async_entries_for_config_entry(entities, entry.entry_id)
    assert {entity.entity_id for entity in registered} == set(ENTITIES)
    assert {entity.device_id for entity in registered} == {device.id}
    for entity_id in ENTITIES:
        assert hass.states.get(entity_id).attributes["state_class"] == "measurement"
    assert counts(hass) == (0, 0, 0, 0)

    await change(cellar, "rack", name="Première")
    await change(cellar, "rack", name="Seconde")
    first, second = cellar.data["racks"]
    year = dt_util.now().year
    for name, quantity, window in [
        ("A", 4, {"end": year}),
        ("B", 20, {"start": year}),
        ("C", 8, {"start": year + 1}),
        ("D", 3, {}),
    ]:
        wine = {"producer": name, "color": "Rouge", **window}
        await change(cellar, "create", wine=wine, quantity=quantity, rack=first)
    assert counts(hass) == (35, 4, 20, 8)
    key = next(iter(cellar.data["wines"]))
    await change(cellar, "move", id=key, rack=first, destination=second, quantity=2)
    assert counts(hass) == (35, 4, 20, 8)
    with pytest.raises(ValueError):
        await change(cellar, "drink", id=key, rack=second, quantity=3)
    assert counts(hass) == (35, 4, 20, 8)
    await change(cellar, "drink", id=key, rack=second, quantity=2)
    assert counts(hass) == (33, 2, 20, 8)
    await change(cellar, "undo")
    assert counts(hass) == (35, 4, 20, 8)

    session, endpoint = backup_client
    raw = await (await session.get(endpoint)).read()
    edited = {"producer": "A", "color": "Rouge", "end": year + 1}
    await change(cellar, "edit", id=key, wine=edited)
    assert counts(hass) == (35, 0, 24, 8)
    url = f"{endpoint}?revision={cellar.data['revision']}&action=replace"
    assert (await session.post(url, data=raw)).status == 200
    assert counts(hass) == (35, 4, 20, 8)
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert counts(hass) == (35, 4, 20, 8)
    assert len(er.async_entries_for_config_entry(entities, entry.entry_id)) == 4
    (reloaded,) = dr.async_entries_for_config_entry(devices, entry.entry_id)
    assert reloaded.id == device.id


@pytest.mark.asyncio
async def test_new_year_without_stock_changes(wine_server, monkeypatch):
    hass, entry, _ = wine_server
    callbacks = []

    def schedule(instance, action, **when):
        assert instance is hass and when == {"hour": 0, "minute": 0, "second": 0}
        callbacks.append(action)
        return lambda: callbacks.remove(action)

    monkeypatch.setattr(sensor, "async_track_time_change", schedule)
    for _ in range(2):
        assert await hass.config_entries.async_reload(entry.entry_id)
        assert len(callbacks) == 1
    cellar = entry.runtime_data
    now = dt_util.now()
    wine = {
        "producer": "A",
        "color": "Blanc",
        "start": now.year + 1,
        "end": now.year + 2,
    }
    await change(cellar, "create", wine=wine, quantity=6)
    assert counts(hass) == (6, 0, 0, 6)
    for offset, expected in [(1, (6, 0, 6, 0)), (2, (6, 6, 0, 0))]:
        january = datetime(now.year + offset, 1, 1, tzinfo=now.tzinfo)
        callbacks[0](january)
        assert cellar.snapshot()["year"] == january.year
        assert "year" not in cellar.data
        assert counts(hass) == expected
    assert cellar.data["revision"] == 1
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert not callbacks
