"""Tests for the luminaire light: commands, checks and retries."""

from __future__ import annotations

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_HS_COLOR,
    ATTR_MAX_COLOR_TEMP_KELVIN,
    ATTR_MIN_COLOR_TEMP_KELVIN,
    ATTR_SUPPORTED_COLOR_MODES,
    DOMAIN as LIGHT_DOMAIN,
    ColorMode,
)
from homeassistant.const import ATTR_ENTITY_ID, STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er, issue_registry as ir
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    mock_restore_cache,
)

from custom_components.luminaire.const import (
    DOMAIN,
    EVENT_MEMBER_DESYNCED,
    EVENT_MEMBER_RESYNCED,
)

from .conftest import MEMBERS, FakeBulb, setup_luminaire

LUMINAIRE = "light.kitchen_pendant"
PROBLEM = "binary_sensor.kitchen_pendant_bulbs_out_of_sync"


async def _call(hass: HomeAssistant, service: str, **data) -> None:
    await hass.services.async_call(
        LIGHT_DOMAIN, service, {ATTR_ENTITY_ID: LUMINAIRE, **data}, blocking=True
    )
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_capabilities(hass: HomeAssistant, luminaire: MockConfigEntry) -> None:
    """The luminaire offers colour and the intersection of the ranges."""
    state = hass.states.get(LUMINAIRE)
    assert state.state == STATE_OFF
    assert set(state.attributes[ATTR_SUPPORTED_COLOR_MODES]) == {
        ColorMode.COLOR_TEMP,
        ColorMode.HS,
    }
    assert state.attributes[ATTR_MIN_COLOR_TEMP_KELVIN] == 2700
    assert state.attributes[ATTR_MAX_COLOR_TEMP_KELVIN] == 6500
    assert state.attributes["members"] == MEMBERS


async def test_turn_on_and_off(
    hass: HomeAssistant, luminaire: MockConfigEntry, bulbs: dict[str, FakeBulb]
) -> None:
    """Every bulb gets the same level, and a temperature within its range."""
    await _call(hass, "turn_on", brightness=100, color_temp_kelvin=2200)
    state = hass.states.get(LUMINAIRE)
    assert state.state == STATE_ON
    assert state.attributes[ATTR_BRIGHTNESS] == 100
    # Clamped to the luminaire range (intersection).
    assert state.attributes[ATTR_COLOR_TEMP_KELVIN] == 2700
    for entity_id in MEMBERS:
        member = hass.states.get(entity_id)
        assert member.state == STATE_ON
        assert member.attributes[ATTR_BRIGHTNESS] == 100
        assert member.attributes[ATTR_COLOR_TEMP_KELVIN] == 2700

    await _call(hass, "turn_off")
    assert hass.states.get(LUMINAIRE).state == STATE_OFF
    assert all(hass.states.get(m).state == STATE_OFF for m in MEMBERS)


async def test_colour_goes_to_colour_bulbs(
    hass: HomeAssistant, luminaire: MockConfigEntry, bulbs: dict[str, FakeBulb]
) -> None:
    """A colour is sent to colour bulbs only; white bulbs keep their temperature."""
    await _call(hass, "turn_on", hs_color=(120, 80))
    assert hass.states.get("light.pendant_left").attributes[ATTR_HS_COLOR] == (120, 80)
    assert ATTR_HS_COLOR not in bulbs["right"].calls[-1][1]
    assert hass.states.get(LUMINAIRE).attributes["color_mode"] == ColorMode.HS


async def test_retry_until_followed(
    hass: HomeAssistant, luminaire: MockConfigEntry, bulbs: dict[str, FakeBulb]
) -> None:
    """A bulb that ignores the command is sent it again."""
    events = async_capture_events(hass, EVENT_MEMBER_DESYNCED)
    bulbs["right"].ignore = 2
    await _call(hass, "turn_on", brightness=200)
    assert len(bulbs["right"].calls) == 3
    assert hass.states.get("light.pendant_right").attributes[ATTR_BRIGHTNESS] == 200
    assert events == []
    assert hass.states.get(PROBLEM).state == STATE_OFF


