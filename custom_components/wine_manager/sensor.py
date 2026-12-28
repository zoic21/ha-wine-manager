"""Bottle counts for the whole cellar."""

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import async_track_time_change

from . import DOMAIN

ICONS = {
    "total": "mdi:bottle-wine-outline",
    "priority": "mdi:clock-outline",
    "ready": "mdi:check-circle-outline",
    "keep": "mdi:timer-sand",
}


async def async_setup_entry(hass, entry, async_add_entities):
    """Expose the cellar as one Home Assistant service device."""
    cellar = entry.runtime_data
    device = DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name=entry.title,
        entry_type=DeviceEntryType.SERVICE,
    )

    @callback
    def midnight(now):
        # Drinking windows change once a year, even without a stock movement.
        if now.month == 1 and now.day == 1:
            cellar.publish(now)

    entry.async_on_unload(
        async_track_time_change(hass, midnight, hour=0, minute=0, second=0)
    )
    async_add_entities(BottleSensor(cellar, device, key) for key in ICONS)


class BottleSensor(SensorEntity):
    """A read-only count from the last confirmed inventory."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, cellar, device, key):
        self._cellar = cellar
        self._attr_device_info = device
        self._attr_unique_id = f"{cellar.entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_icon = ICONS[key]

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self._attr_native_value = self._cellar.counts[self.translation_key]
        self.async_on_remove(
            async_dispatcher_connect(self.hass, self._cellar.signal, self._update_count)
        )

    @callback
    def _update_count(self, _snapshot):
        count = self._cellar.counts[self.translation_key]
        if count != self.native_value:
            self._attr_native_value = count
            self.async_write_ha_state()
