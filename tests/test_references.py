"""Check the optional Alert Manager contract against a running HA entry."""

import pytest
from homeassistant.components import frontend
from homeassistant.components.ai_task import AITaskEntityFeature
from homeassistant.components.conversation import ConversationEntityFeature

from custom_components.wine_manager.references import REGISTRY


@pytest.mark.asyncio
async def test_edit_reload_and_undo(wine_server):
    hass, entry, _ = wine_server
    entries = hass.config_entries
    original = {
        "temperature": "sensor.old",
        "humidity": "sensor.air",
        "capacity": 42,
        "view": "list",
        "sommelier_agent": "conversation.old",
        "profile_task": "ai_task.text",
        "label_task": "ai_task.label",
    }
    entries.async_update_entry(entry, options=original)
    inventory = entry.runtime_data.data
    provider = hass.data[REGISTRY]["wine_manager"]
    assert {key for (key,) in provider.snapshot()} == original.keys() - {
        "capacity",
        "view",
    }
    hass.states.async_set("sensor.new", "13", {"device_class": "temperature"})
    hass.states.async_set(
        "conversation.control",
        "idle",
        {"supported_features": ConversationEntityFeature.CONTROL},
    )
    hass.states.async_set(
        "ai_task.text",
        "idle",
        {"supported_features": AITaskEntityFeature.GENERATE_DATA},
    )
    for key, target in [
        ("temperature", "ai_task.text"),
        ("humidity", "sensor.new"),
        ("label_task", "ai_task.text"),
        ("sommelier_agent", "conversation.control"),
        ("view", "sensor.new"),
    ]:
        with pytest.raises(ValueError):
            provider.prepare(provider.revision, {(key,): target})
    save = provider.prepare(provider.revision, {("temperature",): "sensor.new"})
    undo = await save()
    assert entry.options == {**original, "temperature": "sensor.new"}
    assert (
        hass.data[frontend.DATA_PANELS]["wine-manager"].config["options"]
        == entry.options
    )
    assert entry.runtime_data.data == inventory
    with pytest.raises(ValueError, match="stale"):
        await save()
    await undo()
    assert entry.options == original
    assert entry.runtime_data.data == inventory
    current = hass.data[REGISTRY]["wine_manager"]
    save = current.prepare(current.revision, {("temperature",): "sensor.new"})
    entries.async_update_entry(entry, options={**original, "capacity": 47})
    with pytest.raises(ValueError, match="stale"):
        await save()
    assert entry.options["capacity"] == 47
    assert await entries.async_unload(entry.entry_id)
    assert "wine_manager" not in hass.data[REGISTRY]


@pytest.mark.asyncio
async def test_restore_options_if_reload_fails(wine_server, monkeypatch):
    hass, entry, _ = wine_server
    hass.config_entries.async_update_entry(
        entry, options={"humidity": "sensor.unknown"}
    )
    hass.states.async_set("sensor.air", "65", {"device_class": "humidity"})
    provider = hass.data[REGISTRY]["wine_manager"]
    save = provider.prepare(provider.revision, {("humidity",): "sensor.air"})
    attempts = []
    real_reload = type(hass.config_entries).async_reload

    async def reload(entries, entry_id):
        attempts.append(entry.options["humidity"])
        return len(attempts) > 1 and await real_reload(entries, entry_id)

    monkeypatch.setattr(type(hass.config_entries), "async_reload", reload)
    with pytest.raises(ValueError, match="replacement_failed"):
        await save()
    assert attempts == ["sensor.air", "sensor.unknown"]
    assert entry.options["humidity"] == "sensor.unknown"