async def test_desynced_then_resynced(
    hass: HomeAssistant, luminaire: MockConfigEntry, bulbs: dict[str, FakeBulb]
) -> None:
    """A bulb still off target after the retries is reported, then cleared."""
    desynced = async_capture_events(hass, EVENT_MEMBER_DESYNCED)
    resynced = async_capture_events(hass, EVENT_MEMBER_RESYNCED)
    bulbs["right"].ignore = 10
    await _call(hass, "turn_on", brightness=200)
    assert len(bulbs["right"].calls) == 3
    assert len(desynced) == 1
    assert desynced[0].data["member"] == "light.pendant_right"
    assert desynced[0].data["expected"] == {"state": "on", "brightness": 200}
    assert desynced[0].data["retries"] == 2
    assert hass.states.get(PROBLEM).state == STATE_ON
    assert hass.states.get(LUMINAIRE).attributes["desynced"] == ["light.pendant_right"]
    # The luminaire still reports what was asked.
    assert hass.states.get(LUMINAIRE).attributes[ATTR_BRIGHTNESS] == 200

    issues = ir.async_get(hass)
    issue_id = f"desynced_{luminaire.entry_id}_light.pendant_right"
    issue = issues.async_get_issue(DOMAIN, issue_id)
    assert issue is not None
    assert issue.translation_placeholders["member"] == "light.pendant_right"

    bulbs["right"].ignore = 0
    bulbs["right"].force(True, 200)
    await hass.async_block_till_done()
    assert len(resynced) == 1
    assert issues.async_get_issue(DOMAIN, issue_id) is None
    assert hass.states.get(PROBLEM).state == STATE_OFF


async def test_late_state_is_corrected(
    hass: HomeAssistant, luminaire: MockConfigEntry, bulbs: dict[str, FakeBulb]
) -> None:
    """A turn on that arrives after the turn off is undone."""
    await _call(hass, "turn_on")
    await _call(hass, "turn_off")
    calls = len(bulbs["left"].calls)
    bulbs["left"].force(True)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert bulbs["left"].calls[calls][0] == "turn_off"
    assert hass.states.get("light.pendant_left").state == STATE_OFF
    assert hass.states.get(LUMINAIRE).state == STATE_OFF


async def test_bulb_back_online(
    hass: HomeAssistant, luminaire: MockConfigEntry, bulbs: dict[str, FakeBulb]
) -> None:
    """A bulb that comes back gets the luminaire's state; the luminaire stays usable."""
    bulbs["right"]._attr_available = False
    bulbs["right"].async_write_ha_state()
    await _call(hass, "turn_on", brightness=150)
    assert bulbs["right"].calls == []
    assert hass.states.get(LUMINAIRE).state == STATE_ON

    bulbs["right"]._attr_available = True
    bulbs["right"].async_write_ha_state()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get("light.pendant_right").attributes[ATTR_BRIGHTNESS] == 150


