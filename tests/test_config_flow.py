"""Tests for the Luminaire config flow."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.luminaire.const import (
    CONF_HIDE_MEMBERS,
    CONF_MEMBERS,
    CONF_RETRIES,
    CONF_VERIFY_DELAY,
    DOMAIN,
)

from .conftest import MEMBERS


async def _start(hass: HomeAssistant) -> str:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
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


async def test_options_flow(hass: HomeAssistant, luminaire: MockConfigEntry) -> None:
    """Options change the checks; the luminaire itself cannot be a member."""
    result = await hass.config_entries.options.async_init(luminaire.entry_id)
    assert result["type"] is FlowResultType.FORM
    user_input = {
        CONF_MEMBERS: [*MEMBERS, "light.kitchen_pendant"],
        CONF_HIDE_MEMBERS: False,
        CONF_VERIFY_DELAY: 3,
        CONF_RETRIES: 1,
    }
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], user_input
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert luminaire.options == {
        CONF_MEMBERS: MEMBERS,
        CONF_HIDE_MEMBERS: False,
        CONF_VERIFY_DELAY: 3.0,
        CONF_RETRIES: 1,
    }
    assert luminaire.state is config_entries.ConfigEntryState.LOADED
    # Bulbs are shown again once hiding is turned off.
    registry = er.async_get(hass)
    assert all(registry.async_get(m).hidden_by is None for m in MEMBERS)


async def test_options_need_two_bulbs(
    hass: HomeAssistant, luminaire: MockConfigEntry
) -> None:
    """Options refuse a luminaire with a single bulb."""
    result = await hass.config_entries.options.async_init(luminaire.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_MEMBERS: MEMBERS[:1],
            CONF_HIDE_MEMBERS: True,
            CONF_VERIFY_DELAY: 5,
            CONF_RETRIES: 2,
        },
    )
    assert result["errors"] == {CONF_MEMBERS: "not_enough_members"}
