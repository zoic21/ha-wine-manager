"""Optional, on-demand entity references for Alert Manager."""

from homeassistant.components.ai_task import AITaskEntityFeature
from homeassistant.components.conversation import ConversationEntityFeature
from homeassistant.config_entries import ConfigEntryState

REGISTRY = "alert_manager.entity_references.v1"
_FIELDS = {
    "temperature": ("Température", "sensor"),
    "humidity": ("Humidité", "sensor"),
    "sommelier_agent": ("Sommelier", "conversation"),
    "label_task": ("Lecture des étiquettes", "ai_task"),
    "profile_task": ("Fiches et accords", "ai_task"),
}


def _validate(hass, key, entity_id):
    """Match the entity selectors in the settings flow."""
    state = hass.states.get(entity_id)
    if not state or state.domain != _FIELDS[key][1]:
        raise ValueError("Incompatible entity")
    features = state.attributes.get("supported_features", 0)
    if state.domain == "sensor" and state.attributes.get("device_class") != key:
        raise ValueError("Incompatible sensor")
    if state.domain == "conversation" and features & ConversationEntityFeature.CONTROL:
        raise ValueError("Incompatible conversation agent")
    if state.domain == "ai_task":
        required = AITaskEntityFeature.GENERATE_DATA
        if key == "label_task":
            required |= AITaskEntityFeature.SUPPORT_ATTACHMENTS
        if features & required != required:
            raise ValueError("Incompatible AI task")


class References:
    """Edit only selected options. Inventory and cellar history stay private."""

    name = "Wine Manager"
    panel = "wine-manager"
    option_keys = frozenset(_FIELDS)

    def __init__(self, hass, entry):
        self.hass = hass
        self.entry = entry

    @property
    def revision(self):
        # Home Assistant replaces the immutable options mapping on every edit.
        return self.entry.options

    def snapshot(self):
        return {
            (key,): (label, value)
            for key, (label, _) in _FIELDS.items()
            if isinstance(value := self.entry.options.get(key), str) and value
        }

    def prepare(self, revision, changes):
        entry = self.entry
        entries = self.hass.config_entries
        if entry.options is not revision or entry.state is not ConfigEntryState.LOADED:
            raise ValueError("replacement_preview_stale")
        options = dict(revision)
        for (key,), value in changes.items():
            if key not in _FIELDS or not options.get(key):
                raise ValueError("Unknown reference")
            _validate(self.hass, key, value)
            options[key] = value

        async def commit():
            if (
                entry.options is not revision
                or entry.state is not ConfigEntryState.LOADED
                or entry.setup_lock.locked()
                or entries.async_get_entry(entry.entry_id) is not entry
            ):
                raise ValueError("replacement_preview_stale")
            for (key,), value in changes.items():
                _validate(self.hass, key, value)
            entries.async_update_entry(entry, options=options)
            saved = entry.options

            async def undo():
                if (
                    entry.options is not saved
                    or entries.async_get_entry(entry.entry_id) is not entry
                ):
                    raise ValueError("replacement_rollback_failed")
                entries.async_update_entry(entry, options=dict(revision))
                if not await entries.async_reload(entry.entry_id):
                    raise ValueError("replacement_rollback_failed")

            try:
                if (
                    not await entries.async_reload(entry.entry_id)
                    or entry.options is not saved
                ):
                    raise ValueError("replacement_failed")
            except Exception:
                try:
                    await undo()
                except Exception as err:
                    raise ValueError("replacement_rollback_failed") from err
                raise
            return undo

        return commit
