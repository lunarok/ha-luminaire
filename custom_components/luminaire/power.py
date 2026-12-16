"""Estimate the power drawn by a luminaire's bulbs. Pure functions."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from homeassistant.components.light import ATTR_BRIGHTNESS

from .const import (
    CONF_LUMENS,
    CONF_STANDBY_WATTS,
    CONF_WATTS,
    DEFAULT_STANDBY_WATTS,
    LED_LUMENS_PER_WATT,
)


@dataclass(frozen=True)
class PowerProfile:
    """Rated and standby power of a bulb, in watts."""

    watts: float | None
    standby: float


def power_profile(settings: Mapping[str, Any]) -> PowerProfile:
    """Return a bulb's power profile from its settings.

    The rated power comes from the watts setting, else from the light output
    at 100 lm per watt (LED); it is None when neither is known.
    """
    watts = settings.get(CONF_WATTS)
    if not watts and settings.get(CONF_LUMENS):
        watts = settings[CONF_LUMENS] / LED_LUMENS_PER_WATT
    return PowerProfile(
        watts=float(watts) if watts else None,
        standby=float(settings.get(CONF_STANDBY_WATTS, DEFAULT_STANDBY_WATTS)),
    )


def bulb_power(
    profile: PowerProfile, state: str | None, attributes: Mapping[str, Any]
) -> float:
    """Return the power of one bulb from its state.

    Off: standby power. On: standby plus the rated power above it, in
    proportion to the brightness. Unavailable or unknown: 0 (no supply).
    """
    if state == "off":
        return profile.standby
    if state != "on" or profile.watts is None:
        return 0.0
    brightness = attributes.get(ATTR_BRIGHTNESS)
    fraction = 1.0 if brightness is None else brightness / 255
    return profile.standby + max(0.0, profile.watts - profile.standby) * fraction
