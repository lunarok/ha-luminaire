"""Tests for bulbs changed from elsewhere, and availability."""

from __future__ import annotations

from homeassistant.components.light import ATTR_BRIGHTNESS, DOMAIN as LIGHT_DOMAIN
from homeassistant.const import ATTR_ENTITY_ID, STATE_OFF, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
import pytest

from .conftest import MEMBERS, FakeBulb, setup_luminaire

LUMINAIRE = "light.kitchen_pendant"


@pytest.fixture(autouse=True)
def no_late_window(monkeypatch: pytest.MonkeyPatch) -> None:
    """Treat changes as external as soon as the check is over."""
    monkeypatch.setattr("custom_components.luminaire.controller.LATE_STATE_WINDOW", -1)


async def _on(hass: HomeAssistant, brightness: int = 100) -> None:
    await hass.services.async_call(
        LIGHT_DOMAIN,
        "turn_on",
        {ATTR_ENTITY_ID: LUMINAIRE, ATTR_BRIGHTNESS: brightness},
        blocking=True,
    )
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_restore(hass: HomeAssistant, bulbs: dict[str, FakeBulb]) -> None:
    """A bulb turned off from elsewhere is turned back on."""
    await setup_luminaire(hass, bulbs, verify_delay=0.01, external_changes="restore")
    await _on(hass)
    bulbs["left"].force(False)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(MEMBERS[0]).state == STATE_ON
    assert hass.states.get(LUMINAIRE).state == STATE_ON


async def test_restore_gives_up(
    hass: HomeAssistant, bulbs: dict[str, FakeBulb]
) -> None:
    """A bulb that keeps refusing is not sent commands forever."""
    await setup_luminaire(hass, bulbs, verify_delay=0.01, retries=1)
    await _on(hass)
    bulbs["left"].ignore = 100
    for _ in range(5):
        bulbs["left"].force(False)
        await hass.async_block_till_done(wait_background_tasks=True)
    assert len(bulbs["left"].calls) == 2


async def test_follow(hass: HomeAssistant, bulbs: dict[str, FakeBulb]) -> None:
    """With follow, the whole luminaire takes the change."""
    await setup_luminaire(hass, bulbs, verify_delay=0.01, external_changes="follow")
    await _on(hass)
    bulbs["left"].force(True, 40)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(LUMINAIRE).attributes[ATTR_BRIGHTNESS] == 40
    assert hass.states.get(MEMBERS[1]).attributes[ATTR_BRIGHTNESS] == 40

    bulbs["right"].force(False)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(LUMINAIRE).state == STATE_OFF
    assert hass.states.get(MEMBERS[0]).state == STATE_OFF


async def test_ignore(hass: HomeAssistant, bulbs: dict[str, FakeBulb]) -> None:
    """With ignore, the bulb is left as it is."""
    await setup_luminaire(hass, bulbs, verify_delay=0.01, external_changes="ignore")
    await _on(hass)
    bulbs["left"].force(False)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(MEMBERS[0]).state == STATE_OFF
    assert hass.states.get(LUMINAIRE).state == STATE_ON


async def test_availability(hass: HomeAssistant, bulbs: dict[str, FakeBulb]) -> None:
    """The available bulbs sensor counts them; the threshold makes the luminaire unavailable."""
    await setup_luminaire(hass, bulbs, max_unavailable=0)
    sensor = "sensor.kitchen_pendant_available_bulbs"
    assert hass.states.get(sensor).state == "2"
    bulbs["right"]._attr_available = False
    bulbs["right"].async_write_ha_state()
    await hass.async_block_till_done()
    assert hass.states.get(sensor).state == "1"
    assert hass.states.get(sensor).attributes["unavailable"] == [MEMBERS[1]]
    assert hass.states.get(sensor).attributes["total"] == 2
    assert hass.states.get(LUMINAIRE).state == STATE_UNAVAILABLE
