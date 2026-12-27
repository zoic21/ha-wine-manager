"""Preview a Wine Tracker stock export, then save the batch in one revision."""

import asyncio
import csv
import json
from contextlib import nullcontext
from io import BytesIO, TextIOWrapper
from zipfile import BadZipFile, ZipFile
from zlib import error as ZlibError

import probatio as vol
from aiohttp.web_request import FileField
from homeassistant.components import image_upload
from homeassistant.components.http import KEY_HASS, HomeAssistantView, require_admin
from multidict import CIMultiDict, CIMultiDictProxy
from PIL import Image, ImageOps

from .cellar import (
    COUNT,
    NAME,
    WINE,
    UnconfirmedWrite,
    apply,
    identity,
    normalized,
    set_rack,
)

MAX_UPLOAD = 100 * 1024**2
MAX_ROWS = 2000
COLORS = {
    "rotwein": "Rouge",
    "rouge": "Rouge",
    "weisswein": "Blanc",
    "blanc": "Blanc",
    "rosé": "Rosé",
    "schaumwein": "Bulles",
    "bulles": "Bulles",
    "orange": "Orange",
}
VALIDATE = vol.Schema(WINE)


def read_rows(stream, archive):
    if archive:
        if (
            len(archive.infolist()) > 5000
            or archive.getinfo("manifest.json").file_size > 65536
        ):
            raise ValueError
        manifest = json.loads(archive.read("manifest.json"))
        if not isinstance(manifest, dict) or manifest.get("schema_version") != 1:
            raise ValueError
        if archive.getinfo("wines.json").file_size > 8 * 1024**2:
            raise ValueError
        rows = json.loads(archive.read("wines.json"))
        if not isinstance(rows, list) or len(rows) != manifest.get("wine_count"):
            raise ValueError
        return rows

    if stream.getbuffer().nbytes > 8 * 1024**2:
        raise ValueError
    csv_file = TextIOWrapper(stream, encoding="utf-8-sig", newline="")
    delimiter = ";" if ";" in csv_file.readline() else ","
    csv_file.seek(0)
    reader = csv.DictReader(csv_file, delimiter=delimiter, strict=True)
    if not {"name", "quantity"}.issubset(reader.fieldnames or ()):
        raise ValueError
    return reader


def decimal(value):
    """Some spreadsheets use decimal commas when saving a French CSV."""
    return float(str(value).replace(",", "."))


def profile(row, prices):
    volume = row.get("bottle_format")
    name = (row.get("name") or "").strip()
    producer = (row.get("producer") or "").strip()
    wine = {
        "producer": producer or name,
        "color": COLORS.get(normalized(row.get("type") or ""), "Autre"),
        "format": round(decimal(volume if volume not in (None, "") else 0.75) * 100, 2),
    }
    for source, field in (
        ("year", "vintage"),
        ("drink_from", "start"),
        ("drink_until", "end"),
    ):
        if row.get(source) not in (0, "0", "", None):
            wine[field] = int(str(row[source]))
    if producer and name:
        wine["wine"] = name
    for field in ("region", "notes"):
        if row.get(field):
            wine[field] = row[field]
    if row.get("grape"):
        wine["grapes"] = row["grape"]
    if rating := decimal(row.get("rating") or 0):
        wine["rating"] = rating
    if prices and row.get("price") not in (None, ""):
        wine["price"] = decimal(row["price"])
    if pairing := food_pairings(row.get("food_pairings")):
        wine["pairing"] = pairing
    return VALIDATE(wine)


def food_pairings(dishes):
    if isinstance(dishes, str) and dishes:
        try:
            dishes = json.loads(dishes)
        except ValueError:
            dishes = None
    if isinstance(dishes, list) and all(isinstance(dish, str) for dish in dishes):
        return ", ".join(dishes)[:500]
    return None


