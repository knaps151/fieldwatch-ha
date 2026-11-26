"""Unit tests for Fieldwatch payload normalisation (no Home Assistant)."""

import importlib.util
from pathlib import Path

PAYLOAD_PATH = (
    Path(__file__).resolve().parents[1]
    / "custom_components"
    / "fieldwatch"
    / "payload.py"
)


def _load_payload():
    spec = importlib.util.spec_from_file_location("fieldwatch_payload", PAYLOAD_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_build_plate_event_data_from_webhook():
    build = _load_payload().build_plate_event_data
    data = build(
        {
            "event_id": "e1",
            "event_type": "plate_read",
            "message": "Plate read: DU74 ECC — VW TIGUAN",
            "timestamp": "2026-11-26T11:00:00+00:00",
            "source_id": "ftp:driveway:still.jpg",
            "camera_id": "driveway",
            "camera_name": "Driveway",
            "payload": {
                "plate_text": "DU74ECC",
                "parking_pose": {"parked": True, "visible_plate_end": "rear"},
                "dvla": {"summary": "VW TIGUAN"},
            },
        }
    )
    assert data["plate"] == "DU74ECC"
    assert data["camera_id"] == "driveway"
    assert data["camera_name"] == "Driveway"
    assert data["facing"] == "rear"
    assert data["parked"] is True
    assert data["dvla_summary"] == "VW TIGUAN"


def test_build_plate_event_data_from_store_event():
    build = _load_payload().build_plate_event_data
    data = build(
        {
            "event_id": "e2",
            "event_type": "plate_read",
            "timestamp": "2026-11-26T11:01:00+00:00",
            "camera_id": "doorbell",
            "payload": {"plate_text": "MK22PCY", "visible_plate_end": "front"},
        }
    )
    assert data["plate"] == "MK22PCY"
    assert data["facing"] == "front"
