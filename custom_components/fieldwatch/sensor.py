"""Fieldwatch sensors."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import FieldwatchCoordinator

SENSORS: tuple[SensorEntityDescription, ...] = (
    SensorEntityDescription(
        key="last_plate",
        translation_key="last_plate",
        name="Last plate",
        icon="mdi:car-info",
    ),
    SensorEntityDescription(
        key="unique_plates_today",
        translation_key="unique_plates_today",
        name="Unique plates today",
        icon="mdi:counter",
        native_unit_of_measurement="plates",
    ),
    SensorEntityDescription(
        key="visits_today",
        translation_key="visits_today",
        name="Visits today",
        icon="mdi:car-clock",
        native_unit_of_measurement="visits",
    ),
    SensorEntityDescription(
        key="on_site_count",
        translation_key="on_site_count",
        name="On site (estimate)",
        icon="mdi:parking",
        native_unit_of_measurement="vehicles",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: FieldwatchCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(
        FieldwatchSensor(coordinator, entry, description) for description in SENSORS
    )


class FieldwatchSensor(CoordinatorEntity[FieldwatchCoordinator], SensorEntity):
    """Sensor backed by /api/v1/ha/state."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: FieldwatchCoordinator,
        entry: ConfigEntry,
        description: SensorEntityDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": entry.title,
            "manufacturer": "Fieldwatch",
            "model": "Parking vision",
            "sw_version": (coordinator.data or {}).get("version"),
            "configuration_url": coordinator.base_url,
        }

    @property
    def native_value(self) -> Any:
        data = self.coordinator.data or {}
        key = self.entity_description.key
        if key == "last_plate":
            last = data.get("last_plate_read") or {}
            return last.get("display_plate") or last.get("plate") or None
        if key == "unique_plates_today":
            return (data.get("activity") or {}).get("unique_plates", 0)
        if key == "visits_today":
            return (data.get("activity") or {}).get("visits", 0)
        if key == "on_site_count":
            return data.get("on_site_count", 0)
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        data = self.coordinator.data or {}
        key = self.entity_description.key
        if key == "last_plate":
            last = data.get("last_plate_read") or {}
            return {
                "plate": last.get("plate"),
                "camera_id": last.get("camera_id"),
                "camera_name": last.get("camera_name"),
                "seen_at": last.get("seen_at"),
                "message": last.get("message"),
                "dvla_summary": last.get("dvla_summary"),
                "facing": last.get("facing"),
                "parked": last.get("parked"),
                "event_id": last.get("event_id"),
            }
        if key == "on_site_count":
            return {"vehicles": data.get("on_site_estimate") or []}
        if key in {"unique_plates_today", "visits_today"}:
            activity = data.get("activity") or {}
            return {
                "parked_seconds": activity.get("parked_seconds"),
                "front_seconds": activity.get("front_seconds"),
                "rear_seconds": activity.get("rear_seconds"),
                "period_days": activity.get("period_days"),
            }
        return None

    @callback
    def _handle_coordinator_update(self) -> None:
        version = (self.coordinator.data or {}).get("version")
        if version and self.device_info:
            self._attr_device_info = {**self._attr_device_info, "sw_version": version}
        super()._handle_coordinator_update()
