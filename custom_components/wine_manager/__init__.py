"""Wine Manager sidebar panel."""

import asyncio
from functools import partial
from hashlib import sha256
from pathlib import Path

import probatio as vol
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.core import callback
from homeassistant.generated.countries import COUNTRIES
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import async_track_time_change
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from .backup import BackupView, async_nightly_backup
from .cellar import ID, Cellar, UnconfirmedWrite, whole
from .completion import GROUPS, Completion
from .discussions import MAX_THREADS, MAX_TURNS, Discussions
from .references import REGISTRY, References
from .reports import report
from .scan import PROFILE_INPUT, ScanView, estimate, profile_task, split_producers
from .sommelier import FIELDS, MEAL_PATTERNS, QUESTION, SommelierError, ask

DOMAIN = "wine_manager"
PANEL = "wine-manager"
PLATFORMS = [Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
_PANEL_NAME = HassKey[str](f"{DOMAIN}_panel")


async def async_setup(hass, config):
    """Register one immutable frontend asset per HA instance, including reloads."""
    websocket_api.async_register_command(hass, subscribe)
    websocket_api.async_register_command(hass, write)
    websocket_api.async_register_command(hass, read_report)
    websocket_api.async_register_command(hass, sommelier)
    websocket_api.async_register_command(hass, sommelier_history)
    websocket_api.async_register_command(hass, estimate_scores)
    websocket_api.async_register_command(hass, complete_all)
    websocket_api.async_register_command(hass, identify_producers)
    hass.http.register_view(ScanView)
    hass.http.register_view(BackupView)
    directory = Path(__file__).parent / "www"
    files = (
        "panel.js",
        "editor.js",
        "backup.js",
        "settings.js",
        "sommelier.js",
        "sommelier.css",
        "viande.webp",
        "volaille.webp",
        "poisson.webp",
        "fruits-de-mer.webp",
        "vegetarien.webp",
        "dessert.webp",
        "apero.webp",
        "fromage.webp",
        "inventory.js",
        "detail.js",
        "organize.js",
        "labels.css",
        "estate.woff",
        "cuvee.woff",
        "estates.png",
        "guilloche.svg",
        "seal.svg",
        "forms.js",
        "catalog.js",
        "reports.js",
        "reports.css",
        "scan.js",
        "completion.js",
        "corrections.js",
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
    # Re-register the route before disk I/O. Otherwise HA can redirect an open
    # panel to the dashboard during a reload. Unregister it even if loading fails.
    name = hass.data[_PANEL_NAME]
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL,
        webcomponent_name=name,
        sidebar_title="Wine Manager",
        sidebar_icon="mdi:bottle-wine",
        module_url=f"/{DOMAIN}/{name}/panel.js",
        config={
            "entry_id": entry.entry_id,
            "options": dict(entry.options),
            "countries": sorted(COUNTRIES),
            "meal_patterns": MEAL_PATTERNS,
            "sommelier": {
                "fields": FIELDS,
                "max_threads": MAX_THREADS,
                "max_turns": MAX_TURNS,
            },
        },
        require_admin=False,
        handle_safe_area=True,
    )
    entry.async_on_unload(lambda: frontend.async_remove_panel(hass, PANEL))
    await cellar.load()
    cellar.completion = Completion(cellar)
    cellar.discussions = Discussions(cellar)
    entry.runtime_data = cellar
    entry.async_on_unload(
        async_track_time_change(
            hass, partial(async_nightly_backup, cellar), hour=3, minute=0, second=0
        )
    )
    cellar.publish()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    hass.data.setdefault(REGISTRY, {})[DOMAIN] = References(hass, entry)
    return True


async def async_unload_entry(hass, entry):
    await hass.config_entries.async_unload_platforms_or_raise(entry, PLATFORMS)
    hass.data[REGISTRY].pop(DOMAIN, None)
    cellar = entry.runtime_data
    async with cellar.lock:
        cellar.closed = True
    # A previous save must finish before the next instance reads the history.
    async with cellar.discussions.lock:
        pass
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
@websocket_api.async_response
async def subscribe(hass, connection, msg):
    # A newly opened tab can subscribe while the first snapshot is still loading.
    entries = hass.config_entries.async_entries(DOMAIN)
    if entries and entries[0].setup_lock.locked():
        async with entries[0].setup_lock:
            pass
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
        # A dropped websocket must not interrupt a write or release its lock early.
        version = await asyncio.shield(
            hass.async_create_task(
                cellar.update(msg["revision"], msg["change"], connection.user.id)
            )
        )
    except UnconfirmedWrite as err:
        connection.send_error(msg["id"], "unconfirmed", str(err))
    except OSError:
        connection.send_error(
            msg["id"], "invalid", "Écriture refusée. Vérifiez le stockage."
        )
    except vol.Invalid:
        connection.send_error(
            msg["id"], "invalid", "Vérifiez les champs et la quantité."
        )
    except ValueError as err:
        connection.send_error(msg["id"], "invalid", str(err))
    else:
        connection.send_result(msg["id"], version)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "wine_manager/report",
        vol.Optional("period"): vol.Match(
            r"^(all|current|[0-9]{4}(-(0[1-9]|1[0-2]))?)\Z"
        ),
        vol.Optional("direction", default="all"): vol.In(["all", "in", "out"]),
        vol.Optional("tastings_for"): ID,
        vol.Optional("page", default=0): vol.All(whole, vol.Range(min=0)),
        vol.Optional("size", default=8): vol.All(whole, vol.In([6, 8])),
    }
)
@websocket_api.async_response
async def read_report(hass, connection, msg):
    """Read-only for all cellar users. Keep long histories off the event loop."""
    if not (cellar := current(hass, connection, msg)):
        return
    data = cellar.data
    result = await hass.async_add_executor_job(
        report,
        data,
        dt_util.now(),
        msg.get("period"),
        msg["direction"],
        msg["page"],
        msg["size"],
        msg.get("tastings_for"),
    )
    connection.send_result(msg["id"], {"revision": data["revision"], **result})


