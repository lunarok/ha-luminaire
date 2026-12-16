"""Tests for the diagnostics."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.luminaire.diagnostics import async_get_config_entry_diagnostics

from .conftest import MEMBERS


async def test_diagnostics(hass: HomeAssistant, luminaire: MockConfigEntry) -> None:
    """Diagnostics hold the options, the bulbs and the controller state."""
    result = await async_get_config_entry_diagnostics(hass, luminaire)
    assert result["options"]["members"] == MEMBERS
    assert set(result["members"]) == set(MEMBERS)
    assert result["members"][MEMBERS[1]]["max_color_temp_kelvin"] == 6500
    assert result["controller"]["capabilities"]["min_kelvin"] == 2700
    assert result["controller"]["desynced"] == {}
