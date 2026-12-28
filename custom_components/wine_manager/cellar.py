"""One local, versioned snapshot for inventory and its movements."""

import asyncio
from collections import Counter, deque
from datetime import date, datetime
from operator import eq
from pathlib import Path
from unicodedata import normalize
from uuid import uuid4

import probatio as vol
from homeassistant.exceptions import ConfigEntryError, HomeAssistantError
from homeassistant.generated.countries import COUNTRIES
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .nightly import NightlyBackups


class UnconfirmedWrite(HomeAssistantError):
    """The last inventory may be on disk. Never retry against our old snapshot."""

    def __init__(self):
        super().__init__(
            "Enregistrement non vérifié. Rechargez l’intégration Wine Manager "
            "et contrôlez le stock avant de réessayer."
        )


def has_storage(path):
    """A quarantined file still indicates an existing cellar."""
    return path.exists() or any(path.parent.glob(path.name + ".corrupt.*"))


ID = vol.Match(r"^[0-9a-f]{32}\Z")
NAME = vol.All(str, str.strip, vol.Length(min=1, max=160))
TEXT = vol.All(str, str.strip, vol.Length(max=500))


def whole(value):
    if type(value) is not int:
        raise vol.Invalid("Entier attendu")
    return value


COUNT = vol.All(whole, vol.Range(min=1, max=100000))
YEAR = vol.All(whole, vol.Range(min=1000, max=9999))
CABINETS = vol.Schema(
    vol.All(
        [{vol.Required("name"): NAME, vol.Required("shelves"): [ID]}],
        vol.Length(min=1),
    )
)


def positive_number(value):
    if type(value) not in (int, float) or not 0 <= value <= 1_000_000:
        raise vol.Invalid("Nombre incorrect")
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
    vol.Optional("notes"): NOTES,
    vol.Optional("remark"): NOTES,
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
            vol.Optional("cabinet"): vol.All(whole, vol.Range(min=0)),
            vol.Required("name"): NAME,
            vol.Optional("capacity"): COUNT,
        },
        {vol.Required("action"): "layout", vol.Required("cabinets"): CABINETS},
        {
            vol.Required("action"): "create",
            vol.Required("wine"): WINE,
            vol.Required("quantity"): COUNT,
            vol.Optional("rack"): ID,
            vol.Optional("cabinet"): vol.All(whole, vol.Range(min=0)),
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
        {
            vol.Required("action"): "legacy_comment",
            vol.Required("id"): ID,
            vol.Required("notes"): NOTES,
            vol.Optional("rating"): vol.Any(None, RATING),
        },
        {vol.Required("action"): "undo"},
    )
)


def total(data, rack=None):
    return sum(
        sum(wine["stock"].values()) if rack is None else wine["stock"].get(rack, 0)
        for wine in data["wines"].values()
    )


def bottle_counts(wines, year):
    """Count bottles across all shelves, using the same windows as Ma cave."""
    counts = {"total": 0, "priority": 0, "ready": 0, "keep": 0}
    for wine in wines.values():
        quantity = sum(wine["stock"].values())
        counts["total"] += quantity
        if "end" in wine and wine["end"] <= year:
            counts["priority"] += quantity
        elif "start" in wine and wine["start"] > year:
            counts["keep"] += quantity
        elif "start" in wine or "end" in wine:
            counts["ready"] += quantity
    return counts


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


def default_layout(racks=()):
    return [{"name": "Rack 1", "shelves": list(racks)}]


def ordered_racks(data):
    """Present shelves in plan order and qualify ambiguous locations."""
    layout = data["cabinets"]
    return {
        key: {
            **data["racks"][key],
            "cabinet": cabinet["name"] if len(layout) > 1 else "",
        }
        for cabinet in layout
        for key in cabinet["shelves"]
    }


def shelf_signature(name):
    """A number alone displays as 'Clayette N' in the panel."""
    name = name.strip()
    if name.isascii() and name.isdecimal():
        name = f"Clayette {name}"
    return normalized(name)