async def test_resync_action(
    hass: HomeAssistant, luminaire: MockConfigEntry, bulbs: dict[str, FakeBulb]
) -> None:
    """The resync action sends the state to every bulb again."""
    await _call(hass, "turn_on", brightness=80)
    before = len(bulbs["left"].calls)
    await hass.services.async_call(
        DOMAIN, "resync", {ATTR_ENTITY_ID: LUMINAIRE}, blocking=True
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(bulbs["left"].calls) == before + 1


async def test_members_hidden_and_kept_hidden(
    hass: HomeAssistant, luminaire: MockConfigEntry, entity_registry: er.EntityRegistry
) -> None:
    """Bulbs are hidden, hidden again if shown, and shown when the luminaire goes."""
    for member in MEMBERS:
        assert (
            entity_registry.async_get(member).hidden_by
            is er.RegistryEntryHider.INTEGRATION
        )

    entity_registry.async_update_entity(MEMBERS[0], hidden_by=None)
    await hass.async_block_till_done()
    assert (
        entity_registry.async_get(MEMBERS[0]).hidden_by
        is er.RegistryEntryHider.INTEGRATION
    )

    await hass.config_entries.async_remove(luminaire.entry_id)
    await hass.async_block_till_done()
    for member in MEMBERS:
        assert entity_registry.async_get(member).hidden_by is None


async def test_user_hidden_bulb_left_alone(
    hass: HomeAssistant, luminaire: MockConfigEntry, entity_registry: er.EntityRegistry
) -> None:
    """A bulb the user hid stays hidden after the luminaire is deleted."""
    entity_registry.async_update_entity(
        MEMBERS[1], hidden_by=er.RegistryEntryHider.USER
    )
    await hass.config_entries.async_remove(luminaire.entry_id)
    await hass.async_block_till_done()
    assert entity_registry.async_get(MEMBERS[1]).hidden_by is er.RegistryEntryHider.USER


async def test_restore_does_not_send(
    hass: HomeAssistant, bulbs: dict[str, FakeBulb]
) -> None:
    """After a restart the luminaire shows its last state without sending it."""
    mock_restore_cache(
        hass,
        [
            State(
                LUMINAIRE,
                STATE_ON,
                {ATTR_BRIGHTNESS: 42, "color_mode": ColorMode.COLOR_TEMP},
            )
        ],
    )
    await setup_luminaire(hass, bulbs)
    state = hass.states.get(LUMINAIRE)
    assert state.state == STATE_ON
    assert state.attributes[ATTR_BRIGHTNESS] == 42
    assert all(bulb.calls == [] for bulb in bulbs.values())


async def test_same_flux(hass: HomeAssistant, bulbs: dict[str, FakeBulb]) -> None:
    """Bulbs of different power give the same light; levels are shown."""
    await setup_luminaire(
        hass,
        bulbs,
        verify_delay=0.01,
        bulbs={MEMBERS[0]: {"lumens": 900}, MEMBERS[1]: {"watts": 6}},
    )
    await _call(hass, "turn_on", brightness=128)
    state = hass.states.get(LUMINAIRE)
    # The luminaire reports what was asked.
    assert state.attributes[ATTR_BRIGHTNESS] == 128
    assert state.attributes["distribution"] == "same_flux"
    # 1500 lm * 128/255 = 753 lm, 376 lm each: 900 lm bulb at 42 %, 600 lm at 63 %.
    assert state.attributes["member_levels"] == {MEMBERS[0]: 42, MEMBERS[1]: 63}
    assert hass.states.get(MEMBERS[0]).attributes[ATTR_BRIGHTNESS] == 107
    assert hass.states.get(MEMBERS[1]).attributes[ATTR_BRIGHTNESS] == 160


async def test_low_level_turns_a_bulb_off(
    hass: HomeAssistant, bulbs: dict[str, FakeBulb]
) -> None:
    """Below the minimum levels, the last bulb is turned off and checked off."""
    await setup_luminaire(
        hass,
        bulbs,
        verify_delay=0.01,
        bulbs={MEMBERS[0]: {"min_level": 10}, MEMBERS[1]: {"min_level": 10}},
    )
    events = async_capture_events(hass, EVENT_MEMBER_DESYNCED)
    await _call(hass, "turn_on", brightness=13)
    assert hass.states.get(MEMBERS[0]).state == STATE_ON
    assert hass.states.get(MEMBERS[1]).state == STATE_OFF
    assert hass.states.get(LUMINAIRE).attributes["member_levels"] == {
        MEMBERS[0]: 10,
        MEMBERS[1]: 0,
    }
    assert events == []


async def test_start_level_and_offset(
    hass: HomeAssistant, bulbs: dict[str, FakeBulb], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A bulb with a start level gets two commands when turned on from off."""
    monkeypatch.setattr("custom_components.luminaire.controller.START_LEVEL_DELAY", 0)
    await setup_luminaire(
        hass,
        bulbs,
        verify_delay=0.01,
        bulbs={
            MEMBERS[0]: {"start_level": 30, "kelvin_offset": 200},
            MEMBERS[1]: {"no_transition_on": True},
        },
    )
    await _call(hass, "turn_on", brightness=25, color_temp_kelvin=3000, transition=0.01)
    left, right = bulbs["left"].calls, bulbs["right"].calls
    assert left[0][1]["brightness"] == 76
    assert "transition" not in left[0][1]
    assert left[0][1]["color_temp_kelvin"] == 3200
    assert left[1][1]["brightness"] == 25
    assert left[1][1]["transition"] == 0.01
    assert "transition" not in right[0][1]
    assert hass.states.get(MEMBERS[0]).attributes[ATTR_COLOR_TEMP_KELVIN] == 3200
    assert hass.states.get(MEMBERS[1]).attributes[ATTR_COLOR_TEMP_KELVIN] == 3000


async def test_real_range_and_learned_delay(
    hass: HomeAssistant, bulbs: dict[str, FakeBulb]
) -> None:
    """A bulb's real range narrows the luminaire; its answer time is learned."""
    entry = await setup_luminaire(
        hass,
        bulbs,
        verify_delay=0.01,
        bulbs={"light.pendant_left": {"real_min_kelvin": 3000}},
    )
    state = hass.states.get("light.kitchen_pendant")
    assert state.attributes["min_color_temp_kelvin"] == 3000
    await hass.services.async_call(
        "light",
        "turn_on",
        {"entity_id": "light.kitchen_pendant", "color_temp_kelvin": 2800},
        blocking=True,
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    assert bulbs["left"].color_temp_kelvin == 3000
    controller = entry.runtime_data
    assert len(controller._responses["light.pendant_left"]) == 1
    # A slow bulb: its learned delay replaces the luminaire's.
    controller._responses["light.pendant_left"].extend([8.0, 9.0, 10.0])
    assert controller.member_delay("light.pendant_left") > 8
    assert controller.member_delay("light.pendant_right") == 0.01
    diagnostics = controller.diagnostics()
    assert diagnostics["response_times"]["light.pendant_left"]["samples"] == 4


async def test_bulb_check_delay(
    hass: HomeAssistant, bulbs: dict[str, FakeBulb]
) -> None:
    """A bulb's own check delay replaces the luminaire's."""
    entry = await setup_luminaire(
        hass,
        bulbs,
        verify_delay=5,
        bulbs={"light.pendant_right": {"bulb_verify_delay": 12}},
    )
    controller = entry.runtime_data
    assert controller.member_delay("light.pendant_right") == 12
    assert controller.member_delay("light.pendant_left") == 5
