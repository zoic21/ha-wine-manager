"""Wine Manager sidebar panel."""

from hashlib import sha256
from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.helpers import config_validation as cv
from homeassistant.util.hass_dict import HassKey

DOMAIN = "wine_manager"
PANEL = "wine-manager"
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
_PANEL_NAME = HassKey[str](f"{DOMAIN}_panel")


async def async_setup(hass, config):
    """Register one immutable frontend asset per HA instance, including reloads."""
    script = Path(__file__).parent / "www" / "panel.js"
    content = await hass.async_add_executor_job(script.read_bytes)
    name = f"{PANEL}-{sha256(content).hexdigest()[:16]}"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(f"/{DOMAIN}/{name}/panel.js", str(script), True)]
    )
    hass.data[_PANEL_NAME] = name
    return True


async def async_setup_entry(hass, entry):
    name = hass.data[_PANEL_NAME]
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL,
        webcomponent_name=name,
        sidebar_title="Wine Manager",
        sidebar_icon="mdi:bottle-wine",
        module_url=f"/{DOMAIN}/{name}/panel.js",
        config={"entry_id": entry.entry_id, "options": dict(entry.options)},
        require_admin=False,
        handle_safe_area=True,
    )
    return True


async def async_unload_entry(hass, entry):
    frontend.async_remove_panel(hass, PANEL)
    return True
