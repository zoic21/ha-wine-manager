"""One local, versioned snapshot for inventory and its movements."""

import asyncio
from collections import deque
from datetime import date
from unicodedata import normalize
from uuid import uuid4

import probatio as vol
from homeassistant.generated.countries import COUNTRIES
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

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
    vol.Optional("rating"): vol.All(positive_number, vol.Range(max=5)),
    vol.Optional("image"): ID,
    vol.Optional("notes"): vol.All(str, str.strip, vol.Length(max=4000)),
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
            vol.Required("action"): vol.In(["drink", "gift"]),
            vol.Required("id"): ID,
            **POSITION,
        },
        {
            vol.Required("action"): "add",
            vol.Required("id"): ID,
            vol.Optional("price"): positive_number,
            **POSITION,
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


def apply(data, change, capacity, user_id):
    """Update a private copy. Publish only after all checks and the write succeed."""
    action = change["action"]
    wines = data["wines"]
    key, rack = change.get("id"), change.get("rack")
    if action == "rack":
        set_rack(data, change)
        return
    now = dt_util.utcnow().isoformat()
    if action == "undo":
        last = data["history"][-1] if data["history"] else None
        if (
            not last
            or last["action"] == "import"
            or last["revision"] != data["revision"]
            or last["user"] != user_id
        ):
            raise ValueError("Ce mouvement ne peut plus être annulé.")
        move(data, last["wine"], last["rack"], -last["delta"], capacity)
        data["history"][-1] = {**last, "cancelled_at": now}
        if last["created"]:
            del wines[last["wine"]]
        return

    if key and key not in wines:
        raise ValueError("Référence introuvable.")
    if action in ("create", "edit"):
        wine = change["wine"]
        if wine.get("start", 0) > wine.get("end", 9999):
            raise ValueError("La fin de garde doit suivre le début de garde.")
        signature = identity(wine)
        if any(k != key and identity(w) == signature for k, w in wines.items()):
            raise ValueError("Ce vin existe déjà. Complétez la référence existante.")
        if action == "edit":
            if signature != identity(wines[key]):
                remember_import(data["history"], key, wines[key])
            wines[key] = {**wine, "stock": wines[key]["stock"]}
            return
        key = uuid4().hex
        wines[key] = {**wine, "stock": {}}
        if not data["racks"] and not rack:
            set_rack(data, {"name": "Clayette 1"})
            rack = next(iter(data["racks"]))

    delta = change["quantity"] * (-1 if action in ("drink", "gift") else 1)
    move(data, key, rack, delta, capacity)
    data["history"].append(
        {
            "revision": data["revision"] + 1,
            "date": now,
            "user": user_id,
            "action": "add" if action == "create" else action,
            "created": action == "create",
            "wine": key,
            "rack": rack,
            "delta": delta,
            **({"price": change["price"]} if "price" in change else {}),
        }
    )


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
        self.lock = asyncio.Lock()
        self.closed = False
        self._profiles = deque(maxlen=32)

    async def load(self):
        self.data = await self.store.async_load() or {
            "revision": 0,
            "wines": {},
            "racks": {},
            "history": [],
        }

    def snapshot(self):
        return {key: self.data[key] for key in ("revision", "wines", "racks")}

    def check_revision(self, revision):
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
            apply(candidate, change, self.entry.options.get("capacity"), user_id)
            return await self.commit(candidate)

    async def commit(self, candidate):
        """Persist a validated draft while holding the cellar lock."""
        candidate["revision"] += 1
        await self.store.async_save(candidate)
        # Store logs disk errors instead of raising them. Never confirm a lost write.
        saved = await self.store.async_load()
        if not saved or saved["revision"] != candidate["revision"]:
            raise ValueError("Impossible d’enregistrer la cave. Vérifiez le stockage.")
        self.data = candidate
        async_dispatcher_send(self.hass, self.signal, self.snapshot())
        return candidate["revision"]
