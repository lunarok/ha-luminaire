"""Tests for the Luminaire config flow."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.luminaire.const import (
    CONF_BULB,
    CONF_BULBS,
    CONF_DISTRIBUTION,
    CONF_GAMMA,
    CONF_HIDE_MEMBERS,
    CONF_LOW_LEVEL,
    CONF_LUMENS,
    CONF_MEMBERS,
    CONF_MIN_LEVEL,
    CONF_RETRIES,
    CONF_VERIFY_DELAY,
    DOMAIN,
)

from .conftest import MEMBERS


async def _start(hass: HomeAssistant) -> str:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.MENU
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "create"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "create"
    assert result["description_placeholders"]["docs_url"].endswith("/docs/en/README.md")
    return result["flow_id"]


async def test_create_luminaire(hass: HomeAssistant) -> None:
    """A name and two bulbs create an entry; duplicates are dropped."""
    flow_id = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id,
        {CONF_NAME: " Kitchen pendant ", CONF_MEMBERS: [*MEMBERS, MEMBERS[0]]},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Kitchen pendant"
    assert result["data"] == {CONF_NAME: "Kitchen pendant"}
    assert result["options"] == {
        CONF_MEMBERS: MEMBERS,
        CONF_HIDE_MEMBERS: True,
        CONF_VERIFY_DELAY: 5.0,
        CONF_RETRIES: 2,
        CONF_DISTRIBUTION: "auto",
        CONF_LOW_LEVEL: True,
        "estimate_power": True,
        "external_changes": "restore",
        "temperature_range": "intersection",
        "white_in_color": "temperature",
    }


async def test_needs_two_bulbs(hass: HomeAssistant) -> None:
    """A single bulb is refused."""
    flow_id = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id, {CONF_NAME: "Kitchen pendant", CONF_MEMBERS: MEMBERS[:1]}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_MEMBERS: "not_enough_members"}


async def test_blank_name(hass: HomeAssistant) -> None:
    """A name made of spaces is refused."""
    flow_id = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id, {CONF_NAME: "   ", CONF_MEMBERS: MEMBERS}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_NAME: "name_required"}


async def test_duplicate_name(hass: HomeAssistant) -> None:
    """Two luminaires cannot share a name."""
    MockConfigEntry(domain=DOMAIN, data={CONF_NAME: "Kitchen pendant"}).add_to_hass(
        hass
    )
    flow_id = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id, {CONF_NAME: "Kitchen pendant", CONF_MEMBERS: MEMBERS}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def _settings(hass: HomeAssistant, entry: MockConfigEntry) -> str:
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "settings"}
    )
    assert result["step_id"] == "settings"
    return result["flow_id"]


SETTINGS = {
    CONF_HIDE_MEMBERS: False,
    CONF_VERIFY_DELAY: 3,
    CONF_RETRIES: 1,
    CONF_DISTRIBUTION: "same_flux",
    CONF_LOW_LEVEL: False,
    "estimate_power": False,
    "external_changes": "follow",
    "temperature_range": "union",
    "white_in_color": "off",
    "max_unavailable": 1,
}


async def test_options_flow(hass: HomeAssistant, luminaire: MockConfigEntry) -> None:
    """Options change the checks; the luminaire itself cannot be a member."""
    flow_id = await _settings(hass, luminaire)
    result = await hass.config_entries.options.async_configure(
        flow_id, {CONF_MEMBERS: [*MEMBERS, "light.kitchen_pendant"], **SETTINGS}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert luminaire.options == {
        CONF_MEMBERS: MEMBERS,
        **SETTINGS,
        CONF_VERIFY_DELAY: 3.0,
        CONF_BULBS: {},
    }
    assert luminaire.state is config_entries.ConfigEntryState.LOADED
    # Bulbs are shown again once hiding is turned off.
    registry = er.async_get(hass)
    assert all(registry.async_get(m).hidden_by is None for m in MEMBERS)


async def test_options_need_two_bulbs(
    hass: HomeAssistant, luminaire: MockConfigEntry
) -> None:
    """Options refuse a luminaire with a single bulb."""
    flow_id = await _settings(hass, luminaire)
    result = await hass.config_entries.options.async_configure(
        flow_id, {CONF_MEMBERS: MEMBERS[:1], **SETTINGS}
    )
    assert result["errors"] == {CONF_MEMBERS: "not_enough_members"}


async def test_bulb_settings(hass: HomeAssistant, luminaire: MockConfigEntry) -> None:
    """One bulb's settings are saved, and dropped when the bulb leaves."""
    result = await hass.config_entries.options.async_init(luminaire.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "bulb"}
    )
    assert result["step_id"] == "bulb"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_BULB: MEMBERS[0]}
    )
    assert result["step_id"] == "bulb_settings"
    assert result["description_placeholders"]["bulb"] == "Pendant left"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_LUMENS: 806, CONF_MIN_LEVEL: 2, CONF_GAMMA: 1.2}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert luminaire.options[CONF_BULBS] == {
        MEMBERS[0]: {
            CONF_LUMENS: 806.0,
            CONF_MIN_LEVEL: 2.0,
            CONF_GAMMA: 1.2,
            "kelvin_offset": 0.0,
            "no_transition_on": False,
            "standby_watts": 0.5,
        }
    }

    # Removing the bulb from the luminaire drops its settings.
    flow_id = await _settings(hass, luminaire)
    other = "light.pendant_extra"
    hass.states.async_set(other, "off")
    await hass.config_entries.options.async_configure(
        flow_id, {CONF_MEMBERS: [MEMBERS[1], other], **SETTINGS}
    )
    await hass.async_block_till_done()
    assert luminaire.options[CONF_BULBS] == {}


async def test_setup_and_unload(hass: HomeAssistant) -> None:
    """An entry sets up and unloads cleanly."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_NAME: "Kitchen pendant"},
        options={CONF_MEMBERS: MEMBERS},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is config_entries.ConfigEntryState.LOADED
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is config_entries.ConfigEntryState.NOT_LOADED
