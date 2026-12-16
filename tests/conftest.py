"""Shared fixtures for Luminaire tests."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_HS_COLOR,
    ColorMode,
    LightEntity,
    LightEntityFeature,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    setup_test_component_platform,
)

from custom_components.luminaire.const import (
    CONF_HIDE_MEMBERS,
    CONF_MEMBERS,
    CONF_RETRIES,
    CONF_VERIFY_DELAY,
    DOMAIN,
)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Let Home Assistant load the integration from custom_components."""


class FakeBulb(LightEntity):
    """A bulb that can be told to ignore its next commands."""

    _attr_should_poll = False
    _attr_supported_features = LightEntityFeature.TRANSITION

    def __init__(
        self,
        name: str,
        modes: set[ColorMode],
        min_kelvin: int = 2000,
        max_kelvin: int = 6500,
    ) -> None:
        """Create the bulb, off."""
        self._attr_name = name
        self._attr_unique_id = f"fake_{name}"
        self._attr_supported_color_modes = modes
        self._attr_color_mode = next(iter(sorted(modes)))
        self._attr_min_color_temp_kelvin = min_kelvin
        self._attr_max_color_temp_kelvin = max_kelvin
        self._attr_is_on = False
        self._attr_brightness = None
        self._attr_color_temp_kelvin = None
        self._attr_hs_color = None
        self.ignore = 0
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on, unless told to ignore this command."""
        self.calls.append(("turn_on", kwargs))
        if self.ignore:
            self.ignore -= 1
            return
        self._attr_is_on = True
        if ATTR_BRIGHTNESS in kwargs:
            self._attr_brightness = kwargs[ATTR_BRIGHTNESS]
        elif self._attr_brightness is None:
            self._attr_brightness = 255
        if ATTR_COLOR_TEMP_KELVIN in kwargs:
            self._attr_color_temp_kelvin = kwargs[ATTR_COLOR_TEMP_KELVIN]
            self._attr_color_mode = ColorMode.COLOR_TEMP
        if ATTR_HS_COLOR in kwargs:
            self._attr_hs_color = kwargs[ATTR_HS_COLOR]
            self._attr_color_mode = ColorMode.HS
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off, unless told to ignore this command."""
        self.calls.append(("turn_off", kwargs))
        if self.ignore:
            self.ignore -= 1
            return
        self._attr_is_on = False
        self.async_write_ha_state()

    def force(self, is_on: bool, brightness: int | None = None) -> None:
        """Change state on its own, like a late command or a wall switch."""
        self._attr_is_on = is_on
        if brightness is not None:
            self._attr_brightness = brightness
        self.async_write_ha_state()


@pytest.fixture
def bulbs() -> dict[str, FakeBulb]:
    """Two bulbs of different brands: colour 2000-6500 K, white 2700-6500 K."""
    return {
        "left": FakeBulb(
            "Pendant left", {ColorMode.HS, ColorMode.COLOR_TEMP}, 2000, 6500
        ),
        "right": FakeBulb("Pendant right", {ColorMode.COLOR_TEMP}, 2700, 6500),
    }


MEMBERS = ["light.pendant_left", "light.pendant_right"]


async def setup_luminaire(
    hass: HomeAssistant, fake_bulbs: dict[str, FakeBulb], **options: Any
) -> MockConfigEntry:
    """Set up the bulbs and a luminaire over them."""
    setup_test_component_platform(hass, "light", list(fake_bulbs.values()))
    assert await async_setup_component(hass, "light", {"light": {"platform": "test"}})
    await hass.async_block_till_done()
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Kitchen pendant",
        data={CONF_NAME: "Kitchen pendant"},
        options={CONF_MEMBERS: MEMBERS, **options},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


@pytest.fixture
async def luminaire(hass: HomeAssistant, bulbs: dict[str, FakeBulb]) -> MockConfigEntry:
    """Set up a luminaire over the two bulbs, with fast checks."""
    return await setup_luminaire(
        hass,
        bulbs,
        **{CONF_HIDE_MEMBERS: True, CONF_VERIFY_DELAY: 0.01, CONF_RETRIES: 2},
    )
