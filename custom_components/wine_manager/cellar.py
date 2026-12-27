"""One local, versioned snapshot for inventory and its movements."""

import asyncio
import logging
from collections import deque
from contextlib import asynccontextmanager
from datetime import date
from operator import eq
from pathlib import Path
from unicodedata import normalize
from urllib.parse import urlsplit
from uuid import uuid4

import probatio as vol
from aiohttp.web_request import FileField
from homeassistant.components import image_upload
from homeassistant.exceptions import ConfigEntryError, HomeAssistantError
from homeassistant.generated.countries import COUNTRIES
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from multidict import CIMultiDict, CIMultiDictProxy

from .nightly import NightlyBackups

_LOGGER = logging.getLogger(__name__)


class UnconfirmedWrite(HomeAssistantError):
    """The last inventory may be on disk. Never retry against our old snapshot."""

    def __init__(self):
        super().__init__(
            "Enregistrement non vérifié. Rechargez l’intégration Wine Manager "
            "et contrôlez le stock avant de réessayer."
        )


def has_storage(path):
    """Before the first upgrade, even a quarantined file indicates an existing cellar."""
    return path.exists() or any(path.parent.glob(path.name + ".corrupt.*"))


def valid_tasting(move, wines):
    """Only active openings with a known wine can carry a review."""
    if move["action"] != "drink" or "cancelled_at" in move:
        return False
    if not isinstance(move["wine"], str) or move["wine"] not in wines:
        return False
    try:
        TASTING(move["tasting"])
    except vol.Invalid:
        return False
    return True


def valid_inventory(data):
    """Check the stored structure without imposing today's form fields on older wines."""
    if not isinstance(data, dict):
        return False
    revision = data.get("revision")
    wines, racks, history = data.get("wines"), data.get("racks"), data.get("history")
    return (
        type(revision) is int
        and revision >= 0
        and isinstance(wines, dict)
        and isinstance(racks, dict)
        and isinstance(history, list)
        and all(
            isinstance(r, dict) and isinstance(r.get("name"), str)
            for r in racks.values()
        )
        and all(
            isinstance(w, dict)
            and isinstance(w.get("color"), str)
            and type(w.get("format")) in (int, float)
            and isinstance(w.get("stock"), dict)
            and all(
                k in racks and type(n) is int and n > 0 for k, n in w["stock"].items()
            )
            for w in wines.values()
        )
        and all(
            isinstance(m, dict)
            and {"wine", "rack", "action", "revision", "user", "created"} <= m.keys()
            and isinstance(m.get("date"), str)
            and type(m.get("delta")) is int
            and ("tasting" not in m or valid_tasting(m, wines))
            for m in history
        )
    )


ID = vol.Match(r"^[0-9a-f]{32}\Z")
NAME = vol.All(str, str.strip, vol.Length(min=1, max=160))
TEXT = vol.All(str, str.strip, vol.Length(max=500))


def whole(value):
    if type(value) is not int:
        raise vol.Invalid("Entier attendu")
    return value


COUNT = vol.All(whole, vol.Range(min=1, max=100000))
YEAR = vol.All(whole, vol.Range(min=1000, max=9999))


def positive_number(value):
    if type(value) not in (int, float) or not 0 <= value <= 1_000_000:
        raise vol.Invalid("Nombre incorrect")
    return value


def source_url(value):
    """Keep a public web link as data. Home Assistant never fetches it."""
    try:
        url = urlsplit(cv.url(value))
    except ValueError as err:
        raise vol.Invalid("Lien de source invalide") from err
    host = url.hostname or ""
    if (
        url.username is not None
        or "." not in host
        or "%" in host
        or host.endswith((".", ".local", ".localhost"))
        or host.rsplit(".", 1)[-1].isdigit()
        or "\\" in value
        or any(c.isspace() for c in value)
    ):
        raise vol.Invalid("Lien de source invalide")
    return value


