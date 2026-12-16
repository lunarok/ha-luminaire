"""Tests for the power and energy estimates."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.luminaire.power import PowerProfile, bulb_power, power_profile

from .conftest import MEMBERS, FakeBulb, setup_luminaire

POWER = "sensor.kitchen_pendant_power"
ENERGY = "sensor.kitchen_pendant_energy"


def test_profile() -> None:
    """Watts come from the setting, else from the light output."""
    assert power_profile({"watts": 9}) == PowerProfile(9.0, 0.5)
    assert power_profile({"lumens": 600, "standby_watts": 0.3}) == PowerProfile(
        6.0, 0.3
    )
    assert power_profile({}) == PowerProfile(None, 0.5)


@pytest.mark.parametrize(
    ("state", "brightness", "expected"),
    [
        ("off", None, 0.5),
        ("on", 255, 9.0),
        ("on", 51, 0.5 + 8.5 * 0.2),
        ("unavailable", None, 0),
    ],
)
def test_bulb_power(state: str, brightness: int | None, expected: float) -> None:
    """Standby when off, linear above standby when on, nothing when unavailable."""
    attributes = {} if brightness is None else {"brightness": brightness}
    assert bulb_power(PowerProfile(9.0, 0.5), state, attributes) == pytest.approx(
        expected
    )


async def test_sensors(
    hass: HomeAssistant, bulbs: dict[str, FakeBulb], freezer: FrozenDateTimeFactory
) -> None:
    """Power follows the bulbs, energy adds it up over time."""
    await setup_luminaire(
        hass,
        bulbs,
        verify_delay=0.01,
        bulbs={MEMBERS[0]: {"watts": 9}, MEMBERS[1]: {"watts": 6, "standby_watts": 0}},
    )
    assert float(hass.states.get(POWER).state) == 0.5
    assert hass.states.get(POWER).attributes["bulbs_without_power"] == []

    bulbs["left"].force(True, 255)
    bulbs["right"].force(True, 255)
    await hass.async_block_till_done()
    assert float(hass.states.get(POWER).state) == 15.0

    freezer.tick(timedelta(hours=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert float(hass.states.get(ENERGY).state) == pytest.approx(0.015, abs=0.0005)


async def test_sensors_can_be_turned_off(
    hass: HomeAssistant, bulbs: dict[str, FakeBulb]
) -> None:
    """No sensors when the estimate is turned off."""
    await setup_luminaire(hass, bulbs, estimate_power=False)
    assert hass.states.get(POWER) is None
    assert hass.states.get(ENERGY) is None


async def test_turning_off_removes_sensors(
    hass: HomeAssistant, bulbs: dict[str, FakeBulb]
) -> None:
    """Turning the estimate off leaves no orphan sensor in the registry."""
    entry = await setup_luminaire(hass, bulbs)
    registry = er.async_get(hass)
    assert registry.async_get(POWER) is not None
    assert registry.async_get(ENERGY) is not None

    hass.config_entries.async_update_entry(
        entry, options={**entry.options, "estimate_power": False}
    )
    await hass.async_block_till_done()
    assert registry.async_get(POWER) is None
    assert registry.async_get(ENERGY) is None
    assert hass.states.get(POWER) is None

    hass.config_entries.async_update_entry(
        entry, options={**entry.options, "estimate_power": True}
    )
    await hass.async_block_till_done()
    assert registry.async_get(POWER) is not None
