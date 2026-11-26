"""Poll Fieldwatch GET /api/v1/ha/state."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


class FieldwatchCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetch compact HA state from Fieldwatch."""

    def __init__(
        self,
        hass: HomeAssistant,
        *,
        base_url: str,
        scan_interval: int,
        session: aiohttp.ClientSession,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self._session = session
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
        )

    async def _async_update_data(self) -> dict[str, Any]:
        url = f"{self.base_url}/api/v1/ha/state"
        try:
            async with self._session.get(url, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                if resp.status != 200:
                    text = await resp.text()
                    raise UpdateFailed(f"Fieldwatch HTTP {resp.status}: {text[:200]}")
                data = await resp.json(content_type=None)
        except aiohttp.ClientError as err:
            raise UpdateFailed(f"Fieldwatch unreachable: {err}") from err
        if not isinstance(data, dict):
            raise UpdateFailed("Fieldwatch ha/state returned non-object JSON")
        return data

    async def async_fetch_events_since(
        self,
        since: str | None,
        *,
        event_type: str = "plate_read",
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Optional backfill via GET /api/v1/events?since=."""
        params: dict[str, str | int] = {"limit": limit, "event_type": event_type}
        if since:
            params["since"] = since
        url = f"{self.base_url}/api/v1/events"
        try:
            async with self._session.get(
                url, params=params, timeout=aiohttp.ClientTimeout(total=15)
            ) as resp:
                if resp.status != 200:
                    return []
                body = await resp.json(content_type=None)
        except aiohttp.ClientError:
            return []
        events = body.get("events") if isinstance(body, dict) else None
        return list(events) if isinstance(events, list) else []