SCORES = {
    "score_red_meat": "viande rouge (bœuf, agneau)",
    "score_white_meat": "viande blanche (volaille, veau, porc)",
    "score_fish": "poisson",
    "score_seafood": "fruits de mer",
    "score_vegetarian": "plat végétarien",
    "score_apero": "apéritif",
    "score_cheese": "fromage",
    "score_dessert": "dessert",
}
TASTE = ("power", "tannins", "acidity", "sweetness")
RATINGS = (*SCORES, *TASTE)
PROFILE = (*TASTE, "aromas")
RATING = vol.All(positive_number, vol.Range(max=5))
NOTES = vol.All(str, str.strip, vol.Length(max=4000))
TASTING = vol.Schema({vol.Required("rating"): RATING, vol.Optional("notes"): NOTES})
WINE = {
    **{vol.Optional(key): vol.All(whole, vol.Range(min=0, max=100)) for key in RATINGS},
    vol.Optional("country"): vol.All(str, str.strip, str.upper, vol.In(COUNTRIES)),
    vol.Optional("purchase_date"): vol.All(
        str, vol.Match(r"^\d{4}-\d{2}-\d{2}\Z"), cv.date, date.isoformat
    ),
    vol.Required("producer"): vol.All(str, str.strip, vol.Length(min=1, max=500)),
    vol.Optional("wine"): vol.All(str, str.strip, vol.Length(max=160)),
    vol.Required("color"): vol.In(
        ["Rouge", "Blanc", "Rosé", "Bulles", "Orange", "Autre"]
    ),
    vol.Required("format", default=75): vol.All(
        positive_number, vol.Range(min=1, max=10000)
    ),
    vol.Optional("vintage"): YEAR,
    vol.Optional("start"): YEAR,
    vol.Optional("end"): YEAR,
    vol.Optional("price"): positive_number,
    vol.Optional("rating"): RATING,
    vol.Optional("image"): ID,
    vol.Optional("source_url"): vol.All(
        str, str.strip, vol.Length(max=2048), source_url
    ),
    vol.Optional("notes"): NOTES,
    **{
        vol.Optional(key): TEXT
        for key in (
            "area",
            "region",
            "classification",
            "aromas",
            "grapes",
            "service",
            "decant",
            "pairing",
        )
    },
}
POSITION = {vol.Required("rack"): ID, vol.Required("quantity"): COUNT}
CORRECTION = {
    vol.Optional(key): vol.All(WINE[key], vol.Length(min=1))
    for key in ("producer", "wine", "region", "country")
}
CHANGE = vol.Schema(
    vol.Any(
        {
            vol.Required("action"): "rack",
            vol.Optional("id"): ID,
            vol.Required("name"): NAME,
            vol.Optional("capacity"): COUNT,
        },
        {
            vol.Required("action"): "create",
            vol.Required("wine"): WINE,
            vol.Required("quantity"): COUNT,
            vol.Optional("rack"): ID,
        },
        {
            vol.Required("action"): "edit",
            vol.Required("id"): ID,
            vol.Required("wine"): WINE,
        },
        {
            vol.Required("action"): "correct",
            vol.Required("changes"): vol.All({ID: CORRECTION}, vol.Length(min=1)),
        },
        {
            vol.Required("action"): "drink",
            vol.Required("id"): ID,
            **POSITION,
        },
        {
            vol.Required("action"): "move",
            vol.Required("id"): ID,
            vol.Required("destination"): ID,
            **POSITION,
        },
        {
            vol.Required("action"): "add",
            vol.Required("id"): ID,
            vol.Optional("price"): positive_number,
            **POSITION,
        },
        {
            vol.Required("action"): "taste",
            vol.Required("id"): ID,
            vol.Required("movement"): vol.All(whole, vol.Range(min=0)),
            vol.Required("tasting"): TASTING,
        },
        {vol.Required("action"): "undo"},
    )
)


def total(data, rack=None):
    return sum(
        sum(wine["stock"].values()) if rack is None else wine["stock"].get(rack, 0)
        for wine in data["wines"].values()
    )


def normalized(value):
    return " ".join(normalize("NFC", value).casefold().split())


def identity(wine):
    cuvee = normalized(wine.get("wine", ""))
    # Colour always distinguishes references, even when the cuvée has a name.
    return (
        normalized(wine.get("producer", "")),
        cuvee,
        wine.get("vintage"),
        wine["format"],
        wine["color"],
        None if cuvee else normalized(wine.get("area", "")),
    )


def set_rack(data, change):
    racks = data["racks"]
    key = change.get("id")
    if key and key not in racks:
        raise ValueError("Clayette introuvable.")
    name = change["name"]
    signature = normalized(name)
    if any(k != key and normalized(r["name"]) == signature for k, r in racks.items()):
        raise ValueError("Ce nom de clayette existe déjà.")
    capacity = change.get("capacity")
    if key and capacity and total(data, key) > capacity:
        raise ValueError("Cette clayette contient déjà plus de bouteilles.")
    key = key or uuid4().hex
    racks[key] = {"name": name, "capacity": capacity}
    return key