@websocket_api.websocket_command(
    {vol.Required("type"): "wine_manager/sommelier_history"}
)
@websocket_api.async_response
async def sommelier_history(hass, connection, msg):
    """Read only the authenticated user's discussions, without contacting the agent."""
    if cellar := current(hass, connection, msg):
        threads = await cellar.discussions.recent(connection.user.id)
        connection.send_result(msg["id"], threads)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "wine_manager/sommelier",
        vol.Optional("thread_id"): ID,
        vol.Optional("retry", default=False): bool,
        vol.Required("questions"): vol.All(
            [QUESTION], vol.Length(min=1, max=MAX_TURNS)
        ),
        vol.Optional("previous", default=list): vol.All([ID], vol.Length(max=3)),
    }
)
@websocket_api.async_response
async def sommelier(hass, connection, msg):
    """Use only the configured agent and the current cellar."""
    if not (cellar := current(hass, connection, msg)):
        return
    try:
        result = await ask(
            cellar,
            connection.user,
            connection.context(msg),
            msg["questions"],
            msg["previous"],
        )
    except SommelierError as err:
        turn = {"error": str(err)}
    else:
        turn = {"choices": result}
    if thread_id := msg.get("thread_id"):
        await cellar.discussions.remember(
            connection.user.id,
            thread_id,
            {"question": msg["questions"][-1], **turn},
            msg["retry"],
        )
    if "error" in turn:
        connection.send_error(msg["id"], "sommelier", turn["error"])
    else:
        connection.send_result(msg["id"], turn["choices"])


@websocket_api.websocket_command(
    {
        vol.Required("type"): "wine_manager/estimate_scores",
        vol.Required("profile"): PROFILE_INPUT,
        vol.Optional("complete", default=False): bool,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def estimate_scores(hass, connection, msg):
    """Suggest meal scores or missing fields without saving a wine."""
    if not (cellar := current(hass, connection, msg)):
        return
    entity = profile_task(cellar.entry.options)
    profile = msg["profile"]
    complete = msg["complete"]
    if not entity or not (
        profile.get("producer") or (complete and profile.get("wine"))
    ):
        connection.send_error(
            msg["id"], "invalid", "Indiquez le domaine et configurez la tâche IA."
        )
        return
    suggestions = await estimate(
        hass, entity, connection.context(msg), profile, complete
    )
    if suggestions is None:
        connection.send_error(
            msg["id"],
            "unavailable",
            "Estimation indisponible. Réessayez ou continuez la saisie.",
        )
        return
    cellar.remember_profile(connection.user.id, suggestions)
    connection.send_result(msg["id"], suggestions)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "wine_manager/complete_all",
        vol.Required("action"): vol.In(["status", "start", "stop", "apply", "discard"]),
        vol.Optional("groups"): vol.All([vol.In(GROUPS)], vol.Length(max=len(GROUPS))),
        vol.Optional("revision"): whole,
        vol.Optional("token"): ID,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def complete_all(hass, connection, msg):
    """Only explicit, current confirmations may trigger paid AI calls."""
    if not (cellar := current(hass, connection, msg)):
        return
    job = cellar.completion
    groups = msg.get("groups", ())
    token = msg.get("token")
    try:
        if msg["action"] == "start":
            job.start(msg.get("revision"), token, connection.context(msg), groups)
        elif msg["action"] == "stop":
            job.stop(token)
        elif msg["action"] in ("apply", "discard"):
            await asyncio.shield(
                hass.async_create_task(job.resolve(token, msg["action"] == "apply"))
            )
    except OSError:
        connection.send_error(
            msg["id"], "invalid", "Écriture refusée. Vérifiez le stockage."
        )
    except (UnconfirmedWrite, ValueError) as err:
        connection.send_error(msg["id"], "invalid", str(err))
    else:
        connection.send_result(msg["id"], job.status(groups))


@websocket_api.websocket_command(
    {
        vol.Required("type"): "wine_manager/identify_producers",
        vol.Required("revision"): whole,
        vol.Required("ids"): vol.All([ID], vol.Length(min=1, max=20)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def identify_producers(hass, connection, msg):
    """Only share the selected names. Return suggestions without saving anything."""
    if not (cellar := current(hass, connection, msg)):
        return
    data = cellar.data
    entity = profile_task(cellar.entry.options)
    if not entity or data["revision"] != msg["revision"]:
        connection.send_error(msg["id"], "invalid", "Rouvrez les corrections.")
        return
    names = {
        key: wine["producer"]
        for key in msg["ids"]
        if (wine := data["wines"].get(key))
        and wine.get("producer")
        and not wine.get("wine")
    }
    try:
        async with asyncio.timeout(60):
            suggestions = await split_producers(
                hass, entity, connection.context(msg), names
            )
    except Exception:  # noqa: BLE001 - AI provider exceptions can contain the names.
        connection.send_error(msg["id"], "unavailable", "Analyse IA indisponible.")
        return
    connection.send_result(msg["id"], suggestions)
