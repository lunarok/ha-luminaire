"""Pure computations: luminaire capabilities and the command for each bulb.

Nothing here talks to Home Assistant, so it is easy to test.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_HS_COLOR,
    ATTR_MAX_COLOR_TEMP_KELVIN,
    ATTR_MIN_COLOR_TEMP_KELVIN,
    ATTR_SUPPORTED_COLOR_MODES,
    ATTR_TRANSITION,
    ColorMode,
)

from .const import BRIGHTNESS_TOLERANCE

COLOR_MODES = {
    ColorMode.HS,
    ColorMode.XY,
    ColorMode.RGB,
    ColorMode.RGBW,
    ColorMode.RGBWW,
}
DIMMABLE_MODES = COLOR_MODES | {
    ColorMode.BRIGHTNESS,
    ColorMode.COLOR_TEMP,
    ColorMode.WHITE,
}


@dataclass(frozen=True)
class MemberCapabilities:
    """What one bulb can do, read from its state attributes."""

    dimmable: bool = False
    color_temp: bool = False
    color: bool = False
    min_kelvin: int | None = None
    max_kelvin: int | None = None

    @classmethod
    def from_attributes(cls, attributes: Mapping[str, Any]) -> MemberCapabilities:
        """Build the capabilities from a light's state attributes."""
        modes = {
            ColorMode(mode) for mode in attributes.get(ATTR_SUPPORTED_COLOR_MODES) or ()
        }
        color_temp = ColorMode.COLOR_TEMP in modes
        return cls(
            dimmable=bool(modes & DIMMABLE_MODES),
            color_temp=color_temp,
            color=bool(modes & COLOR_MODES),
            min_kelvin=attributes.get(ATTR_MIN_COLOR_TEMP_KELVIN)
            if color_temp
            else None,
            max_kelvin=attributes.get(ATTR_MAX_COLOR_TEMP_KELVIN)
            if color_temp
            else None,
        )


@dataclass(frozen=True)
class LuminaireCapabilities:
    """What the luminaire announces, from the capabilities of its bulbs."""

    color_modes: frozenset[ColorMode]
    min_kelvin: int | None
    max_kelvin: int | None

    @classmethod
    def combine(cls, members: Iterable[MemberCapabilities]) -> LuminaireCapabilities:
        """Combine the bulbs: the colour temperature range is the intersection.

        If the ranges do not overlap at all, the union is used instead and each
        bulb is clamped to its own range.
        """
        members = list(members)
        ct_members = [
            m for m in members if m.color_temp and m.min_kelvin and m.max_kelvin
        ]
        modes: set[ColorMode] = set()
        if any(m.color for m in members):
            modes.add(ColorMode.HS)
        if ct_members:
            modes.add(ColorMode.COLOR_TEMP)
        if not modes:
            modes.add(
                ColorMode.BRIGHTNESS
                if any(m.dimmable for m in members)
                else ColorMode.ONOFF
            )
        min_kelvin = max_kelvin = None
        if ct_members:
            low = max(m.min_kelvin for m in ct_members)  # type: ignore[type-var]
            high = min(m.max_kelvin for m in ct_members)  # type: ignore[type-var]
            if low > high:
                low = min(m.min_kelvin for m in ct_members)  # type: ignore[type-var]
                high = max(m.max_kelvin for m in ct_members)  # type: ignore[type-var]
            min_kelvin, max_kelvin = low, high
        return cls(frozenset(modes), min_kelvin, max_kelvin)


@dataclass
class Target:
    """The state asked of the luminaire."""

    is_on: bool = False
    brightness: int = 255
    color_mode: ColorMode | None = None
    color_temp_kelvin: int | None = None
    hs_color: tuple[float, float] | None = None


@dataclass(frozen=True)
class MemberCommand:
    """The service call for one bulb, and what to check afterwards."""

    service: str
    data: dict[str, Any] = field(default_factory=dict)
    expected_on: bool = False
    expected_brightness: int | None = None

    def matches(self, state: str, attributes: Mapping[str, Any]) -> bool:
        """Tell whether a bulb's state shows that it followed this command."""
        if (state == "on") != self.expected_on:
            return False
        if self.expected_on and self.expected_brightness is not None:
            brightness = attributes.get(ATTR_BRIGHTNESS)
            if brightness is None:
                return False
            return abs(brightness - self.expected_brightness) <= BRIGHTNESS_TOLERANCE
        return True


def member_command(
    target: Target,
    member: MemberCapabilities,
    level: float | None = 1.0,
    transition: float | None = None,
) -> MemberCommand:
    """Return the command that brings one bulb to the luminaire's target.

    level is the bulb's share from the distribution (0-1); None turns it off.
    """
    data: dict[str, Any] = {}
    if transition is not None:
        data[ATTR_TRANSITION] = transition
    if not target.is_on or level is None:
        return MemberCommand("turn_off", data, expected_on=False)

    brightness: int | None = None
    if member.dimmable:
        brightness = max(1, min(255, round(level * 255)))
        data[ATTR_BRIGHTNESS] = brightness

    if target.color_mode == ColorMode.HS and target.hs_color is not None:
        if member.color:
            data[ATTR_HS_COLOR] = target.hs_color
    elif target.color_temp_kelvin is not None and (member.color_temp or member.color):
        kelvin = target.color_temp_kelvin
        if member.color_temp and member.min_kelvin and member.max_kelvin:
            kelvin = max(member.min_kelvin, min(member.max_kelvin, kelvin))
        data[ATTR_COLOR_TEMP_KELVIN] = kelvin

    return MemberCommand(
        "turn_on", data, expected_on=True, expected_brightness=brightness
    )