def move(data, key, rack, delta, capacity):
    if rack not in data["racks"]:
        raise ValueError("Choisissez une clayette.")
    wine = data["wines"][key]
    stock = wine["stock"].copy()
    quantity = stock.get(rack, 0) + delta
    if quantity < 0:
        raise ValueError("Stock insuffisant sur cette clayette.")
    if delta > 0:
        if capacity and total(data) + delta > capacity:
            raise ValueError("La capacité totale de la cave serait dépassée.")
        limit = data["racks"][rack]["capacity"]
        if limit and total(data, rack) + delta > limit:
            raise ValueError("Place insuffisante. Choisissez une autre clayette.")
    if quantity:
        stock[rack] = quantity
    else:
        stock.pop(rack)
    data["wines"][key] = {**wine, "stock": stock}


def remember_import(history, key, wine):
    """Keep the original reference on its first movement for repeat imports."""
    for index, movement in enumerate(history):
        if movement["wine"] != key:
            continue
        if movement["action"] == "import" and "source" not in movement:
            fields = ("producer", "wine", "vintage", "format", "color", "area")
            source = {name: wine[name] for name in fields if name in wine}
            history[index] = {**movement, "source": source}
        return


def undo(data, capacity, user_id):
    last = data["history"][-1] if data["history"] else None
    if (
        not last
        or last["action"] == "import"
        or last["revision"] != data["revision"]
        or last["user"] != user_id
    ):
        raise ValueError("Ce mouvement ne peut plus être annulé.")
    if last["action"] == "move":
        move(data, last["wine"], last["destination"], last["delta"], capacity)
    move(data, last["wine"], last["rack"], -last["delta"], capacity)
    data["history"][-1] = {**last, "cancelled_at": dt_util.utcnow().isoformat()}
    if last["created"]:
        del data["wines"][last["wine"]]


def check_wine(wines, key, wine, signatures):
    """For a batch of new wines, reuse the importer's index."""
    if wine.get("start", 0) > wine.get("end", 9999):
        raise ValueError("La fin de garde doit suivre le début de garde.")
    signature = identity(wine)
    if signatures is None:
        signatures = (identity(w) for k, w in wines.items() if k != key)
    if signature in signatures:
        raise ValueError("Ce vin existe déjà. Complétez la référence existante.")
    return signature


def correct(data, changes):
    """Apply the entire reviewed selection to a private draft, or reject it."""
    wines = data["wines"]
    signatures = {identity(w) for w in wines.values()}
    for key, fields in changes.items():
        old = wines.get(key)
        if not old or not fields:
            raise ValueError("Vérifiez les fiches sélectionnées.")
        if ("producer" in fields) != ("wine" in fields) or (
            "country" in fields and "region" not in fields
        ):
            raise ValueError("Correction incomplète.")
        for field in ("country", "wine"):
            if field in fields and old.get(field) and old[field] != fields[field]:
                raise ValueError("Le pays ou la cuvée est déjà renseigné.")
        wine = {**old, **fields}
        signatures.discard(identity(old))
        edit = {"action": "edit", "id": key, "wine": wine}
        apply(data, edit, None, None, signatures=signatures)
        signatures.add(identity(wine))


def apply(data, change, capacity, user_id, *, signatures=None):
    """Update a private copy. Publish only after all checks and the write succeed."""
    action = change["action"]
    wines = data["wines"]
    key, rack = change.get("id"), change.get("rack")
    if action == "rack":
        set_rack(data, change)
        return
    if action == "undo":
        return undo(data, capacity, user_id)

    if key and key not in wines:
        raise ValueError("Référence introuvable.")
    if action == "taste":
        # The checked cellar revision pins the index even after a ZIP restore.
        index = change["movement"]
        history = data["history"]
        if index >= len(history):
            raise ValueError("Dégustation introuvable.")
        movement = history[index]
        if (
            movement["action"] != "drink"
            or movement["wine"] != key
            or "cancelled_at" in movement
        ):
            raise ValueError("Cette sortie ne peut pas être notée.")
        history[index] = {**movement, "tasting": change["tasting"]}
        return
    if action in ("create", "edit"):
        wine = change["wine"]
        signature = check_wine(wines, key, wine, signatures)
        if action == "edit":
            if signature != identity(wines[key]):
                remember_import(data["history"], key, wines[key])
            # Older versions recorded an undated review and a purchase date.
            for field in ("rating", "notes", "purchase_date"):
                if field in wines[key]:
                    wine.setdefault(field, wines[key][field])
            wines[key] = {**wine, "stock": wines[key]["stock"]}
            return
        key = uuid4().hex
        wines[key] = {**wine, "stock": {}}
        if not data["racks"] and not rack:
            set_rack(data, {"name": "Clayette 1"})
            rack = next(iter(data["racks"]))

    delta = change["quantity"] * (-1 if action in ("drink", "move") else 1)
    # Debit first so a full cellar can be rearranged. Both legs share one draft.
    move(data, key, rack, delta, capacity)
    if action == "move":
        if rack == change["destination"]:
            raise ValueError("Choisissez une autre clayette.")
        move(data, key, change["destination"], -delta, capacity)
    data["history"].append(
        {
            "revision": data["revision"] + 1,
            "date": dt_util.utcnow().isoformat(),
            "user": user_id,
            "action": "add" if action == "create" else action,
            "created": action == "create",
            "wine": key,
            "rack": rack,
            "delta": delta,
            **({"destination": change["destination"]} if action == "move" else {}),
            **({"price": change["price"]} if "price" in change else {}),
        }
    )