def check_layout(racks, layout):
    """Each existing shelf must appear exactly once, including empty shelves."""
    remaining = set(racks)
    names = set()
    for cabinet in layout:
        name = normalized(cabinet["name"])
        if name in names:
            raise ValueError("Chaque rack doit avoir un nom différent.")
        names.add(name)
        shelves = set()
        for key in cabinet["shelves"]:
            if key not in remaining:
                raise ValueError("Clayette inconnue ou déjà placée.")
            remaining.remove(key)
            label = shelf_signature(racks[key]["name"])
            if label in shelves:
                raise ValueError(
                    f"Deux clayettes portent le même nom dans {cabinet['name']}. "
                    "Renommez-en une sur le plan."
                )
            shelves.add(label)
    if remaining:
        raise ValueError("Chaque clayette doit appartenir à un rack.")


def set_rack(data, change):
    racks = data["racks"]
    key = change.get("id")
    if key and key not in racks:
        raise ValueError("Clayette introuvable.")
    layout = data["cabinets"]
    if key:
        index = next(i for i, c in enumerate(layout) if key in c["shelves"])
    else:
        index = change.get("cabinet", 0)
    if index >= len(layout) or change.get("cabinet", index) != index:
        raise ValueError("Vérifiez le rack de la clayette.")
    cabinet = layout[index]
    name = change["name"]
    signature = shelf_signature(name)
    if any(
        k != key and shelf_signature(racks[k]["name"]) == signature
        for k in cabinet["shelves"]
    ):
        raise ValueError("Ce nom de clayette existe déjà dans ce rack.")
    capacity = change.get("capacity")
    if key and capacity and total(data, key) > capacity:
        raise ValueError("Cette clayette contient déjà plus de bouteilles.")
    if not key:
        key = uuid4().hex
        # Never mutate a list shared with the last committed snapshot.
        updated = layout.copy()
        updated[index] = {**cabinet, "shelves": [*cabinet["shelves"], key]}
        data["cabinets"] = updated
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


def undo(data, capacity, user_id):
    last = data["history"][-1] if data["history"] else None
    if (
        not last
        or "cancelled_at" in last
        or "tasting" in last
        or last["action"] == "out"
        or last["revision"] != data["revision"]
        or last["user"] != user_id
    ):
        raise ValueError("Ce mouvement ne peut plus être annulé.")
    if last["created"]:
        # A mislabelled restock must not erase a wine referenced by earlier moves.
        history = reversed(data["history"])
        next(history)
        if any(m["wine"] == last["wine"] and "cancelled_at" not in m for m in history):
            raise ValueError("Ce mouvement ne peut plus être annulé.")
    if last["action"] == "move":
        move(data, last["wine"], last["destination"], last["delta"], capacity)
    move(data, last["wine"], last["rack"], -last["delta"], capacity)
    data["history"][-1] = {**last, "cancelled_at": dt_util.utcnow().isoformat()}
    if last["created"]:
        if data["wines"][last["wine"]]["stock"]:
            raise ValueError("Ce mouvement ne peut plus être annulé.")
        del data["wines"][last["wine"]]


def check_wine(wine, signatures, previous=None):
    """Reuse the reference index for batch edits and backup checks."""
    if wine.get("start", 0) > wine.get("end", 9999):
        raise ValueError("La fin de garde doit suivre le début de garde.")
    signature = identity(wine)
    if signature != previous and signature in signatures:
        raise ValueError("Ce vin existe déjà. Complétez la référence existante.")
    return signature


RACK = vol.Schema(
    {
        vol.Required("name"): NAME,
        vol.Required("capacity"): vol.Any(None, COUNT),
    }
)
# Older cellars can have only a cuvée and the original meat score.
BOTTLE = vol.Schema(
    {
        **{k: v for k, v in WINE.items() if k != "producer"},
        vol.Optional("producer"): TEXT,
        vol.Optional("score_meat"): vol.All(whole, vol.Range(min=0, max=100)),
        vol.Required("stock"): {ID: vol.All(whole, vol.Range(min=1))},
    }
)


class InventoryError(ValueError):
    """A message safe to display without disclosing file contents."""


def timestamp(value):
    try:
        if datetime.fromisoformat(value).tzinfo is None:
            raise ValueError
    except (ValueError, TypeError) as err:
        raise InventoryError("Une date de la sauvegarde est invalide.") from err
    return value


MOVEMENT = vol.Schema(
    {
        vol.Required("date"): timestamp,
        vol.Required("action"): vol.In(("add", "drink", "move", "out")),
        vol.Required("wine"): ID,
        vol.Required("rack"): ID,
        vol.Optional("destination"): ID,
        vol.Required("delta"): whole,
        vol.Required("created"): bool,
        vol.Optional("price"): positive_number,
        vol.Optional("cancelled_at"): timestamp,
        vol.Optional("tasting"): TASTING,
    }
)


