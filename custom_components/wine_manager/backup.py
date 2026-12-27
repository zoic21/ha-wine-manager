"""Portable JSON exports and nightly backups. Restores replace the entire cellar."""

import asyncio
import json
import logging
from collections import Counter
from datetime import datetime

import probatio as vol
from aiohttp import web
from homeassistant.components.http import KEY_HASS, HomeAssistantView, require_admin
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util
from homeassistant.util.json import json_loads_object

from .cellar import (
    CABINETS,
    COUNT,
    ID,
    NAME,
    TASTING,
    TEXT,
    WINE,
    UnconfirmedWrite,
    cabinets,
    check_layout,
    check_wine,
    positive_number,
    total,
    valid_inventory,
    whole,
    without_photos,
)

_LOGGER = logging.getLogger(__name__)
MAX_JSON = 32 * 1024**2
RACK = vol.Schema(
    {
        vol.Required("name"): NAME,
        vol.Required("capacity"): vol.Any(None, COUNT),
    }
)
# Older cellars can have only a cuvée and the original meat score.
REFERENCE = {
    **{k: v for k, v in WINE.items() if k != "producer"},
    vol.Optional("producer"): TEXT,
    vol.Optional("score_meat"): vol.All(whole, vol.Range(min=0, max=100)),
}
BOTTLE = vol.Schema(
    {
        **REFERENCE,
        vol.Required("stock"): {ID: vol.All(whole, vol.Range(min=1))},
    }
)


class BackupError(ValueError):
    """A message safe to display without disclosing file contents."""


def timestamp(value):
    try:
        if datetime.fromisoformat(value).tzinfo is None:
            raise ValueError
    except (ValueError, TypeError) as err:
        raise BackupError("Une date de la sauvegarde est invalide.") from err
    return value


MOVEMENT = vol.Schema(
    {
        vol.Required("date"): timestamp,
        vol.Required("action"): vol.In(("add", "drink", "gift", "import", "move")),
        vol.Required("wine"): ID,
        vol.Required("rack"): ID,
        vol.Optional("destination"): ID,
        vol.Required("delta"): whole,
        vol.Required("created"): bool,
        vol.Optional("price"): positive_number,
        vol.Optional("cancelled_at"): timestamp,
        vol.Optional("source"): REFERENCE,
        vol.Optional("tasting"): TASTING,
    }
)


def check_history(history, stock, wines, racks):
    """Reconcile the log with each location, including empty and cancelled wines."""
    balances = Counter()
    for move in history:
        MOVEMENT(move)
        key, rack, delta = move["wine"], move["rack"], move["delta"]
        COUNT(abs(delta))
        if (delta > 0) != (move["action"] in ("add", "import")):
            raise ValueError
        destination = move.get("destination")
        if move["action"] == "move":
            if destination not in racks or destination == rack or move["created"]:
                raise ValueError
        elif destination is not None:
            raise ValueError
        if "tasting" in move and (move["action"] != "drink" or "cancelled_at" in move):
            raise ValueError
        if "source" in move and "format" not in move["source"]:
            raise ValueError
        if "cancelled_at" in move:
            continue
        if key not in wines or rack not in racks:
            raise ValueError
        balances[key, rack] += delta
        if balances[key, rack] < 0:
            raise ValueError
        if destination:
            balances[key, destination] -= delta
    if balances != stock:
        raise BackupError("Les mouvements ne correspondent pas au stock par clayette.")


def validate(doc, capacity):
    """Check the full inventory and history before export or restore."""
    # Older readers must not silently discard a saved layout.
    version = 2 if "cabinets" in doc else 1
    if doc.get("format") != "wine_manager" or whole(doc["version"]) != version:
        raise BackupError(
            "Format non reconnu. Choisissez un fichier JSON exporté par Wine Manager."
        )
    timestamp(doc["exported_at"])
    wines, racks, history = doc["wines"], doc["racks"], doc["history"]
    if not isinstance(history, list):
        raise TypeError
    signatures = set()
    for key, rack in racks.items():
        ID(key)
        RACK(rack)
    check_layout(racks, CABINETS(cabinets(doc)), legacy=version == 1)
    stock, occupied = Counter(), Counter()
    for key, wine in wines.items():
        ID(key)
        BOTTLE(wine)
        if "format" not in wine or not (wine.get("producer") or wine.get("wine")):
            raise ValueError
        signatures.add(check_wine(wines, key, wine, signatures))
        for rack, count in wine["stock"].items():
            stock[key, rack] = count
            occupied[rack] += count
            limit = racks[rack]["capacity"]
            if limit and occupied[rack] > limit:
                raise BackupError("Une clayette dépasse sa capacité.")
    if capacity and occupied.total() > capacity:
        raise BackupError(
            "Le stock dépasse la capacité de la cave. Vérifiez les réglages."
        )
    check_history(history, stock, wines, racks)


def manifest(data):
    """Prepare stock and movements for the same checks in both kinds of backup."""
    return {
        "format": "wine_manager",
        "version": 2 if "cabinets" in data else 1,
        **({"cabinets": data["cabinets"]} if "cabinets" in data else {}),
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
        validate(manifest(cellar.data), None)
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
        raise BackupError("Le fichier JSON dépasse 32 Mo.")


def export_file(data):
    doc = manifest(data)
    validate(doc, None)
    encoded = json.dumps(doc, ensure_ascii=False, indent=2, allow_nan=False).encode()
    check_size(len(encoded))
    return encoded


def read_export(raw, revision, capacity):
    if raw.startswith(b"PK"):
        raise BackupError(
            "Extrayez cave.json de l’ancien ZIP et choisissez ce fichier."
        )
    try:
        doc = json_loads_object(raw)
    except ValueError as err:
        raise BackupError("Fichier JSON illisible.") from err
    doc = without_photos(doc)
    validate(doc, capacity)
    # Undo and user IDs belong to the source instance. Never replay a movement.
    for move in doc["history"]:
        move.update(user=None, revision=0)
    data = {k: doc[k] for k in ("wines", "racks", "history")}
    if "cabinets" in doc:
        data["cabinets"] = doc["cabinets"]
    data["revision"] = revision
    return data, describe(data, doc["exported_at"])


def describe(data, when):
    return {
        "date": when,
        "wines": len(data["wines"]),
        "racks": len(data["racks"]),
        "cabinets": len(cabinets(data)),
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
    summary["replace"] = any(
        cellar.data.get(k) for k in ("wines", "racks", "history", "cabinets")
    )
    if action == "preview":
        return False
    if action != ("replace" if summary["replace"] else "restore"):
        raise BackupError("Confirmez le remplacement de la cave.")
    return True


def local_snapshot(cellar, day, revision, capacity):
    data = cellar.backups.read(day)
    if not valid_inventory(data) or not total(data):
        raise BackupError("Sauvegarde vide ou invalide.")
    data = without_photos(data)
    validate(manifest(data), capacity)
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
        except (UnconfirmedWrite, BackupError) as err:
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
        except BackupError as err:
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
