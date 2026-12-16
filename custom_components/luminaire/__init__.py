"""The Luminaire integration.

A luminaire is a single Home Assistant light that drives several bulbs,
taking each bulb's capabilities into account and checking that every bulb
actually followed the command.
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

type LuminaireConfigEntry = ConfigEntry


async def async_setup_entry(hass: HomeAssistant, entry: LuminaireConfigEntry) -> bool:
    """Set up a luminaire from a config entry."""
    # Platforms (light, sensors) are added in the next releases.
    return True


async def async_unload_entry(hass: HomeAssistant, entry: LuminaireConfigEntry) -> bool:
    """Unload a luminaire config entry."""
    return True
