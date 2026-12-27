"""One-time removal of Wine Manager photos after a verified cellar upgrade."""

import logging
import re
from pathlib import Path

from homeassistant.components import image_upload
from homeassistant.exceptions import HomeAssistantError
from homeassistant.setup import async_setup_component

_LOGGER = logging.getLogger(__name__)


def _remove_interrupted_scans(directory):
    """Old scans used a hidden UUID4 file in the local media root."""
    for path in Path(directory).glob(".wine-manager-*.jpg"):
        if re.fullmatch(
            r"\.wine-manager-[0-9a-f]{12}4[0-9a-f]{3}[89ab][0-9a-f]{15}\.jpg",
            path.name,
        ) and path.is_file(follow_symlinks=False):
            path.unlink(missing_ok=True)


async def async_remove_photos(hass, entry, previous):
    """Use HA's image collection to remove both originals and thumbnails."""
    success = True
    if directory := hass.config.media_dirs.get("local"):
        try:
            await hass.async_add_executor_job(_remove_interrupted_scans, directory)
        except OSError:
            _LOGGER.warning("Nettoyage incomplet des anciens scans de la cave")
            success = False

    try:
        ready = await async_setup_component(hass, image_upload.DOMAIN, {})
    except (HomeAssistantError, OSError, ValueError):
        ready = False
    if not ready:
        _LOGGER.warning("Bibliothèque d’images indisponible pour nettoyer la cave")
        return False
    images = hass.data[image_upload.DOMAIN]
    names = (f"wine-manager-{entry.entry_id}.jpg", f"wine-manager-{entry.entry_id}.png")
    # Early scanners used a generic name. Only trust links from the local store.
    linked = {
        wine["image"]
        for wine in previous["wines"].values()
        if isinstance(wine.get("image"), str)
    }
    for key in list(images.data):
        name = images.data.get(key, {}).get("name")
        if name not in names and not (name == "etiquette.jpg" and key in linked):
            continue
        if not isinstance(key, str) or not re.fullmatch(r"[a-f0-9]{32}", key):
            continue
        try:
            await images.async_delete_item(key)
        except FileNotFoundError:
            # HA removed the index entry but the directory was already gone.
            continue
        except (HomeAssistantError, OSError, ValueError):
            _LOGGER.warning("Impossible de supprimer une ancienne photo de la cave")
            success = False
    return success