STORED_MOVEMENT = MOVEMENT.extend(
    {vol.Required("user"): vol.Any(None, str), vol.Required("revision"): whole}
)


def check_history(history, stock, wines, racks, schema):
    """Reconcile the log with each location, including empty and cancelled wines."""
    balances = Counter()
    for move in history:
        schema(move)
        key, rack, delta = move["wine"], move["rack"], move["delta"]
        COUNT(abs(delta))
        if move["created"] and delta < 0:
            raise ValueError
        if (delta > 0) != (move["action"] == "add"):
            raise ValueError
        destination = move.get("destination")
        if move["action"] == "move":
            if destination not in racks or destination == rack:
                raise ValueError
        elif destination is not None:
            raise ValueError
        if "tasting" in move and (move["action"] != "drink" or "cancelled_at" in move):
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
        raise InventoryError(
            "Les mouvements ne correspondent pas au stock par clayette."
        )


def check_inventory(data, capacity=None, *, stored=False):
    """Reconcile the same stock, layout and movements at load, export and restore."""
    if stored and whole(data["revision"]) < 0:
        raise ValueError
    wines, racks, history = data["wines"], data["racks"], data["history"]
    if not isinstance(history, list):
        raise TypeError
    signatures = set()
    for key, rack in racks.items():
        ID(key)
        RACK(rack)
    check_layout(racks, CABINETS(data["cabinets"]))
    stock, occupied = Counter(), Counter()
    updated = {}
    for key, wine in wines.items():
        ID(key)
        # Installed cellars and existing v2 backups may still carry the retired link.
        if "source_url" in wine:
            wine = wine.copy()
            del wine["source_url"]
            updated[key] = wine
        fields = BOTTLE(wine)
        if "format" not in wine or not (fields.get("producer") or fields.get("wine")):
            raise ValueError
        if fields.get("country") != wine.get("country"):
            updated[key] = {**wine, "country": fields["country"]}
        signatures.add(check_wine(wine, signatures))
        for rack, count in wine["stock"].items():
            stock[key, rack] = count
            occupied[rack] += count
            limit = racks[rack]["capacity"]
            if limit and occupied[rack] > limit:
                raise InventoryError("Une clayette dépasse sa capacité.")
    if capacity and occupied.total() > capacity:
        raise InventoryError(
            "Le stock dépasse la capacité de la cave. Vérifiez les réglages."
        )
    check_history(history, stock, wines, racks, STORED_MOVEMENT if stored else MOVEMENT)
    return {**data, "wines": wines | updated} if updated else data


def local_inventory(data, capacity=None):
    """Upgrade an installed 1.1.1 cellar or its private snapshot before validation."""
    if "cabinets" not in data:
        data = {**data, "cabinets": default_layout(data["racks"])}
    history = None
    for index, event in enumerate(data["history"]):
        action = event["action"]
        if action not in ("import", "gift") and "source" not in event:
            continue
        if history is None:
            history = data["history"].copy()
        # A gift was a stock withdrawal, never a tasting. Historical imports
        # are ordinary entries and must not become undoable after conversion.
        move = event.copy()
        move.pop("source", None)
        if action in ("gift", "import"):
            move.update(action="out" if action == "gift" else "add", revision=0)
        history[index] = move
    if history is not None:
        data = {**data, "history": history}
    return check_inventory(data, capacity, stored=True)


def valid_inventory(data):
    """Return a checked snapshot, or None without changing a damaged store."""
    try:
        return local_inventory(data)
    except (
        AttributeError,
        KeyError,
        TypeError,
        ValueError,
        OverflowError,
        vol.Invalid,
    ):
        return None


def update_fields(wines, key, fields, signatures):
    """Update a reference and its index together, only after all checks pass."""
    previous = identity(wines[key])
    wine = {**wines[key], **fields}
    signature = check_wine(wine, signatures, previous)
    if signature != previous:
        signatures.remove(previous)
        signatures.add(signature)
    wines[key] = wine


def correct(data, change):
    """Validate and apply the entire reviewed selection off the event loop."""
    changes = CHANGE(change)["changes"]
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
        update_fields(wines, key, fields, signatures)