def label(archive, filename):
    """Read only a named image, without extracting any archive paths."""
    if (
        not archive
        or not isinstance(filename, str)
        or "/" in filename
        or "\\" in filename
    ):
        return None
    try:
        info = archive.getinfo("images/" + filename)
        if info.file_size > 12 * 1024**2:
            return None
        with (
            archive.open(info) as source,
            Image.open(source, formats=["JPEG", "PNG", "WEBP"]) as image,
        ):
            if image.width * image.height > 20000000:
                return None
            image.thumbnail((1024, 1024))
            ImageOps.exif_transpose(image, in_place=True)
            data = BytesIO()
            image.convert("RGB").save(data, "JPEG", quality=86)
            data.seek(0)
            return data
    except (
        KeyError,
        OSError,
        ValueError,
        BadZipFile,
        ZlibError,
        Image.DecompressionBombError,
    ):
        return None


def preview_item(data, key):
    """Show the same reference and total that will appear in the cellar."""
    wine = data["wines"][key]
    stock = wine["stock"]
    return {
        "wine": wine.get("wine"),
        "vintage": wine.get("vintage"),
        "producer": wine.get("producer"),
        "color": wine["color"],
        "format": wine["format"],
        "quantity": sum(stock.values()),
        "rack": data["racks"][next(iter(stock))]["name"]
        if len(stock) == 1
        else f"{len(stock)} clayettes",
    }


def known_signatures(data):
    references = list(data["wines"].values())
    references.extend(m["source"] for m in data["history"] if "source" in m)
    signatures = {identity(w) for w in references}
    # Older imports with a single name stored it in the cuvée field.
    for wine in references:
        if not wine.get("producer") and wine.get("wine"):
            signatures.add(identity({**wine, "producer": wine["wine"], "wine": ""}))
    return signatures


def validated_rows(rows, prices, summary):
    for number, row in enumerate(rows, 1):
        if number > MAX_ROWS:
            raise ValueError(f"L’export dépasse {MAX_ROWS:,} lignes.".replace(",", " "))
        try:
            if not isinstance(row, dict) or None in row:
                raise ValueError
            qty = int(str(row["quantity"]))
            if qty == 0:
                summary["empty"] += 1
                continue
            COUNT(qty)
            wine = profile(row, prices)
            name = NAME((row.get("location") or "").strip() or "À ranger")
        except (
            KeyError,
            AttributeError,
            TypeError,
            ValueError,
            vol.Invalid,
        ) as err:
            raise ValueError(
                f"Fiche {number} invalide. Vérifiez les champs de l’export."
            ) from err
        yield number, row, qty, wine, name


def prepare_stock(data, rows, prices, capacity, user_id):
    signatures = known_signatures(data)
    racks = {normalized(r["name"]): k for k, r in data["racks"].items()}
    created, filenames = {}, {}
    summary = {"bottles": 0, "duplicates": 0, "empty": 0, "racks": 0, "name_only": 0}
    for number, row, qty, wine, name in validated_rows(rows, prices, summary):
        signature = identity(wine)
        if signature in signatures and signature not in created:
            summary["duplicates"] += 1
            continue
        place = normalized(name)
        if place not in racks:
            racks[place] = set_rack(data, {"name": name})
            summary["racks"] += 1
        if signature in created:
            change = {"action": "add", "id": created[signature]}
        else:
            if not (row.get("producer") or "").strip():
                summary["name_only"] += 1
            change = {"action": "create", "wine": wine}
        change.update(rack=racks[place], quantity=qty)
        try:
            apply(data, change, capacity, user_id, signatures=signatures)
        except ValueError as err:
            raise ValueError(f"Fiche {number} · {name} · {err}") from err
        move = data["history"][-1]
        move["action"] = "import"
        key = created[signature] = move["wine"]
        signatures.add(signature)
        if row.get("image"):
            filenames.setdefault(key, []).append(row["image"])
        summary["bottles"] += qty

    summary["count"] = len(created)
    summary["sample"] = [preview_item(data, key) for key in list(created.values())[:5]]
    return summary, filenames


