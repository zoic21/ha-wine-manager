"""Wine Manager sidebar panel."""

from hashlib import sha256
from pathlib import Path

import probatio as vol
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.util.hass_dict import HassKey

from .cellar import Cellar, whole
from .scan import ScanView

DOMAIN = "wine_manager"
PANEL = "wine-manager"
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
_PANEL_NAME = HassKey[str](f"{DOMAIN}_panel")


async def async_setup(hass, config):
    """Register one immutable frontend asset per HA instance, including reloads."""
    websocket_api.async_register_command(hass, subscribe)
    websocket_api.async_register_command(hass, write)
    hass.http.register_view(ScanView)
    directory = Path(__file__).parent / "www"
    files = (
        "panel.js",
        "inventory.js",
        "forms.js",
        "scan.js",
        "inventory.css",
        "scan.css",
    )
    name = await hass.async_add_executor_job(panel_name, directory, files)

    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(f"/{DOMAIN}/{name}/{file}", str(directory / file), True)
            for file in files
        ]
    )
    hass.data[_PANEL_NAME] = name
    return True


async def async_setup_entry(hass, entry):
    cellar = Cellar(hass, entry)
    await cellar.load()
    entry.runtime_data = cellar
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
    async with entry.runtime_data.lock:
        entry.runtime_data.closed = True
        frontend.async_remove_panel(hass, PANEL)
    return True


def panel_name(directory, files):
    digest = sha256()
    for file in files:
        digest.update((directory / file).read_bytes())
    return f"{PANEL}-{digest.hexdigest()[:16]}"


def current(hass, connection, msg):
    if entries := hass.config_entries.async_loaded_entries(DOMAIN):
        return entries[0].runtime_data
    connection.send_error(msg["id"], "unavailable", "Cave indisponible.")
    return None


@websocket_api.websocket_command({vol.Required("type"): "wine_manager/subscribe"})
@callback
def subscribe(hass, connection, msg):
    if not (cellar := current(hass, connection, msg)):
        return

    @callback
    def send(snapshot):
        connection.send_event(msg["id"], snapshot)

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(
        hass, cellar.signal, send
    )
    connection.send_result(msg["id"])
    send(cellar.snapshot())


@websocket_api.websocket_command(
    {
        vol.Required("type"): "wine_manager/write",
        vol.Required("revision"): whole,
        vol.Required("change"): dict,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def write(hass, connection, msg):
    if not (cellar := current(hass, connection, msg)):
        return
    try:
        version = await cellar.update(
            msg["revision"], msg["change"], connection.user.id
        )
    except vol.Invalid:
        connection.send_error(
            msg["id"], "invalid", "Vérifiez les champs et la quantité."
        )
    except ValueError as err:
        connection.send_error(msg["id"], "invalid", str(err))
    else:
        connection.send_result(msg["id"], version)