def tasting_summary(history):
    """One vote per dated opening. Keep legacy reviews separate and untouched."""
    stats = {}
    for move in history:
        if "tasting" not in move or "cancelled_at" in move:
            continue
        key = move["wine"]
        count, total = stats.get(key, (0, 0))
        stats[key] = count + 1, total + move["tasting"]["rating"]
    return {key: (count, total / count) for key, (count, total) in stats.items()}


class Cellar:
    def __init__(self, hass, entry):
        self.hass = hass
        self.entry = entry
        self.signal = f"wine_manager.{entry.entry_id}"
        self.label_name = f"wine-manager-{entry.entry_id}"
        self.store = Store(
            hass,
            1,
            self.signal,
            private=True,
            atomic_writes=True,
            serialize_in_event_loop=False,
        )
        self.backups = NightlyBackups(hass, entry.entry_id, self.store)
        self.lock = asyncio.Lock()
        self.closed = False
        self.uncertain = False
        self._profiles = deque(maxlen=32)

    async def load(self):
        initialized = self.entry.data.get("initialized")
        data = await self.store.async_load()
        if (
            data is None
            and not initialized
            and not await self.hass.async_add_executor_job(
                has_storage, Path(self.store.path)
            )
        ):
            data = {"revision": 0, "wines": {}, "racks": {}, "history": []}
            await self._persist(data, None)
        if not await self.hass.async_add_executor_job(valid_inventory, data):
            raise ConfigEntryError(
                "Stockage de la cave absent ou invalide. Restaurez une sauvegarde "
                "de Home Assistant avant de recharger Wine Manager."
            )
        if not initialized:
            self.hass.config_entries.async_update_entry(
                self.entry, data={**self.entry.data, "initialized": True}
            )
        self._ratings = await self.hass.async_add_executor_job(
            tasting_summary, data["history"]
        )
        self.data = data
        self.uncertain = False

    def snapshot(self):
        wines = self.data["wines"].copy()
        for key, (count, average) in self._ratings.items():
            wine = wines[key]
            wines[key] = {
                **wine,
                "rating": average,
                "tasting_count": count,
                "legacy_rating": wine.get("rating"),
            }
        return {
            "revision": self.data["revision"],
            "wines": wines,
            "racks": self.data["racks"],
            "movements": len(self.data["history"]),
        }

    def check_revision(self, revision):
        if self.uncertain:
            raise UnconfirmedWrite
        if self.closed or revision != self.data["revision"]:
            raise ValueError("La cave a changé. Rouvrez la fiche ou le formulaire.")

    def draft(self, revision):
        self.check_revision(revision)
        # Only copy the collections. Changed records are replaced, never mutated.
        return {
            **self.data,
            "wines": self.data["wines"].copy(),
            "racks": self.data["racks"].copy(),
            "history": self.data["history"].copy(),
        }

    def remember_profile(self, user_id, suggestions):
        """Keep only the validated taste estimates while an administrator reviews them."""
        profile = {k: suggestions[k] for k in PROFILE if k in suggestions}
        if profile:
            self._profiles.append((user_id, profile))

    def check_profile(self, change, user_id):
        # A client may submit an existing profile or accept a proposed estimate.
        previous = self.data["wines"].get(change.get("id"), {})
        wine = change["wine"]
        for key in PROFILE:
            if key in previous:
                wine.setdefault(key, previous[key])
            if (
                key in wine
                and wine[key] != previous.get(key)
                and not any(
                    owner == user_id and proposal.get(key) == wine[key]
                    for owner, proposal in self._profiles
                )
            ):
                raise ValueError("Relancez l’estimation du profil gustatif.")

    async def update(self, revision, change, user_id):
        change = CHANGE(change)
        async with self.lock:
            candidate = self.draft(revision)
            if change["action"] in ("create", "edit"):
                self.check_profile(change, user_id)
            if change["action"] == "correct":
                await self.hass.async_add_executor_job(
                    correct, candidate, change["changes"]
                )
            else:
                apply(candidate, change, self.entry.options.get("capacity"), user_id)
            previous = self.data
            result = await self.commit(
                candidate, refresh_ratings=change["action"] == "taste"
            )
            if change["action"] in ("edit", "undo"):
                key = change.get("id") or previous["history"][-1]["wine"]
                old = previous["wines"][key].get("image")
                if old and old != candidate["wines"].get(key, {}).get("image"):
                    await self.discard_labels({old})
            return result

    @asynccontextmanager
    async def import_batch(self, candidate, capacity):
        """Create labels under the same lock as the stock, then commit once."""
        async with self.lock:
            self.check_revision(candidate["revision"])
            if self.entry.options.get("capacity") != capacity:
                raise ValueError("La capacité a changé. Relancez l’import.")
            uploaded = set()

            async def upload(photo, mime="image/jpeg"):
                name = self.label_name + (".png" if mime == "image/png" else ".jpg")
                file = FileField(
                    "file", name, photo, mime, CIMultiDictProxy(CIMultiDict())
                )
                images = self.hass.data[image_upload.DOMAIN]
                item = await images.async_create_item({"file": file})
                uploaded.add(item["id"])
                return item["id"]

            try:
                yield upload
                await self.commit_import(candidate)
            finally:
                if self.data is not candidate and not self.uncertain:
                    await self.discard_labels(uploaded)

    async def commit_import(self, candidate):
        old = {w["image"] for w in self.data["wines"].values() if "image" in w}
        await self.commit(candidate)
        await self.discard_labels(old)

    async def discard_labels(self, candidates):
        """Only remove our own, now unused labels after a confirmed change."""
        if not candidates:
            return
        images = self.hass.data[image_upload.DOMAIN]
        names = {self.label_name + ".jpg", self.label_name + ".png"}
        used = {w.get("image") for w in self.data["wines"].values()}
        unused = {
            key
            for key in candidates - used
            if images.data.get(key, {}).get("name") in names
        }
        if not unused:
            return
        try:
            unused -= await self.hass.async_add_executor_job(self.backups.labels)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            _LOGGER.warning(
                "Sauvegarde illisible, étiquettes conservées par précaution"
            )
            return
        for image_id in unused:
            try:
                await images.async_delete_item(image_id)
            except (HomeAssistantError, OSError, ValueError):
                # Cleanup cannot turn a committed edit into a rejection.
                _LOGGER.warning(
                    "Impossible de supprimer l’ancienne étiquette de la cave"
                )

    async def _persist(self, candidate, previous):
        # HA Store can log a failed write without raising. A cancelled or unreadable
        # write must block subsequent edits until a reload resolves the outcome.
        self.uncertain = True
        failure = None
        try:
            await self.store.async_save(candidate)
        except (HomeAssistantError, OSError, ValueError, TypeError) as err:
            failure = err
        try:
            saved = await self.store.async_load()
        except (HomeAssistantError, OSError, ValueError, KeyError, TypeError) as err:
            raise UnconfirmedWrite from err
        if await self.hass.async_add_executor_job(eq, saved, candidate):
            self.uncertain = False
            return
        if not await self.hass.async_add_executor_job(eq, saved, previous):
            raise UnconfirmedWrite
        self.uncertain = False
        if failure:
            raise OSError("Écriture refusée.") from failure
        raise ValueError("Impossible d’enregistrer la cave. Vérifiez le stockage.")

    async def commit(self, candidate, *, refresh_ratings=True):
        """Persist a validated draft while holding the cellar lock."""
        candidate["revision"] += 1
        ratings = self._ratings
        if refresh_ratings:
            ratings = await self.hass.async_add_executor_job(
                tasting_summary, candidate["history"]
            )
        await self._persist(candidate, self.data)
        self._ratings = ratings
        self.data = candidate
        async_dispatcher_send(self.hass, self.signal, self.snapshot())
        return candidate["revision"]
