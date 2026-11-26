"""Constants for the Fieldwatch Home Assistant integration."""

DOMAIN = "fieldwatch"

CONF_BASE_URL = "base_url"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_SCAN_INTERVAL = 30
MIN_SCAN_INTERVAL = 10
MAX_SCAN_INTERVAL = 600

# Fired on the Home Assistant event bus for realtime plate sightings.
EVENT_PLATE_READ = "fieldwatch_plate_read"

# Persistent notification / options key for the inbound webhook path.
ATTR_WEBHOOK_ID = "webhook_id"
ATTR_WEBHOOK_URL = "webhook_url"

# Minimum Fieldwatch API this integration expects.
MIN_FIELDWATCH_VERSION = "0.1.4"
