"""Pure helpers for Fieldwatch webhook / event JSON (no Home Assistant imports)."""

from __future__ import annotations

from typing import Any


def build_plate_event_data(payload: dict[str, Any]) -> dict[str, Any]:
    """Normalise Fieldwatch webhook / event JSON into bus event data."""
    body = payload.get("payload") if isinstance(payload.get("payload"), dict) else {}
    pose = body.get("parking_pose") if isinstance(body.get("parking_pose"), dict) else {}
    dvla = body.get("dvla") if isinstance(body.get("dvla"), dict) else {}
    plate = body.get("plate_text") or payload.get("plate") or ""
    return {
        "event_id": payload.get("event_id"),
        "event_type": payload.get("event_type") or "plate_read",
        "plate": plate,
        "message": payload.get("message"),
        "timestamp": payload.get("timestamp") or payload.get("seen_at"),
        "camera_id": payload.get("camera_id"),
        "camera_name": payload.get("camera_name"),
        "source_id": payload.get("source_id"),
        "facing": pose.get("visible_plate_end") or body.get("visible_plate_end"),
        "parked": pose.get("parked"),
        "dvla_summary": dvla.get("summary"),
        "raw_payload": body,
    }
