"""Tests for the pure computations."""

from __future__ import annotations

from homeassistant.components.light import ColorMode

from custom_components.luminaire.model import (
    LuminaireCapabilities,
    MemberCapabilities,
    MemberCommand,
    Target,
    member_command,
)

COLOUR = MemberCapabilities(
    dimmable=True, color_temp=True, color=True, min_kelvin=2000, max_kelvin=6500
)
WHITE = MemberCapabilities(
    dimmable=True, color_temp=True, min_kelvin=2700, max_kelvin=6500
)
DIMMER = MemberCapabilities(dimmable=True)
SWITCH = MemberCapabilities()


def test_from_attributes() -> None:
    """Capabilities are read from a light's attributes."""
    caps = MemberCapabilities.from_attributes(
        {
            "supported_color_modes": ["color_temp", "xy"],
            "min_color_temp_kelvin": 2200,
            "max_color_temp_kelvin": 6500,
        }
    )
    assert caps == MemberCapabilities(True, True, True, 2200, 6500)
    assert MemberCapabilities.from_attributes({}) == SWITCH


def test_intersection_of_ranges() -> None:
    """The luminaire range is where every bulb can go."""
    caps = LuminaireCapabilities.combine([COLOUR, WHITE, DIMMER])
    assert caps.color_modes == {ColorMode.HS, ColorMode.COLOR_TEMP}
    assert (caps.min_kelvin, caps.max_kelvin) == (2700, 6500)


def test_disjoint_ranges_fall_back_to_union() -> None:
    """Ranges that do not overlap give the union rather than nothing."""
    warm = MemberCapabilities(
        dimmable=True, color_temp=True, min_kelvin=2000, max_kelvin=3000
    )
    cool = MemberCapabilities(
        dimmable=True, color_temp=True, min_kelvin=4000, max_kelvin=6500
    )
    caps = LuminaireCapabilities.combine([warm, cool])
    assert (caps.min_kelvin, caps.max_kelvin) == (2000, 6500)


def test_simple_modes() -> None:
    """Without colour, the luminaire is dimmable or on/off."""
    assert LuminaireCapabilities.combine([DIMMER, SWITCH]).color_modes == {
        ColorMode.BRIGHTNESS
    }
    assert LuminaireCapabilities.combine([SWITCH]).color_modes == {ColorMode.ONOFF}


def test_commands() -> None:
    """Each bulb gets what it can do, clamped to its range."""
    target = Target(
        is_on=True,
        brightness=1,
        color_mode=ColorMode.COLOR_TEMP,
        color_temp_kelvin=2000,
    )
    white = member_command(target, WHITE, level=0.01, transition=2)
    assert white == MemberCommand(
        "turn_on",
        {"transition": 2, "brightness": 3, "color_temp_kelvin": 2700},
        expected_on=True,
        expected_brightness=3,
    )
    assert member_command(target, SWITCH).data == {}
    assert member_command(Target(is_on=False), COLOUR).service == "turn_off"
    # Turned off by the low level mode.
    assert member_command(target, COLOUR, level=None).service == "turn_off"

    hs = Target(is_on=True, brightness=128, color_mode=ColorMode.HS, hs_color=(30, 50))
    assert member_command(hs, COLOUR).data["hs_color"] == (30, 50)
    assert "hs_color" not in member_command(hs, WHITE).data


def test_matches() -> None:
    """A bulb is on target within the brightness tolerance."""
    command = MemberCommand("turn_on", expected_on=True, expected_brightness=100)
    assert command.matches("on", {"brightness": 104})
    assert not command.matches("on", {"brightness": 120})
    assert not command.matches("off", {})
    assert MemberCommand("turn_off").matches("off", {})
