"""Tests for the radio group, set_member_level and identify."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    DOMAIN as LIGHT_DOMAIN,
    ColorMode,
    LightEntity,
)
from homeassistant.const import ATTR_ENTITY_ID, STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
import pytest

from custom_components.luminaire.const import DOMAIN

from .conftest import MEMBERS, FakeBulb, setup_luminaire

LUMINAIRE = "light.kitchen_pendant"
GROUP = "light.pendant_radio_group"


class FakeRadioGroup(LightEntity):
    """A Zigbee group: one command reaches every bulb, without a service call."""

    _attr_should_poll = False
    _attr_color_mode = ColorMode.BRIGHTNESS

    def __init__(self, bulbs: list[FakeBulb]) -> None:
        """Create the group over the bulbs."""
        self._attr_supported_color_modes = {ColorMode.BRIGHTNESS}
        self._attr_name = "Pendant radio group"
        self._attr_unique_id = "fake_radio_group"
        self._attr_is_on = False
        self.bulbs = bulbs
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Pass the command to every bulb."""
        self.calls.append(("turn_on", kwargs))
        for bulb in self.bulbs:
            await bulb.async_turn_on(**kwargs)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Pass the command to every bulb."""
        self.calls.append(("turn_off", kwargs))
        for bulb in self.bulbs:
            await bulb.async_turn_off(**kwargs)


@pytest.fixture
def white_bulbs() -> dict[str, Any]:
    """Two alike white bulbs and a radio group over them."""
    left = FakeBulb("Pendant left", {ColorMode.COLOR_TEMP}, 2700, 6500)
    right = FakeBulb("Pendant right", {ColorMode.COLOR_TEMP}, 2700, 6500)
    return {"left": left, "right": right, "group": FakeRadioGroup([left, right])}


async def _call(hass: HomeAssistant, service: str, **data: Any) -> None:
    domain = LIGHT_DOMAIN if service in ("turn_on", "turn_off") else DOMAIN
    await hass.services.async_call(
        domain, service, {ATTR_ENTITY_ID: LUMINAIRE, **data}, blocking=True
    )
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_radio_group(hass: HomeAssistant, white_bulbs: dict[str, Any]) -> None:
    """Alike commands go once to the radio group; bulbs are still checked."""
    entry = await setup_luminaire(
        hass, white_bulbs, verify_delay=0.01, radio_group=GROUP
    )
    await _call(hass, "turn_on", brightness=120)
    assert white_bulbs["group"].calls == [("turn_on", {ATTR_BRIGHTNESS: 120})]
    for name in ("left", "right"):
        assert len(white_bulbs[name].calls) == 1
        assert white_bulbs[name].brightness == 120
    assert entry.runtime_data.last_send == "group"

    await _call(hass, "turn_off")
    assert white_bulbs["group"].calls[-1][0] == "turn_off"
    assert hass.states.get(MEMBERS[0]).state == STATE_OFF


async def test_radio_group_retry_unicast(
    hass: HomeAssistant, white_bulbs: dict[str, Any]
) -> None:
    """A bulb that missed the group command gets it on its own."""
    await setup_luminaire(hass, white_bulbs, verify_delay=0.01, radio_group=GROUP)
    white_bulbs["right"].ignore = 1
    await _call(hass, "turn_on", brightness=90)
    assert len(white_bulbs["group"].calls) == 1
    assert len(white_bulbs["right"].calls) == 2
    assert white_bulbs["right"].brightness == 90
    assert hass.states.get(LUMINAIRE).attributes["desynced"] == []


async def test_radio_group_skipped_when_commands_differ(
    hass: HomeAssistant, white_bulbs: dict[str, Any]
) -> None:
    """Bulbs that need their own level are sent one by one."""
    entry = await setup_luminaire(
        hass,
        white_bulbs,
        verify_delay=0.01,
        radio_group=GROUP,
        distribution="same_flux",
        bulbs={MEMBERS[0]: {"lumens": 800}, MEMBERS[1]: {"lumens": 400}},
    )
    await _call(hass, "turn_on", brightness=100)
    assert white_bulbs["group"].calls == []
    assert entry.runtime_data.last_send == "unicast"
    assert white_bulbs["left"].brightness != white_bulbs["right"].brightness


async def test_set_member_level(
    hass: HomeAssistant, bulbs: dict[str, FakeBulb]
) -> None:
    """One bulb gets its own level until the next luminaire command."""
    await setup_luminaire(hass, bulbs, verify_delay=0.01)
    await _call(hass, "turn_on", brightness=255)
    await _call(hass, "set_member_level", member=MEMBERS[1], brightness_pct=20)
    assert bulbs["right"].brightness == 51
    assert bulbs["left"].brightness == 255
    state = hass.states.get(LUMINAIRE)
    assert state.attributes["member_levels"][MEMBERS[1]] == 20
    assert state.attributes["desynced"] == []

    await _call(hass, "set_member_level", member=MEMBERS[1], brightness_pct=0)
    assert hass.states.get(MEMBERS[1]).state == STATE_OFF
    assert hass.states.get(LUMINAIRE).state == STATE_ON

    await _call(hass, "turn_on", brightness=128)
    assert bulbs["right"].brightness == 128
    assert hass.states.get(MEMBERS[1]).state == STATE_ON


async def test_set_member_level_while_off(
    hass: HomeAssistant, bulbs: dict[str, FakeBulb]
) -> None:
    """A bulb can be lit on its own while the luminaire is off."""
    await setup_luminaire(hass, bulbs, verify_delay=0.01)
    await _call(hass, "set_member_level", member=MEMBERS[0], brightness_pct=50)
    assert hass.states.get(MEMBERS[0]).state == STATE_ON
    assert hass.states.get(MEMBERS[1]).state == STATE_OFF
    assert hass.states.get(LUMINAIRE).attributes["member_levels"][MEMBERS[0]] == 50


async def test_not_a_member(hass: HomeAssistant, bulbs: dict[str, FakeBulb]) -> None:
    """Only the luminaire's own bulbs can be set or identified."""
    await setup_luminaire(hass, bulbs, verify_delay=0.01)
    for service, data in (
        ("set_member_level", {"brightness_pct": 50}),
        ("identify", {}),
    ):
        with pytest.raises(ServiceValidationError) as err:
            await _call(hass, service, member="light.hallway", **data)
        assert err.value.translation_key == "not_a_member"


async def test_identify(
    hass: HomeAssistant, bulbs: dict[str, FakeBulb], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The bulb blinks, is not restored mid-blink, and gets its state back."""
    monkeypatch.setattr(
        "custom_components.luminaire.controller.IDENTIFY_HALF_PERIOD", 0
    )
    await setup_luminaire(hass, bulbs, verify_delay=0.01)
    await _call(hass, "turn_on", brightness=100)
    bulbs["left"].calls.clear()
    right_calls = len(bulbs["right"].calls)
    await _call(hass, "identify", member=MEMBERS[0])
    services = [service for service, _ in bulbs["left"].calls]
    assert services == ["turn_on", "turn_off"] * 3 + ["turn_on"]
    assert bulbs["left"].brightness == 100
    assert hass.states.get(MEMBERS[0]).state == STATE_ON
    assert len(bulbs["right"].calls) == right_calls
    assert hass.states.get(LUMINAIRE).attributes["desynced"] == []
