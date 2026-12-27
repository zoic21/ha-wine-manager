"""Portable ZIP exports and nightly backups. Restores replace the entire cellar."""

import asyncio
import json
import logging
from collections import Counter
from datetime import datetime
from io import BytesIO
from tempfile import TemporaryFile
from zipfile import ZIP_DEFLATED, ZIP_STORED, BadZipFile, ZipFile
from zlib import error as ZlibError

import probatio as vol
from aiohttp import web
from homeassistant.components import image_upload
from homeassistant.components.http import KEY_HASS, HomeAssistantView, require_admin
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util
from PIL import Image

from .cellar import (
    COUNT,
    ID,
    NAME,
    TASTING,
    TEXT,
    WINE,
    UnconfirmedWrite,
    check_wine,
    normalized,
    positive_number,
    total,
    valid_inventory,
    whole,
)

_LOGGER = logging.getLogger(__name__)
MAX_ZIP = 512 * 1024**2
MAX_JSON = 32 * 1024**2
MAX_PHOTOS = 10000
MANIFEST = "cave.json"
RACK = vol.Schema(
    {
        vol.Required("name"): NAME,
        vol.Required("capacity"): vol.Any(None, COUNT),
    }
)
# Older cellars can have only a cuvée and the original meat score.
REFERENCE = {
    **{k: v for k, v in WINE.items() if k not in ("producer", "image")},
    vol.Optional("producer"): TEXT,
    vol.Optional("score_meat"): vol.All(whole, vol.Range(min=0, max=100)),
}
BOTTLE = vol.Schema(
    {
        **REFERENCE,
        vol.Required("stock"): {ID: vol.All(whole, vol.Range(min=1))},
        vol.Optional("image"): vol.Match(r"^photos/[0-9a-f]{32}\.(jpg|png)\Z"),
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
    """Check all records before creating any Home Assistant image."""
    if doc.get("format") != "wine_manager" or whole(doc["version"]) != 1:
        raise BackupError(
            "Format non reconnu. Choisissez un ZIP exporté par Wine Manager."
        )
    timestamp(doc["exported_at"])
    wines, racks, history = doc["wines"], doc["racks"], doc["history"]
    if not isinstance(history, list):
        raise TypeError
    names, signatures = set(), set()
    for key, rack in racks.items():
        ID(key)
        name = normalized(RACK(rack)["name"])
        if name in names:
            raise ValueError
        names.add(name)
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


def check_size(size, count):
    if size > MAX_ZIP or count > MAX_PHOTOS:
        raise BackupError(
            "Sauvegarde trop volumineuse (512 Mo ou 10 000 photos maximum)."
        )


def photo_type(raw):
    """Keep the original bytes, including rotation information."""
    if len(raw) > image_upload.MAX_SIZE:
        raise BackupError("Une photo dépasse 10 Mo.")
    try:
        with Image.open(BytesIO(raw), formats=("JPEG", "PNG")) as image:
            if image.width * image.height > 64_000_000:
                raise BackupError("Une photo dépasse 64 mégapixels.")
            image.load()
            return "png" if image.format == "PNG" else "jpg"
    except (OSError, SyntaxError, Image.DecompressionBombError) as err:
        raise BackupError("Une photo est illisible ou incomplète.") from err


def manifest(data):
    """Prepare stock and movements for the same checks in both kinds of backup."""
    return {
        "format": "wine_manager",
        "version": 1,
        "exported_at": dt_util.utcnow().isoformat(),
        "racks": data["racks"],
        "wines": {
            key: {k: v for k, v in wine.items() if k != "image"}
            for key, wine in data["wines"].items()
        },
        "history": [
            {k: v for k, v in move.items() if k not in ("user", "revision")}
            for move in data["history"]
        ],
    }


async def async_nightly_backup(cellar, now):
    """Never create or expire a backup when there are no bottles left."""

    def save():
        validate(manifest(cellar.data), None)
        return cellar.backups.save(now.date().isoformat(), cellar.data)

    async with cellar.lock:
        if cellar.closed or cellar.uncertain or not total(cellar.data):
            return
        try:
            expired = await cellar.hass.async_add_executor_job(save)
            await cellar.discard_labels(expired)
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


def write_archive(stream, data, image_dir):
    """Run in the executor while the stock and label files are stable."""
    doc = manifest(data)
    names = {}
    with ZipFile(stream, "w") as archive:
        for key, original in data["wines"].items():
            if "image" not in original:
                continue
            wine = doc["wines"][key]
            image_id = ID(original["image"])
            if image_id not in names:
                try:
                    raw = (image_dir / image_id / "original").read_bytes()
                    ext = photo_type(raw)
                except OSError as err:
                    name = wine.get("wine") or wine.get("producer")
                    raise BackupError(
                        f"Étiquette introuvable pour « {name} ». Remplacez-la avant l’export."
                    ) from err
                names[image_id] = f"photos/{ID(key)}.{ext}"
                archive.writestr(names[image_id], raw)
                check_size(stream.tell(), len(names))
            wine["image"] = names[image_id]
        validate(doc, None)
        encoded = json.dumps(
            doc, ensure_ascii=False, indent=2, allow_nan=False
        ).encode()
        if len(encoded) > MAX_JSON:
            raise BackupError("Le fichier cave.json dépasse 32 Mo.")
        archive.writestr(MANIFEST, encoded, compress_type=ZIP_DEFLATED)
    check_size(stream.tell(), len(names))
    stream.seek(0)


def read_manifest(archive):
    items = archive.infolist()
    check_size(0, len(items) - 1)
    if MANIFEST not in archive.namelist():
        raise BackupError("Fichier cave.json absent. Choisissez un ZIP Wine Manager.")
    if archive.getinfo(MANIFEST).file_size > MAX_JSON or any(
        item.compress_type not in (ZIP_STORED, ZIP_DEFLATED) or item.flag_bits & 1
        for item in items
    ):
        raise ValueError
    try:
        return json.loads(archive.read(MANIFEST))
    except ValueError as err:
        raise BackupError("Le fichier cave.json est illisible.") from err


def read_archive(archive, revision, capacity):
    """Read only explicitly referenced files, never extract ZIP paths."""
    doc = read_manifest(archive)
    validate(doc, capacity)
    photos = {}
    for key, wine in doc["wines"].items():
        if "image" in wine:
            photos.setdefault(wine.pop("image"), []).append(key)
    names = archive.namelist()
    if len(names) != len(photos) + 1 or set(names) != {MANIFEST, *photos}:
        raise BackupError("Le contenu du ZIP ne correspond pas aux photos de la cave.")
    check_size(sum(archive.getinfo(name).file_size for name in photos), len(photos))
    for name in photos:
        if archive.getinfo(name).file_size > image_upload.MAX_SIZE:
            raise BackupError("Une photo dépasse 10 Mo.")
        if not name.endswith("." + photo_type(archive.read(name))):
            raise ValueError
    # Undo and user IDs belong to the source instance. Never replay a movement.
    for move in doc["history"]:
        move.update(user=None, revision=0)
    data = {k: doc[k] for k in ("wines", "racks", "history")}
    data["revision"] = revision
    return data, photos, describe(data, doc["exported_at"], len(photos))


def describe(data, when, photos):
    return {
        "date": when,
        "wines": len(data["wines"]),
        "racks": len(data["racks"]),
        "bottles": total(data),
        "photos": photos,
        "movements": len(data["history"]),
    }


def export_file(data, image_dir):
    stream = TemporaryFile()  # noqa: SIM115 - aiohttp closes it after streaming
    try:
        write_archive(stream, data, image_dir)
        return stream
    except BaseException:
        stream.close()
        raise


async def receive(request, stream, hass):
    size = 0
    check_size(request.content_length or 0, 0)
    async for chunk in request.content.iter_chunked(262144):
        size += len(chunk)
        check_size(size, 0)
        await hass.async_add_executor_job(stream.write, chunk)


def confirmed(cellar, revision, summary, action):
    cellar.check_revision(revision)
    summary["replace"] = any(cellar.data[k] for k in ("wines", "racks", "history"))
    if action == "preview":
        return False
    if action != ("replace" if summary["replace"] else "restore"):
        raise BackupError("Confirmez le remplacement de la cave.")
    return True


def local_snapshot(cellar, day, revision, image_dir, images):
    data = cellar.backups.read(day)
    if not valid_inventory(data) or not total(data):
        raise BackupError("Sauvegarde vide ou invalide.")
    validate(manifest(data), cellar.entry.options.get("capacity"))
    present, missing = set(), set()
    for wine in data["wines"].values():
        if "image" not in wine:
            continue
        key = ID(wine["image"])
        if key in images and (image_dir / key / "original").is_file():
            present.add(key)
        else:
            missing.add(wine.pop("image"))
    # Neither a stale form nor the undo action from the old timeline can apply.
    data["revision"] = revision
    for move in data["history"]:
        move["revision"] = 0
    summary = describe(data, day, len(present))
    summary["missing"] = len(missing)
    return data, summary


async def restore_nightly(cellar, day, revision, action):
    async with cellar.lock:
        images = cellar.hass.data[image_upload.DOMAIN]
        data, summary = await cellar.hass.async_add_executor_job(
            local_snapshot, cellar, day, revision, images.image_dir, set(images.data)
        )
        if confirmed(cellar, revision, summary, action):
            await cellar.commit_import(data)
        return summary


async def restore(cellar, request, revision, action):
    """Use a private temporary file and upload one original at a time."""
    hass = cellar.hass
    if "day" in request.query:
        return await restore_nightly(cellar, request.query["day"], revision, action)
    capacity = cellar.entry.options.get("capacity")
    with await hass.async_add_executor_job(TemporaryFile) as stream:
        await receive(request, stream, hass)
        with await hass.async_add_executor_job(ZipFile, stream) as archive:
            data, photos, summary = await hass.async_add_executor_job(
                read_archive, archive, revision, capacity
            )
            if not confirmed(cellar, revision, summary, action):
                return summary
            async with cellar.import_batch(data, capacity) as upload:
                for name, keys in photos.items():
                    raw = await hass.async_add_executor_job(archive.read, name)
                    mime = "image/png" if name.endswith(".png") else "image/jpeg"
                    image_id = await upload(BytesIO(raw), mime)
                    for key in keys:
                        data["wines"][key]["image"] = image_id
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
                stream = await hass.async_add_executor_job(
                    export_file, cellar.data, hass.data[image_upload.DOMAIN].image_dir
                )
        except (UnconfirmedWrite, BackupError) as err:
            return self.json_message(str(err), 409)
        except (OSError, KeyError, TypeError, ValueError, vol.Invalid):
            return self.json_message(
                "Export impossible. Vérifiez la cave et le stockage.", 500
            )
        name = f"wine-manager-{dt_util.now():%Y-%m-%d-%H%M%S}.zip"
        return web.Response(
            body=stream,
            content_type="application/zip",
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
            BadZipFile,
            ZlibError,
            KeyError,
            TypeError,
            AttributeError,
            OverflowError,
            RecursionError,
            RuntimeError,
            vol.Invalid,
        ):
            return self.json_message(
                "Sauvegarde invalide. Choisissez une autre date ou un autre ZIP.", 400
            )
        except ValueError as err:
            return self.json_message(str(err) or "Sauvegarde invalide.", 400)
        except OSError:
            return self.json_message(
                "Vérifiez les photos et le stockage disponible.", 500
            )
