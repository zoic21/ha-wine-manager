"""Private, dated copies of the HA store. All file operations run in the executor."""

import gzip
import logging
from datetime import date
from pathlib import Path
from zlib import error as ZlibError

from homeassistant.util.file import write_utf8_file_atomic
from homeassistant.util.json import json_loads_object

_LOGGER = logging.getLogger(__name__)
KEEP = 3
SUFFIX = ".json.gz"


def unpack(path):
    try:
        return gzip.decompress(path.read_bytes())
    except (OSError, EOFError, ZlibError) as err:
        raise ValueError("Sauvegarde illisible. Choisissez une autre date.") from err


class NightlyBackups:
    def __init__(self, hass, entry_id, store):
        self.folder = Path(hass.config.path("wine_manager", "backups", entry_id))
        self.store = store

    def _files(self):
        files = {}
        if self.folder.exists():
            for path in self.folder.iterdir():
                if (
                    not path.name.endswith(SUFFIX)
                    or path.is_symlink()
                    or not path.is_file()
                ):
                    continue
                try:
                    day = date.fromisoformat(path.name.removesuffix(SUFFIX)).isoformat()
                except ValueError:
                    continue
                if path.name == day + SUFFIX:
                    files[day] = path
        return files

    def dates(self):
        return sorted(self._files(), reverse=True)[:KEEP]

    def _decode(self, raw):
        document = json_loads_object(raw)
        if (
            document["key"] != self.store.key
            or document["version"] != self.store.version
        ):
            raise ValueError("Sauvegarde incompatible avec cette cave.")
        return document["data"]

    def read(self, day):
        # Resolve only known local dates. Never use a request parameter as a path.
        try:
            path = self._files()[day]
        except KeyError as err:
            raise ValueError("Sauvegarde absente. Choisissez une autre date.") from err
        return self._decode(unpack(path))

    def _labels(self, path):
        wines = self._decode(unpack(path))["wines"]
        return {wine["image"] for wine in wines.values() if "image" in wine}

    def labels(self):
        return {key for path in self._files().values() for key in self._labels(path)}

    def save(self, day, data):
        """Rotate by successful writes only. A missing night never ages a copy out."""
        previous = self._files()
        if previous and day <= max(previous):
            return set()
        raw = Path(self.store.path).read_bytes()
        if self._decode(raw) != data:
            raise ValueError("Le stockage de la cave a changé.")
        self.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        pending = self.folder / ".nightly.tmp"
        try:
            write_utf8_file_atomic(
                str(pending),
                gzip.compress(raw, compresslevel=3),
                private=True,
                mode="wb",
            )
            if unpack(pending) != raw:
                raise ValueError("Sauvegarde non vérifiée.")
            pending.replace(self.folder / (day + SUFFIX))
        finally:
            pending.unlink(missing_ok=True)

        expired = set()
        for old in sorted(previous, reverse=True)[KEEP - 1 :]:
            path = previous[old]
            try:
                expired.update(self._labels(path))
            except (ValueError, KeyError, TypeError, AttributeError):
                _LOGGER.warning("Ancienne sauvegarde illisible, étiquettes conservées")
            path.unlink()
        return expired
