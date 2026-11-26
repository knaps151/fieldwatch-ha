"""Inbound webhook: Fieldwatch POST → Home Assistant event bus."""

from __future__ import annotations

import logging
from typing import Any

from aiohttp.web import Request, Response
from homeassistant.components import webhook
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.network import get_url

from .const import ATTR_WEBHOOK_ID, ATTR_WEBHOOK_URL, DOMAIN, EVENT_PLATE_READ
from .payload import build_plate_event_data

_LOGGER = logging.getLogger(__name__)

__all__ = [
    "async_register_fieldwatch_webhook",
    "async_unregister_fieldwatch_webhook",
    "build_plate_event_data",
    "webhook_url_from_entry",
]


@callback
def async_register_fieldwatch_webhook(
    hass: HomeAssistant,
    entry_id: str,
    webhook_id: str,
) -> str:
    """Register webhook and return the absolute URL to paste into Fieldwatch WEBHOOK_URL."""

    async def _handle(hass: HomeAssistant, webhook_id: str, request: Request) -> Response:
        try:
            data = await request.json()
        except Exception:  # noqa: BLE001
            _LOGGER.warning("Fieldwatch webhook received non-JSON body")
            return Response(status=400, text="expected JSON")

        if not isinstance(data, dict):
            return Response(status=400, text="expected object")

        event_type = data.get("event_type") or ""
        body = data.get("payload") if isinstance(data.get("payload"), dict) else {}
        # Accept plate_read; also accept any event that carries plate_text
        if event_type != "plate_read" and not body.get("plate_text"):
            return Response(status=204)

        event_data = build_plate_event_data(data)
        event_data["entry_id"] = entry_id
        hass.bus.async_fire(EVENT_PLATE_READ, event_data)
        _LOGGER.debug(
            "Fired %s for plate=%s camera=%s",
            EVENT_PLATE_READ,
            event_data.get("plate"),
            event_data.get("camera_id"),
        )
        return Response(status=200, text="ok")

    webhook.async_register(
        hass,
        DOMAIN,
        "Fieldwatch plate events",
        webhook_id,
        _handle,
    )

    path = f"/api/webhook/{webhook_id}"
    try:
        base = get_url(hass, prefer_external=False, allow_cloud=False)
        url = f"{base.rstrip('/')}{path}"
    except Exception:  # noqa: BLE001
        url = path
    return url


@callback
def async_unregister_fieldwatch_webhook(hass: HomeAssistant, webhook_id: str) -> None:
    webhook.async_unregister(hass, webhook_id)


def webhook_url_from_entry(hass: HomeAssistant, entry) -> str | None:
    """Return stored or reconstructed webhook URL for UI/docs."""
    opts = entry.options or {}
    if opts.get(ATTR_WEBHOOK_URL):
        return str(opts[ATTR_WEBHOOK_URL])
    wid = (entry.data or {}).get(ATTR_WEBHOOK_ID) or opts.get(ATTR_WEBHOOK_ID)
    if not wid:
        return None
    path = f"/api/webhook/{wid}"
    try:
        base = get_url(hass, prefer_external=False, allow_cloud=False)
        return f"{base.rstrip('/')}{path}"
    except Exception:  # noqa: BLE001
        return path
