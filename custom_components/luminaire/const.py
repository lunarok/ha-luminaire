"""Constants for the Luminaire integration."""

from typing import Final

DOMAIN: Final = "luminaire"

CONF_MEMBERS: Final = "members"
CONF_HIDE_MEMBERS: Final = "hide_members"
CONF_VERIFY_DELAY: Final = "verify_delay"
CONF_RETRIES: Final = "retries"
CONF_DISTRIBUTION: Final = "distribution"
CONF_LOW_LEVEL: Final = "low_level"
CONF_BULBS: Final = "bulbs"
CONF_BULB: Final = "bulb"
CONF_LUMENS: Final = "lumens"
CONF_WATTS: Final = "watts"
CONF_MIN_LEVEL: Final = "min_level"
CONF_GAMMA: Final = "gamma"
CONF_KELVIN_OFFSET: Final = "kelvin_offset"
CONF_NO_TRANSITION_ON: Final = "no_transition_on"
CONF_START_LEVEL: Final = "start_level"
CONF_STANDBY_WATTS: Final = "standby_watts"
CONF_WARM_OFFSET: Final = "warm_offset"
CONF_COOL_OFFSET: Final = "cool_offset"
CONF_REAL_MIN_KELVIN: Final = "real_min_kelvin"
CONF_REAL_MAX_KELVIN: Final = "real_max_kelvin"
CONF_BULB_VERIFY_DELAY: Final = "bulb_verify_delay"
# The two points of the two-point temperature correction.
WARM_POINT_KELVIN: Final = 2700
COOL_POINT_KELVIN: Final = 5000
# Learned response time: samples kept, margin over the median, upper bound.
RESPONSE_SAMPLES: Final = 20
RESPONSE_MIN_SAMPLES: Final = 3
RESPONSE_MARGIN: Final = 1.5
RESPONSE_MAX_DELAY: Final = 60.0
# A bulb that reports a temperature this far from the one sent is noted.
KELVIN_MISMATCH: Final = 150
CONF_ESTIMATE_POWER: Final = "estimate_power"
CONF_EXTERNAL_CHANGES: Final = "external_changes"
CONF_MAX_UNAVAILABLE: Final = "max_unavailable"
CONF_TEMPERATURE_RANGE: Final = "temperature_range"
CONF_WHITE_IN_COLOR: Final = "white_in_color"
CONF_GROUP: Final = "group"
CONF_CONFIRM: Final = "confirm"
CONF_TAKEOVER: Final = "takeover"
CONF_AREA: Final = "area"
CONF_DEVICE_NAME: Final = "device_name"
CONF_RADIO_GROUP: Final = "radio_group"

DEFAULT_HIDE_MEMBERS: Final = True
DEFAULT_VERIFY_DELAY: Final = 5.0
DEFAULT_RETRIES: Final = 2
DEFAULT_DISTRIBUTION: Final = "auto"
DEFAULT_LOW_LEVEL: Final = True
DEFAULT_MIN_LEVEL: Final = 1.0
DEFAULT_GAMMA: Final = 1.0
DEFAULT_STANDBY_WATTS: Final = 0.5
DEFAULT_ESTIMATE_POWER: Final = True
EXTERNAL_RESTORE: Final = "restore"
EXTERNAL_FOLLOW: Final = "follow"
EXTERNAL_IGNORE: Final = "ignore"
EXTERNAL_CHANGES: Final = (EXTERNAL_RESTORE, EXTERNAL_FOLLOW, EXTERNAL_IGNORE)
DEFAULT_EXTERNAL_CHANGES: Final = EXTERNAL_RESTORE
RANGE_INTERSECTION: Final = "intersection"
RANGE_UNION: Final = "union"
RANGE_UNION_WHITE: Final = "union_white"
TEMPERATURE_RANGES: Final = (RANGE_INTERSECTION, RANGE_UNION, RANGE_UNION_WHITE)
DEFAULT_TEMPERATURE_RANGE: Final = RANGE_INTERSECTION
WHITE_IN_COLOR_TEMPERATURE: Final = "temperature"
WHITE_IN_COLOR_OFF: Final = "off"
WHITE_IN_COLOR: Final = (WHITE_IN_COLOR_TEMPERATURE, WHITE_IN_COLOR_OFF)
DEFAULT_WHITE_IN_COLOR: Final = WHITE_IN_COLOR_TEMPERATURE
# Pause between the start level and the target level, so bulbs see two commands.
START_LEVEL_DELAY: Final = 0.5
# Light output of a LED bulb per watt, used when only the power is known.
LED_LUMENS_PER_WATT: Final = 100.0

MIN_MEMBERS: Final = 2

# A member is on target when its brightness is within this many steps (0-255).
BRIGHTNESS_TOLERANCE: Final = 5
# After a command, a member state that contradicts it is corrected for this long
# (on top of the verification delay), for late commands that arrive out of order.
LATE_STATE_WINDOW: Final = 30.0

EVENT_MEMBER_DESYNCED: Final = "luminaire_member_desynced"
EVENT_MEMBER_RESYNCED: Final = "luminaire_member_resynced"

SERVICE_RESYNC: Final = "resync"
SERVICE_SET_MEMBER_LEVEL: Final = "set_member_level"
SERVICE_IDENTIFY: Final = "identify"
ATTR_MEMBER: Final = "member"
# identify: how many times a bulb blinks, and how long each half lasts (s).
IDENTIFY_BLINKS: Final = 3
IDENTIFY_HALF_PERIOD: Final = 0.6
SEND_GROUP: Final = "group"
SEND_UNICAST: Final = "unicast"

DOCS_URL: Final = (
    "https://github.com/lunarok/ha-luminaire/blob/main/docs/{language}/README.md"
)
DOCS_LANGUAGES: Final = ("en", "fr")
