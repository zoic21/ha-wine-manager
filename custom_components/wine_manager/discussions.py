"""Private, best-effort sommelier history, separate from cellar backups."""

import asyncio
import json
import logging
from hashlib import sha256

import probatio as vol
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .cellar import ID, timestamp
from .sommelier import FIELDS, QUESTION

_LOGGER = logging.getLogger(__name__)
MAX_THREADS = 20
MAX_TURNS = 8
CHOICE = {
    vol.Required("id"): ID,
    vol.Required("reason"): QUESTION,
    vol.Required("key"): vol.Match(r"^[0-9a-f]{64}$"),
}
TURN = vol.Any(
    {vol.Required("question"): QUESTION, vol.Required("error"): QUESTION},
    {
        vol.Required("question"): QUESTION,
        vol.Required("choices"): vol.All([CHOICE], vol.Length(max=3)),
    },
)
THREAD = vol.Schema(
    {
        vol.Required("id"): ID,
        vol.Required("updated"): timestamp,
        vol.Required("turns"): vol.All([TURN], vol.Length(min=1, max=MAX_TURNS)),
    }
)


def wine_key(wine, *, legacy=False):
    """Recognize a changed recommendation without copying the wine into history."""
    values = [wine.get(field) for field in FIELDS]
    if not legacy:
        values = [
            int(v) if isinstance(v, float) and v.is_integer() else v for v in values
        ]
    return sha256(json.dumps(values).encode()).hexdigest()


def valid_threads(data):
    if not isinstance(data, list):
        return []
    threads = []
    for thread in data[:MAX_THREADS]:
        try:
            threads.append(THREAD(thread))
        except (vol.Invalid, ValueError):
            continue
    return threads


def restore(threads, wines):
    """Only let the panel reattach a suggestion to the same wine and price."""
    keys = {}
    for thread in threads:
        for turn in thread["turns"]:
            for choice in turn.get("choices", ()):
                key = choice["id"]
                if key not in keys:
                    wine = wines.get(key)
                    keys[key] = (
                        (wine_key(wine), wine_key(wine, legacy=True)) if wine else ()
                    )
                if choice.pop("key") not in keys[key]:
                    choice["stale"] = True
    return threads


class Discussions:
    def __init__(self, cellar):
        self.cellar = cellar
        self.lock = asyncio.Lock()

    def store(self, user_id):
        return Store(
            self.cellar.hass,
            1,
            f"{self.cellar.signal}.sommelier.{user_id}",
            private=True,
            atomic_writes=True,
            serialize_in_event_loop=False,
        )

    async def load(self, store):
        data = await store.async_load()
        return await self.cellar.hass.async_add_executor_job(valid_threads, data)

    async def recent(self, user_id):
        try:
            async with self.lock:
                threads = await self.load(self.store(user_id))
            return await self.cellar.hass.async_add_executor_job(
                restore, threads, self.cellar.snapshot()["wines"]
            )
        except Exception:  # noqa: BLE001 - Never log private questions or provider responses.
            _LOGGER.warning("Historique du sommelier indisponible")
            return []

    async def remember(self, user_id, thread_id, turn, retry=False):
        """Keep the lock until the write completes, even after disconnection."""
        await asyncio.shield(
            self.cellar.hass.async_create_task(
                self._remember(user_id, thread_id, turn, retry)
            )
        )

    async def _remember(self, user_id, thread_id, turn, retry):
        """Merge one completed turn, even when two devices are in use."""
        try:
            if turn.get("choices"):
                wines = self.cellar.snapshot()["wines"]
                turn = {
                    **turn,
                    "choices": [
                        {**choice, "key": wine_key(wines[choice["id"]])}
                        for choice in turn["choices"]
                    ],
                }
            async with self.lock:
                store = self.store(user_id)
                threads = await self.load(store)
                if self.cellar.closed:
                    return
                thread = next((t for t in threads if t["id"] == thread_id), None)
                if thread:
                    threads.remove(thread)
                else:
                    thread = {"id": thread_id, "turns": []}
                thread["updated"] = dt_util.utcnow().isoformat()
                turns = thread["turns"]
                if retry and turns and turns[-1]["question"] == turn["question"]:
                    turns.pop()
                turns.append(turn)
                if len(turns) > MAX_TURNS:
                    del turns[1]  # Keep the initial request and latest refinements.
                await store.async_save([thread, *threads[: MAX_THREADS - 1]])
        except Exception:  # noqa: BLE001 - A history failure must not discard the answer.
            _LOGGER.warning("Écriture de l’historique du sommelier impossible")
