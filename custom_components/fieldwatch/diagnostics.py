"""Diagnostics for Fieldwatch config entries."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import ATTR_WEBHOOK_URL, CONF_BASE_URL, DOMAIN


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    data = hass.data.get(DOMAIN, {}).get(entry.entry_id) or {}
    coordinator = data.get("coordinator")
    state = coordinator.data if coordinator else None
    return {
        "base_url": entry.data.get(CONF_BASE_URL),
        "webhook_url": (entry.options or {}).get(ATTR_WEBHOOK_URL),
        "last_update_success": getattr(coordinator, "last_update_success", None),
        "ha_state_keys": sorted(state.keys()) if isinstance(state, dict) else None,
        "camera_count": len((state or {}).get("cameras") or []) if isinstance(state, dict) else 0,
        "on_site_count": (state or {}).get("on_site_count") if isinstance(state, dict) else None,
        "fieldwatch_version": (state or {}).get("version") if isinstance(state, dict) else None,
    }
