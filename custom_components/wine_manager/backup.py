"""Portable JSON exports and nightly backups. Restores replace the entire cellar."""

import asyncio
import logging

import probatio as vol
from aiohttp import web
from homeassistant.components.http import KEY_HASS, HomeAssistantView, require_admin
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.json import json_bytes
from homeassistant.util import dt as dt_util
from homeassistant.util.json import json_loads_object

from .cellar import (
    InventoryError,
    UnconfirmedWrite,
    check_inventory,
    default_layout,
    local_inventory,
    timestamp,
    total,
    whole,
)

_LOGGER = logging.getLogger(__name__)
MAX_JSON = 32 * 1024**2


def validate(doc, capacity):
    """Check the full inventory and history before export or restore."""
    if (
        doc.get("format") != "wine_manager"
        or whole(doc["version"]) != 2
        or "cabinets" not in doc
    ):
        raise InventoryError(
            "Choisissez un export JSON Wine Manager au format 2, avec son plan."
        )
    timestamp(doc["exported_at"])
    return check_inventory(doc, capacity)


def manifest(data):
    """Keep local user identifiers and revisions out of the portable export."""
    return {
        "format": "wine_manager",
        "version": 2,
        "cabinets": data["cabinets"],
        "exported_at": dt_util.utcnow().isoformat(),
        "racks": data["racks"],
        "wines": data["wines"],
        "history": [
            {k: v for k, v in move.items() if k not in ("user", "revision")}
            for move in data["history"]
        ],
    }


async def async_nightly_backup(cellar, now):
    """Never create or expire a backup when there are no bottles left."""

    def save():
        check_inventory(cellar.data, stored=True)
        cellar.backups.save(now.date().isoformat(), cellar.data)

    async with cellar.lock:
        if cellar.closed or cellar.uncertain or not total(cellar.data):
            return
        try:
            await cellar.hass.async_add_executor_job(save)
        except (
            OSError,
            HomeAssistantError,
            ValueError,
            KeyError,
            TypeError,
            vol.Invalid,
        ):
            _LOGGER.error(
                "Échec de la sauvegarde automatique de la cave. Vérifiez le stockage."
            )


def check_size(size):
    if size > MAX_JSON:
        raise InventoryError("Le fichier JSON dépasse 32 Mo.")


def export_file(data):
    doc = validate(manifest(data), None)
    encoded = json_bytes(doc)
    check_size(len(encoded))
    return encoded


def read_export(raw, revision, capacity):
    try:
        doc = json_loads_object(raw)
    except ValueError as err:
        raise InventoryError("Fichier JSON illisible.") from err
    doc = validate(doc, capacity)
    # Undo and user IDs belong to the source instance. Never replay a movement.
    for move in doc["history"]:
        move.update(user=None, revision=0)
    data = {k: doc[k] for k in ("wines", "racks", "cabinets", "history")}
    data["revision"] = revision
    return data, describe(data, doc["exported_at"])


def describe(data, when):
    return {
        "date": when,
        "wines": len(data["wines"]),
        "racks": len(data["racks"]),
        "cabinets": len(data["cabinets"]),
        "bottles": total(data),
        "movements": len(data["history"]),
    }


async def receive(request):
    check_size(request.content_length or 0)
    raw = bytearray()
    async for chunk in request.content.iter_chunked(262144):
        check_size(len(raw) + len(chunk))
        raw.extend(chunk)
    return raw


def confirmed(cellar, revision, summary, action):
    cellar.check_revision(revision)
    summary["replace"] = (
        any(cellar.data[k] for k in ("wines", "racks", "history"))
        or cellar.data["cabinets"] != default_layout()
    )
    if action == "preview":
        return False
    if action != ("replace" if summary["replace"] else "restore"):
        raise InventoryError("Confirmez le remplacement de la cave.")
    return True


def local_snapshot(cellar, day, revision, capacity):
    data = local_inventory(cellar.backups.read(day), capacity)
    if not total(data):
        raise InventoryError("Sauvegarde vide ou invalide.")
    # Neither a stale form nor the undo action from the old timeline can apply.
    data["revision"] = revision
    for move in data["history"]:
        move["revision"] = 0
    return data, describe(data, day)


async def restore(cellar, request, revision, action):
    """Validate both requests and only write the confirmed snapshot."""
    capacity = cellar.entry.options.get("capacity")
    if "day" in request.query:
        data, summary = await cellar.hass.async_add_executor_job(
            local_snapshot, cellar, request.query["day"], revision, capacity
        )
    else:
        raw = await receive(request)
        data, summary = await cellar.hass.async_add_executor_job(
            read_export, raw, revision, capacity
        )
    if confirmed(cellar, revision, summary, action):
        await cellar.commit_import(data, capacity)
    return summary


class BackupView(HomeAssistantView):
    url = "/api/wine_manager/backup"
    name = "api:wine_manager:backup"

    @require_admin
    async def get(self, request):
        hass = request.app[KEY_HASS]
        if not (entries := hass.config_entries.async_loaded_entries("wine_manager")):
            return self.json_message("Cave indisponible.", 503)
        cellar = entries[0].runtime_data
        try:
            if "nightly" in request.query:
                dates = await hass.async_add_executor_job(cellar.backups.dates)
                return self.json(
                    {"dates": dates}, headers={"Cache-Control": "no-store"}
                )
            async with cellar.lock:
                cellar.check_revision(cellar.data["revision"])
                data = cellar.data
            body = await hass.async_add_executor_job(export_file, data)
        except (UnconfirmedWrite, InventoryError) as err:
            return self.json_message(str(err), 409)
        except (OSError, KeyError, TypeError, ValueError, vol.Invalid):
            return self.json_message(
                "Export impossible. Vérifiez la cave et le stockage.", 500
            )
        name = f"wine-manager-{dt_util.now():%Y-%m-%d-%H%M%S}.json"
        return web.Response(
            body=body,
            content_type="application/json",
            headers={
                "Content-Disposition": f'attachment; filename="{name}"',
                "Cache-Control": "no-store",
            },
        )

    @require_admin
    async def post(self, request):
        hass = request.app[KEY_HASS]
        if not (entries := hass.config_entries.async_loaded_entries("wine_manager")):
            return self.json_message("Cave indisponible.", 503)
        cellar = entries[0].runtime_data
        action = request.query.get("action", "preview")
        try:
            revision = int(request.query.get("revision", "-1"))
            cellar.check_revision(revision)
            # Finish or roll back the entire restore even if the browser disconnects.
            result = await asyncio.shield(
                hass.async_create_task(restore(cellar, request, revision, action))
            )
            return self.json(result)
        except UnconfirmedWrite as err:
            return self.json_message(str(err), 500)
        except InventoryError as err:
            return self.json_message(str(err), 400)
        except (
            KeyError,
            TypeError,
            AttributeError,
            OverflowError,
            RecursionError,
            RuntimeError,
            vol.Invalid,
        ):
            return self.json_message(
                "Sauvegarde invalide. Choisissez une autre date ou un autre fichier JSON.",
                400,
            )
        except ValueError as err:
            return self.json_message(str(err) or "Sauvegarde invalide.", 400)
        except OSError:
            return self.json_message("Vérifiez le stockage disponible.", 500)
