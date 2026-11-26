"""Fieldwatch Home Assistant integration."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    ATTR_WEBHOOK_ID,
    ATTR_WEBHOOK_URL,
    CONF_BASE_URL,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    EVENT_PLATE_READ,
)
from .coordinator import FieldwatchCoordinator
from .payload import build_plate_event_data
from .webhook import (
    async_register_fieldwatch_webhook,
    async_unregister_fieldwatch_webhook,
)

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.SENSOR,
    Platform.EVENT,
]

BACKFILL_MINUTES = 15


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Fieldwatch from a config entry."""
    hass.data.setdefault(DOMAIN, {})

    base_url = entry.data[CONF_BASE_URL]
    scan_interval = int(entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))
    session = async_get_clientsession(hass)
    coordinator = FieldwatchCoordinator(
        hass,
        base_url=base_url,
        scan_interval=scan_interval,
        session=session,
    )
    await coordinator.async_config_entry_first_refresh()

    webhook_id = entry.data.get(ATTR_WEBHOOK_ID) or entry.entry_id.replace("-", "")[:32]
    webhook_url = async_register_fieldwatch_webhook(hass, entry.entry_id, webhook_id)

    new_data = {**entry.data, ATTR_WEBHOOK_ID: webhook_id}
    hass.config_entries.async_update_entry(
        entry,
        data=new_data,
        options={**(entry.options or {}), ATTR_WEBHOOK_URL: webhook_url},
    )

    _LOGGER.info(
        "Fieldwatch webhook URL (set as Fieldwatch WEBHOOK_URL): %s",
        webhook_url,
    )
    persistent_notification.async_create(
        hass,
        (
            f"Set Fieldwatch `WEBHOOK_URL` to:\n\n`{webhook_url}`\n\n"
            f"Then restart Fieldwatch so plate sightings fire `{EVENT_PLATE_READ}`."
        ),
        title="Fieldwatch ↔ Home Assistant",
        notification_id=f"{DOMAIN}_webhook_{entry.entry_id}",
    )

    hass.data[DOMAIN][entry.entry_id] = {
        "coordinator": coordinator,
        "webhook_id": webhook_id,
        "webhook_url": webhook_url,
    }

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await _async_backfill_events(hass, entry.entry_id, coordinator)

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_backfill_events(
    hass: HomeAssistant,
    entry_id: str,
    coordinator: FieldwatchCoordinator,
) -> None:
    since = (datetime.now(timezone.utc) - timedelta(minutes=BACKFILL_MINUTES)).isoformat()
    events = await coordinator.async_fetch_events_since(since, event_type="plate_read")
    for ev in reversed(events):
        if not isinstance(ev, dict):
            continue
        data = build_plate_event_data(ev)
        data["entry_id"] = entry_id
        data["backfill"] = True
        hass.bus.async_fire(EVENT_PLATE_READ, data)


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    data = hass.data.get(DOMAIN, {}).get(entry.entry_id) or {}
    webhook_id = data.get("webhook_id") or entry.data.get(ATTR_WEBHOOK_ID)
    if webhook_id:
        async_unregister_fieldwatch_webhook(hass, webhook_id)

    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok
