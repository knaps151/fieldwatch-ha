"""Event entity for plate reads (mirrors the fieldwatch_plate_read bus event)."""

from __future__ import annotations

from homeassistant.components.event import EventEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, EVENT_PLATE_READ


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([FieldwatchPlateEventEntity(hass, entry)])


class FieldwatchPlateEventEntity(EventEntity):
    """Exposes plate_read as an Event entity for the UI / automations."""

    _attr_has_entity_name = True
    _attr_name = "Plate read"
    _attr_event_types = ["plate_read"]
    _attr_icon = "mdi:car-search"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_plate_read_event"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": entry.title,
            "manufacturer": "Fieldwatch",
        }
        self._unsub = None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()

        @callback
        def _on_event(event) -> None:
            data = dict(event.data or {})
            if data.get("entry_id") and data.get("entry_id") != self._entry.entry_id:
                return
            self._trigger_event("plate_read", data)
            self.async_write_ha_state()

        self._unsub = self.hass.bus.async_listen(EVENT_PLATE_READ, _on_event)

    async def async_will_remove_from_hass(self) -> None:
        if self._unsub:
            self._unsub()
            self._unsub = None
        await super().async_will_remove_from_hass()