def read_labels(archive, filenames):
    photos = {}
    size = 0
    for key, candidates in filenames.items():
        for filename in candidates:
            if image := label(archive, filename):
                size += image.getbuffer().nbytes
                if size > 64 * 1024**2:
                    raise ValueError("Trop d’étiquettes. Importez le CSV sans images.")
                photos[key] = image
                break
    return photos


def build_plan(data, stream, prices, capacity, user_id):
    """Run parsing, label conversion and validation off the event loop."""
    zipped = stream.read(2) == b"PK"
    stream.seek(0)
    with ZipFile(stream) if zipped else nullcontext() as archive:
        try:
            rows = read_rows(stream, archive)
        except (KeyError, ValueError, TypeError) as err:
            raise ValueError(
                "Format Wine Tracker non reconnu. Utilisez le ZIP original ou wines.csv."
            ) from err
        summary, filenames = prepare_stock(data, rows, prices, capacity, user_id)
        photos = read_labels(archive, filenames) if archive else {}
        summary["photos"] = len(photos)
        summary["missing"] = len(filenames) - len(photos) if archive else 0
        return summary, photos


async def save(cellar, data, photos, capacity):
    """Keep uploaded images only if their matching inventory is committed."""
    images = cellar.hass.data[image_upload.DOMAIN]
    uploaded = []
    async with cellar.lock:
        cellar.check_revision(data["revision"])
        if cellar.entry.options.get("capacity") != capacity:
            raise ValueError("La capacité a changé. Relancez l’import.")
        try:
            for key, photo in photos.items():
                file = FileField(
                    "file",
                    cellar.label_name + ".jpg",
                    photo,
                    "image/jpeg",
                    CIMultiDictProxy(CIMultiDict()),
                )
                item = await images.async_create_item({"file": file})
                uploaded.append(item["id"])
                data["wines"][key]["image"] = item["id"]
            await cellar.commit(data)
        finally:
            if cellar.data is not data and not cellar.uncertain:
                for image_id in uploaded:
                    await images.async_delete_item(image_id)


class TrackerView(HomeAssistantView):
    url = "/api/wine_manager/import"
    name = "api:wine_manager:import"

    @require_admin
    async def post(self, request):
        hass = request.app[KEY_HASS]
        entries = hass.config_entries.async_loaded_entries("wine_manager")
        if not entries:
            return self.json_message("Cave indisponible.", 503)
        if (
            request.content_length is not None
            and not 0 < request.content_length <= MAX_UPLOAD
        ):
            return self.json_message("Choisissez un fichier de 100 Mo maximum.", 400)
        cellar = entries[0].runtime_data
        stream = BytesIO()
        async for chunk in request.content.iter_chunked(262144):
            if stream.tell() + len(chunk) > MAX_UPLOAD:
                return self.json_message("Fichier trop volumineux.", 400)
            stream.write(chunk)
        stream.seek(0)
        try:
            data = cellar.draft(int(request.query.get("revision", "-1")))
            capacity = cellar.entry.options.get("capacity")
            summary, photos = await hass.async_add_executor_job(
                build_plan,
                data,
                stream,
                request.query.get("prices") == "1",
                capacity,
                self.context(request).user_id,
            )
            cellar.check_revision(data["revision"])
            if request.query.get("confirm") == "1" and summary["count"]:
                await asyncio.shield(
                    hass.async_create_task(save(cellar, data, photos, capacity))
                )
            return self.json(summary)
        except UnconfirmedWrite as err:
            return self.json_message(str(err), 500)
        except (
            BadZipFile,
            csv.Error,
            UnicodeError,
            KeyError,
            RuntimeError,
            OverflowError,
            ZlibError,
        ):
            return self.json_message(
                "Export illisible. Choisissez le ZIP ou le CSV de Wine Tracker.", 400
            )
        except ValueError as err:
            return self.json_message(str(err) or "Fichier Wine Tracker invalide.", 400)
        except (OSError, vol.Invalid):
            return self.json_message(
                "Impossible d’enregistrer l’import. Vérifiez le stockage.", 500
            )
