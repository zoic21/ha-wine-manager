"""One administrator-confirmed pass over the cellar, independent of the panel."""

from uuid import uuid4

from .cellar import PROFILE, SCORES, UnconfirmedWrite, apply, identity
from .scan import (
    COMPLETABLE,
    DESCRIPTORS,
    PERIOD,
    PROFILE_FIELDS,
    estimate,
    profile_task,
)

WINE_TITLE = ("producer", "wine", "vintage", "color", "format", "area")
GROUPS = {
    "period": PERIOD,
    "service": ("service",),
    "decant": ("decant",),
    "grapes": ("grapes",),
    "pairing": ("pairing", *SCORES),
    "profile": PROFILE,
    "source": ("source_url",),
    "missing": (),
}


def targets(wine, groups):
    """Only these keys may be requested and accepted for this wine."""
    if not (wine.get("producer") or wine.get("wine")):
        return ()
    selected = {k for group in groups for k in GROUPS[group]}
    if "missing" in groups:
        selected.update(k for k in COMPLETABLE if wine.get(k) in (None, ""))
    if not wine.get("vintage"):
        selected.difference_update(PERIOD)
    return tuple(k for k in COMPLETABLE if k in selected)


async def suggest(hass, entity, context, wine, keys, period):
    # For a fresh window send only the wine's identity, never prior advice.
    fields = (*DESCRIPTORS, "vintage") if period else PROFILE_FIELDS
    profile = {
        k: wine[k] for k in fields if k not in keys and wine.get(k) not in (None, "")
    }
    values = await estimate(hass, entity, context, profile, True, keys=keys)
    if values is None:
        return None
    changes = {}
    if period:
        start = values.pop("start", None)
        end = values.pop("end", None)
        if (
            start
            and end
            and wine["vintage"] <= start <= end
            and (start, end) != (wine.get("start"), wine.get("end"))
        ):
            changes.update(start=start, end=end)
    for key, value in values.items():
        if isinstance(value, str) and value.casefold() in {
            "-",
            "—",
            "n/a",
            "null",
            "unknown",
            "inconnu",
            "inconnue",
            "non renseigné",
            "non renseignée",
        }:
            continue
        if value != wine.get(key):
            changes[key] = value
    return changes


class Completion:
    """Keep the latest counters and any unconfirmed suggestions in memory."""

    def __init__(self, cellar):
        self.cellar = cellar
        self.token = uuid4().hex
        self.progress = {"running": False}
        self.pending = {}

    def status(self, groups=()):
        data = self.cellar.data
        status = {"token": self.token, **self.progress}
        if self.pending:
            status["preview"] = [
                {
                    "wine": {k: wine.get(k) for k in WINE_TITLE},
                    "before": {k: wine.get(k) for k in values},
                    "after": values,
                }
                for wine, values in self.pending.values()
            ]
        elif not status["running"]:
            wines = [w for w in data["wines"].values() if groups and targets(w, groups)]
            status.update(
                revision=data["revision"],
                available=len(wines),
                exhausted=sum(not w["stock"] for w in wines),
                configured=bool(profile_task(self.cellar.entry.options)),
            )
        return status

    def start(self, revision, token, context, groups):
        cellar = self.cellar
        if (
            self.progress["running"]
            or self.pending
            or token != self.token
            or not groups
        ):
            return  # A second tap or another administrator already started it.
        cellar.check_revision(revision)
        entity = profile_task(cellar.entry.options)
        if not entity:
            raise ValueError("Sélectionnez une tâche IA dans les réglages.")
        wines = {
            k: (w, keys)
            for k, w in cellar.data["wines"].items()
            if (keys := targets(w, groups))
        }
        if not wines:
            return
        self.token = uuid4().hex
        self.progress = {
            "running": True,
            "stopped": False,
            "total": len(wines),
            "done": 0,
            "updated": 0,
            "failed": 0,
            "skipped": 0,
        }
        cellar.entry.async_create_background_task(
            cellar.hass,
            self._run(wines, entity, context, groups),
            "Wine Manager · Fiches",
        )

    def stop(self, token):
        if self.progress["running"] and token == self.token:
            self.progress["stopped"] = True

    async def _run(self, wines, entity, context, groups):
        cellar = self.cellar
        progress = self.progress
        pending = {}
        review = any(group != "missing" for group in groups)
        try:
            for key, (original, keys) in wines.items():
                if progress["stopped"] or cellar.closed:
                    break
                progress["current"] = key
                if cellar.data["wines"].get(key) is not original:
                    progress["skipped"] += 1
                else:
                    values = await suggest(
                        cellar.hass, entity, context, original, keys, "period" in groups
                    )
                    if values is None:
                        progress["failed"] += 1
                    elif values:
                        pending[key] = (original, values)
                progress["done"] += 1
                # Avoid writing and broadcasting the entire cellar for every wine.
                if not review and pending and progress["done"] % 10 == 0:
                    await self._save(pending, context.user_id)
                    pending.clear()
            if review and pending:
                self.token = uuid4().hex
                self.pending = pending
            elif pending:
                await self._save(pending, context.user_id)
        except UnconfirmedWrite as err:
            progress["error"] = str(err)
        except (ValueError, OSError):
            progress["error"] = "Enregistrement impossible. Vérifiez le stockage."
        finally:
            progress.pop("current", None)
            progress["running"] = False

    async def resolve(self, token, user_id, save):
        """Only apply the server-side suggestions bound to this preview."""
        async with self.cellar.lock:
            if token != self.token or not self.pending:
                return
            if save:
                await self._save_locked(self.pending, user_id)
            else:
                self.progress = {"running": False}
            self.pending = {}
            self.token = uuid4().hex

    async def _save(self, pending, user_id):
        cellar = self.cellar
        async with cellar.lock:
            await self._save_locked(pending, user_id)

    async def _save_locked(self, pending, user_id):
        cellar = self.cellar
        data = cellar.draft(cellar.data["revision"])
        signatures = {identity(w) for w in data["wines"].values()}
        updated = skipped = 0
        for key, (original, values) in pending.items():
            # Edits, movements and restores replace records. Never apply a stale answer.
            if data["wines"].get(key) is not original:
                skipped += 1
                continue
            wine = {**original, **values}
            if not wine.get("producer"):
                skipped += 1
                continue
            signatures.discard(identity(original))
            change = {"action": "edit", "id": key, "wine": wine}
            try:
                apply(data, change, None, user_id, signatures=signatures)
            except ValueError:  # Duplicate or invalid drinking window.
                skipped += 1
            else:
                updated += 1
            signatures.add(identity(data["wines"][key]))
        if updated:
            await cellar.commit(data, refresh_ratings=False)
            self.progress["updated"] += updated
        self.progress["skipped"] += skipped