def update_legacy_comment(wines, key, change):
    wine = wines[key].copy()
    if "rating" not in wine and not wine.get("notes"):
        raise ValueError("Avis antérieur introuvable.")
    # Older panels send only the comment. Only an explicit null clears the rating.
    if "rating" in change:
        if change["rating"] is None:
            wine.pop("rating", None)
        else:
            wine["rating"] = change["rating"]
    if change["notes"]:
        wine["notes"] = change["notes"]
    else:
        wine.pop("notes", None)
    wines[key] = wine


def record_tasting(history, key, change):
    # The checked cellar revision pins the index even after a restore.
    index = change["movement"]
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


def record_movement(data, change, key, rack, capacity, user_id):
    action = change["action"]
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


def apply(data, change, capacity, user_id):
    """Update a private copy. Publish only after all checks and the write succeed."""
    action = change["action"]
    wines = data["wines"]
    key, rack = change.get("id"), change.get("rack")
    if action == "rack":
        set_rack(data, change)
        return
    if action == "layout":
        check_layout(data["racks"], change["cabinets"])
        data["cabinets"] = change["cabinets"]
        return
    if action == "undo":
        return undo(data, capacity, user_id)

    if key and key not in wines:
        raise ValueError("Référence introuvable.")
    if action == "legacy_comment":
        return update_legacy_comment(wines, key, change)
    if action == "taste":
        return record_tasting(data["history"], key, change)
    if action in ("create", "edit"):
        wine = change["wine"]
        check_wine(wine, (identity(w) for k, w in wines.items() if k != key))
        if action == "edit":
            # Keep historical fields that are no longer in the editor.
            for field in ("rating", "notes", "purchase_date", "score_meat"):
                if field in wines[key]:
                    wine.setdefault(field, wines[key][field])
            wines[key] = {**wine, "stock": wines[key]["stock"]}
            return
        key = uuid4().hex
        wines[key] = {**wine, "stock": {}}
        if not data["racks"] and not rack:
            rack = set_rack(
                data, {"name": "Clayette 1", "cabinet": change.get("cabinet", 0)}
            )
        elif "cabinet" in change:
            raise ValueError("Choisissez une clayette.")

    record_movement(data, change, key, rack, capacity, user_id)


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
            data = {
                "revision": 0,
                "wines": {},
                "racks": {},
                "cabinets": default_layout(),
                "history": [],
            }
            await self._persist(data, None)
        clean = await self.hass.async_add_executor_job(valid_inventory, data)
        if clean is None:
            raise ConfigEntryError(
                "Stockage de la cave absent ou invalide. Restaurez une sauvegarde "
                "de Home Assistant avant de recharger Wine Manager."
            )
        if clean is not data:
            await self._persist(clean, data)
        if not initialized:
            self.hass.config_entries.async_update_entry(
                self.entry, data={**self.entry.data, "initialized": True}
            )
        self._ratings = await self.hass.async_add_executor_job(
            tasting_summary, clean["history"]
        )
        self.data = clean
        self.uncertain = False

    def publish(self, now=None):
        """Refresh all four sensors in one pass before notifying subscribers."""
        self.year = (now or dt_util.now()).year
        self.counts = bottle_counts(self.data["wines"], self.year)
        async_dispatcher_send(self.hass, self.signal, self.snapshot())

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
            "year": self.year,
            "wines": wines,
            "cabinets": self.data["cabinets"],
            "racks": ordered_racks(self.data),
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
        async with self.lock:
            candidate = self.draft(revision)
            if change.get("action") == "correct":
                await self.hass.async_add_executor_job(correct, candidate, change)
            else:
                change = CHANGE(change)
                if change["action"] in ("create", "edit"):
                    self.check_profile(change, user_id)
                apply(candidate, change, self.entry.options.get("capacity"), user_id)
            return await self.commit(
                candidate, refresh_ratings=change["action"] == "taste"
            )

    async def commit_import(self, candidate, capacity):
        """Recheck a prepared import under the lock before writing the entire batch."""
        async with self.lock:
            self.check_revision(candidate["revision"])
            if self.entry.options.get("capacity") != capacity:
                raise ValueError("La capacité a changé. Relancez l’import.")
            await self.commit(candidate)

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
        self.publish()
        return candidate["revision"]
