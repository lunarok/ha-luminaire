"""Tests for the pure computations."""

from __future__ import annotations

from homeassistant.components.light import ColorMode

from custom_components.luminaire.model import (
    BulbTuning,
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


def test_tuning() -> None:
    """Temperature offset, no transition and start level apply per bulb."""
    target = Target(
        is_on=True,
        brightness=25,
        color_mode=ColorMode.COLOR_TEMP,
        color_temp_kelvin=3000,
    )
    offset = member_command(
        target, WHITE, 0.1, 2, BulbTuning(kelvin_offset=-200), is_on=True
    )
    assert offset.data["color_temp_kelvin"] == 2800

    no_transition = BulbTuning(no_transition_on=True)
    assert (
        "transition"
        not in member_command(target, WHITE, 0.1, 2, no_transition, False).data
    )
    # Already on: the transition is kept.
    assert (
        member_command(target, WHITE, 0.1, 2, no_transition, True).data["transition"]
        == 2
    )

    start = BulbTuning(start_level=0.3)
    command = member_command(target, WHITE, 0.1, 2, start, is_on=False)
    assert command.start_data == {"brightness": 76, "color_temp_kelvin": 3000}
    assert command.data == {
        "transition": 2,
        "brightness": 26,
        "color_temp_kelvin": 3000,
    }
    # Not needed when the bulb is on, or when the target is above the start level.
    assert member_command(target, WHITE, 0.1, 2, start, is_on=True).start_data is None
    assert member_command(target, WHITE, 0.5, 2, start, is_on=False).start_data is None


def test_union_and_colour() -> None:
    """Union widens the range; colour bulbs reach the ends with a colour."""
    caps = LuminaireCapabilities.combine([COLOUR, WHITE], union=True)
    assert (caps.min_kelvin, caps.max_kelvin) == (2000, 6500)

    colour_ct = MemberCapabilities(
        dimmable=True, color_temp=True, color=True, min_kelvin=2700, max_kelvin=6500
    )
    warm = Target(is_on=True, color_mode=ColorMode.COLOR_TEMP, color_temp_kelvin=2000)
    data = member_command(warm, colour_ct).data
    assert "color_temp_kelvin" not in data
    x, _y = data["xy_color"]
    assert x > 0.5  # warm, reddish
    assert member_command(warm, WHITE).data["color_temp_kelvin"] == 2700


def test_white_bulbs_in_colour_mode() -> None:
    """White bulbs get the closest temperature, or are turned off."""
    orange = Target(is_on=True, color_mode=ColorMode.HS, hs_color=(30, 60))
    kelvin = member_command(orange, WHITE).data["color_temp_kelvin"]
    assert 2700 <= kelvin < 4000
    assert member_command(orange, WHITE, white_in_color="off").service == "turn_off"
    assert member_command(orange, COLOUR, white_in_color="off").service == "turn_on"


def test_two_point_offset() -> None:
    """The correction goes from the warm to the cool offset between the points."""
    tuning = BulbTuning(kelvin_offset=-100, warm_offset=-700, cool_offset=-200)
    assert tuning.offset_at(2200) == -700
    assert tuning.offset_at(2700) == -700
    assert tuning.offset_at(3850) == -450
    assert tuning.offset_at(5000) == -200
    assert tuning.offset_at(6500) == -200
    # A missing point falls back to the single offset.
    assert BulbTuning(kelvin_offset=-100, warm_offset=-700).offset_at(6000) == -100
    assert BulbTuning(kelvin_offset=-300).offset_at(4000) == -300


def test_keep_white() -> None:
    """With keep_white, a colour bulb is clamped instead of switched to xy."""
    colour_warm_limit = MemberCapabilities(
        dimmable=True, color_temp=True, color=True, min_kelvin=2700, max_kelvin=6500
    )
    target = Target(is_on=True, color_mode=ColorMode.COLOR_TEMP, color_temp_kelvin=2200)
    command = member_command(target, colour_warm_limit, 0.5)
    assert "xy_color" in command.data
    command = member_command(target, colour_warm_limit, 0.5, keep_white=True)
    assert "xy_color" not in command.data
    assert command.data["color_temp_kelvin"] == 2700
