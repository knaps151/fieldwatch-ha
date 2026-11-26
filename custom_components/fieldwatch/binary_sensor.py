"""Fieldwatch binary sensors (online + per-camera)."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import FieldwatchCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: FieldwatchCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]

    entities: list[BinarySensorEntity] = [
        FieldwatchOnlineBinarySensor(coordinator, entry),
    ]

    known: set[str] = set()

    def _cameras() -> list[dict]:
        data = coordinator.data or {}
        cams = data.get("cameras") or []
        return [c for c in cams if isinstance(c, dict) and c.get("id")]

    for cam in _cameras():
        cid = str(cam["id"])
        known.add(cid)
        entities.append(FieldwatchCameraBinarySensor(coordinator, entry, cid, cam))

    async_add_entities(entities)

    @callback
    def _add_new_cameras() -> None:
        new_entities: list[BinarySensorEntity] = []
        for cam in _cameras():
            cid = str(cam["id"])
            if cid in known:
                continue
            known.add(cid)
            new_entities.append(
                FieldwatchCameraBinarySensor(coordinator, entry, cid, cam)
            )
        if new_entities:
            async_add_entities(new_entities)

    entry.async_on_unload(coordinator.async_add_listener(_add_new_cameras))


class FieldwatchOnlineBinarySensor(
    CoordinatorEntity[FieldwatchCoordinator], BinarySensorEntity
):
    """True when the coordinator last poll succeeded."""

    _attr_has_entity_name = True
    _attr_name = "Online"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_icon = "mdi:lan-connect"

    def __init__(self, coordinator: FieldwatchCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_online"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": entry.title,
            "manufacturer": "Fieldwatch",
            "configuration_url": coordinator.base_url,
        }

    @property
    def is_on(self) -> bool:
        return self.coordinator.last_update_success and bool(
            (self.coordinator.data or {}).get("online", True)
        )


class FieldwatchCameraBinarySensor(
    CoordinatorEntity[FieldwatchCoordinator], BinarySensorEntity
):
    """Per-camera online = enabled and not stale."""

    _attr_has_entity_name = True
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(
        self,
        coordinator: FieldwatchCoordinator,
        entry: ConfigEntry,
        camera_id: str,
        cam: dict,
    ) -> None:
        super().__init__(coordinator)
        self._camera_id = camera_id
        name = cam.get("name") or camera_id
        self._attr_name = f"Camera {name}"
        self._attr_unique_id = f"{entry.entry_id}_camera_{camera_id}"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": entry.title,
            "manufacturer": "Fieldwatch",
            "configuration_url": coordinator.base_url,
        }

    def _cam(self) -> dict | None:
        for cam in (self.coordinator.data or {}).get("cameras") or []:
            if isinstance(cam, dict) and str(cam.get("id")) == self._camera_id:
                return cam
        return None

    @property
    def is_on(self) -> bool:
        cam = self._cam()
        if not cam:
            return False
        if not cam.get("enabled", True):
            return False
        return not bool(cam.get("stale"))

    @property
    def extra_state_attributes(self) -> dict:
        cam = self._cam() or {}
        return {
            "camera_id": self._camera_id,
            "name": cam.get("name"),
            "enabled": cam.get("enabled"),
            "last_ingest_at": cam.get("last_ingest_at"),
            "sightings_in_window": cam.get("sightings_in_window"),
            "stale": cam.get("stale"),
        }
