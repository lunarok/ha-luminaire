"""Diagnostics for the Luminaire integration."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from . import LuminaireConfigEntry

MEMBER_ATTRIBUTES = (
    "supported_color_modes",
    "color_mode",
    "brightness",
    "color_temp_kelvin",
    "min_color_temp_kelvin",
    "max_color_temp_kelvin",
    "hs_color",
)


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: LuminaireConfigEntry
) -> dict[str, Any]:
    """Return the luminaire settings, its bulbs and the sync state."""
    controller = entry.runtime_data
    members = {}
    for member in controller.members:
        state = hass.states.get(member)
        members[member] = (
            None
            if state is None
            else {
                "state": state.state,
                **{
                    k: state.attributes[k]
                    for k in MEMBER_ATTRIBUTES
                    if k in state.attributes
                },
            }
        )
    return {
        "options": dict(entry.options),
        "members": members,
        "controller": controller.diagnostics(),
    }
