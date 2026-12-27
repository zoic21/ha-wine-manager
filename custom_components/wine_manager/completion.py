"""One administrator-confirmed pass over the cellar, independent of the panel."""

from uuid import uuid4

from .cellar import UnconfirmedWrite, apply, identity
from .scan import COMPLETABLE, PROFILE_FIELDS, estimate, profile_task


def eligible(wine):
    return (wine.get("producer") or wine.get("wine")) and any(
        wine.get(k) in (None, "") for k in COMPLETABLE
    )


class Completion:
    """Keep only the latest run's counters in memory, never in the backup."""

    def __init__(self, cellar):
        self.cellar = cellar
        self.token = uuid4().hex
        self.progress = {"running": False}

    def status(self):
        data = self.cellar.data
        status = {"token": self.token, **self.progress}
        if not status["running"]:
            wines = [w for w in data["wines"].values() if eligible(w)]
            status.update(
                revision=data["revision"],
                available=len(wines),
                exhausted=sum(not w["stock"] for w in wines),
                configured=bool(profile_task(self.cellar.entry.options)),
            )
        return status

    def start(self, revision, token, context):
        cellar = self.cellar
        if self.progress["running"] or token != self.token:
            return  # A second tap or another administrator already started it.
        cellar.check_revision(revision)
        entity = profile_task(cellar.entry.options)
        if not entity:
            raise ValueError("Sélectionnez une tâche IA dans les réglages.")
        wines = {k: w for k, w in cellar.data["wines"].items() if eligible(w)}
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
            cellar.hass, self._run(wines, entity, context), "Wine Manager · Fiches"
        )

    def stop(self, token):
        if self.progress["running"] and token == self.token:
            self.progress["stopped"] = True

    async def _run(self, wines, entity, context):
        cellar = self.cellar
        progress = self.progress
        pending = {}
        try:
            for key, original in wines.items():
                if progress["stopped"] or cellar.closed:
                    break
                progress["current"] = key
                if cellar.data["wines"].get(key) is not original:
                    progress["skipped"] += 1
                else:
                    profile = {
                        k: original[k]
                        for k in PROFILE_FIELDS
                        if original.get(k) not in (None, "")
                    }
                    values = await estimate(cellar.hass, entity, context, profile, True)
                    if values is None:
                        progress["failed"] += 1
                    elif values:
                        pending[key] = (original, values)
                progress["done"] += 1
                # Avoid writing and broadcasting the entire cellar for every wine.
                if pending and progress["done"] % 10 == 0:
                    await self._save(pending, context.user_id)
                    pending.clear()
            if pending:
                await self._save(pending, context.user_id)
        except UnconfirmedWrite as err:
            progress["error"] = str(err)
        except (ValueError, OSError):
            progress["error"] = "Enregistrement impossible. Vérifiez le stockage."
        finally:
            progress.pop("current", None)
            progress["running"] = False

    async def _save(self, pending, user_id):
        cellar = self.cellar
        async with cellar.lock:
            data = cellar.draft(cellar.data["revision"])
            signatures = {identity(w) for w in data["wines"].values()}
            updated = 0
            for key, (original, values) in pending.items():
                # Edits, movements and restores replace records. Never apply a stale answer.
                if data["wines"].get(key) is not original:
                    self.progress["skipped"] += 1
                    continue
                wine = {**original, **values}
                if not wine.get("producer"):
                    self.progress["skipped"] += 1
                    continue
                signatures.discard(identity(original))
                change = {"action": "edit", "id": key, "wine": wine}
                try:
                    apply(data, change, None, user_id, signatures=signatures)
                except ValueError:  # Duplicate or invalid drinking window.
                    self.progress["skipped"] += 1
                else:
                    updated += 1
                signatures.add(identity(data["wines"][key]))
            if updated:
                await cellar.commit(data)
                self.progress["updated"] += updated
