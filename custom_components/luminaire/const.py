"""Constants for the Luminaire integration."""

from typing import Final

DOMAIN: Final = "luminaire"

CONF_MEMBERS: Final = "members"
CONF_HIDE_MEMBERS: Final = "hide_members"
CONF_VERIFY_DELAY: Final = "verify_delay"
CONF_RETRIES: Final = "retries"

DEFAULT_HIDE_MEMBERS: Final = True
DEFAULT_VERIFY_DELAY: Final = 5.0
DEFAULT_RETRIES: Final = 2

MIN_MEMBERS: Final = 2

# A member is on target when its brightness is within this many steps (0-255).
BRIGHTNESS_TOLERANCE: Final = 5
# Lowest brightness sent to a member that should be on (1 % of 255).
MIN_MEMBER_BRIGHTNESS: Final = 3
# After a command, a member state that contradicts it is corrected for this long
# (on top of the verification delay), for late commands that arrive out of order.
LATE_STATE_WINDOW: Final = 30.0

EVENT_MEMBER_DESYNCED: Final = "luminaire_member_desynced"
EVENT_MEMBER_RESYNCED: Final = "luminaire_member_resynced"

SERVICE_RESYNC: Final = "resync"

DOCS_URL: Final = (
    "https://github.com/lunarok/ha-luminaire/blob/main/docs/{language}/README.md"
)
DOCS_LANGUAGES: Final = ("en", "fr")
