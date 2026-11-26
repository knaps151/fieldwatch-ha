# Fieldwatch for Home Assistant

Custom integration that connects [Fieldwatch](https://github.com/jonoclark/fieldwatch) (local parking vision) to Home Assistant.

**Requires Fieldwatch ≥ 0.1.4** with `GET /api/v1/ha/state`.

## Install

### HACS (recommended)

1. HACS → Custom repositories → add this repo as type **Integration**
2. Install **Fieldwatch**
3. Restart Home Assistant
4. Settings → Devices & services → Add integration → **Fieldwatch**
5. Enter your Fieldwatch LAN URL (e.g. `http://192.168.1.50:8080`)

### Manual

Copy `custom_components/fieldwatch` into your HA `config/custom_components/` folder and restart.

## Wire realtime plate events

On setup, the integration registers an HA webhook and shows a persistent notification with the URL.

1. Copy that URL into Fieldwatch `.env` as `WEBHOOK_URL=...`
2. Restart Fieldwatch (`./scripts/run-mac.sh` or Docker)
3. New `plate_read` posts fire the Home Assistant event `fieldwatch_plate_read`

## Entities

| Entity | Meaning |
|--------|---------|
| `binary_sensor.*_online` | Fieldwatch poll succeeded |
| `binary_sensor.*_camera_*` | Camera enabled and not stale (24h) |
| `sensor.*_last_plate` | Latest plate (+ camera, facing, DVLA summary attrs) |
| `sensor.*_unique_plates_today` | Rolling 1-day unique plates |
| `sensor.*_visits_today` | Visit count (30‑min gap estimate) |
| `sensor.*_on_site_count` | Open visits (seen within ~30 min) |
| `event.*_plate_read` | Event entity mirroring bus events |

## Example automation (mobile notify)

```yaml
alias: Fieldwatch plate seen
mode: queued
trigger:
  - platform: event
    event_type: fieldwatch_plate_read
condition:
  - condition: template
    value_template: "{{ trigger.event.data.backfill is not true }}"
action:
  - service: notify.mobile_app_your_phone
    data:
      title: "Plate {{ trigger.event.data.plate }}"
      message: >
        {{ trigger.event.data.message or trigger.event.data.dvla_summary or 'Sighting' }}
        ({{ trigger.event.data.camera_name or trigger.event.data.camera_id }})
```

## Fieldwatch API contract

Polled every 30s (configurable):

- `GET {base}/api/v1/ha/state`
- `GET {base}/api/v1/events?since=&event_type=plate_read` (15‑min backfill on reload)

Webhook body (from Fieldwatch) includes `camera_id`, `camera_name`, `event_type`, `payload.plate_text`, optional `parking_pose` / `dvla`.

## Licence

Apache-2.0
