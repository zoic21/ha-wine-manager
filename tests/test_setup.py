"""Installation, settings and reloading a local cellar."""

import pytest
from homeassistant.components import frontend
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState


@pytest.mark.asyncio
async def test_setup(wine_server):
    hass, entry, _ = wine_server
    panels = hass.data[frontend.DATA_PANELS]
    assert entry.state == ConfigEntryState.LOADED
    assert panels["wine-manager"].config["entry_id"] == entry.entry_id
    duplicate = await hass.config_entries.flow.async_init(
        "wine_manager", context={"source": SOURCE_USER}
    )
    assert duplicate["reason"] == "single_instance_allowed"

    # No Configure button on the integration card. The panel still uses
    # the standard HA admin flow for validation, persistence and reload.
    assert not entry.supports_options
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    options = {"view": "list", "capacity": 4.5, "show_conditions": False}
    step = await hass.config_entries.options.async_configure(flow["flow_id"], options)
    assert step["errors"] == {"capacity": "invalid_capacity"}
    assert not entry.options
    options["capacity"] = 48
    await hass.config_entries.options.async_configure(flow["flow_id"], options)
    await hass.async_block_till_done()
    options = {**options, "label_style": "engraving"}
    for _ in range(2):
        assert await hass.config_entries.async_reload(entry.entry_id)
        assert panels["wine-manager"].config["options"] == options
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert "wine-manager" not in panels
    assert await hass.config_entries.async_setup(entry.entry_id)
    assert panels["wine-manager"].config["options"] == options
