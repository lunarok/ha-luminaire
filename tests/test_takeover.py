"""Tests for taking over an existing light group."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.components.light import ATTR_BRIGHTNESS, DOMAIN as LIGHT_DOMAIN
from homeassistant.const import ATTR_ENTITY_ID, STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)
from homeassistant.setup import async_setup_component
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    setup_test_component_platform,
)

from custom_components.luminaire.const import CONF_TAKEOVER, DOMAIN

from .conftest import MEMBERS, FakeBulb

GROUP = "light.kitchen_pendant"


@pytest.fixture
async def group(hass: HomeAssistant, bulbs: dict[str, FakeBulb]) -> MockConfigEntry:
    """Two bulbs in a light group helper with an area, icon, aliases and voice settings."""
    setup_test_component_platform(hass, "light", list(bulbs.values()))
    assert await async_setup_component(hass, "light", {"light": {"platform": "test"}})
    entry = MockConfigEntry(
        domain="group",
        title="Kitchen pendant",
        options={
            "group_type": "light",
            "name": "Kitchen pendant",
            "entities": MEMBERS,
            "hide_members": False,
            "all": False,
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    registry = er.async_get(hass)
    assert registry.async_get(GROUP) is not None
    kitchen = ar.async_get(hass).async_create("Kitchen")
    registry.async_update_entity(
        GROUP, icon="mdi:ceiling-light", area_id=kitchen.id, aliases={"pendant"}
    )
    registry.async_update_entity_options(GROUP, "conversation", {"should_expose": True})
    return entry


async def _to_preview(hass: HomeAssistant) -> dict:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "takeover"}
    )
    assert result["step_id"] == "takeover"
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {"group": GROUP}
    )


async def test_preview_changes_nothing(
    hass: HomeAssistant, group: MockConfigEntry
) -> None:
    """The preview lists what will change, and nothing changes until confirmed."""
    result = await _to_preview(hass)
    assert result["step_id"] == "preview"
    placeholders = result["description_placeholders"]
    assert placeholders["entity_id"] == GROUP
    assert placeholders["name"] == "Kitchen pendant"
    assert placeholders["area"] == "Kitchen"
    assert placeholders["icon"] == "mdi:ceiling-light"
    assert placeholders["aliases"] == "pendant"
    assert "Pendant left (`light.pendant_left`)" in placeholders["members"]

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"confirm": False}
    )
    assert result["errors"] == {"confirm": "confirm_required"}
    assert group.state is config_entries.ConfigEntryState.LOADED
    assert hass.config_entries.async_entries(DOMAIN) == []


async def test_takeover(hass: HomeAssistant, group: MockConfigEntry) -> None:
    """The luminaire replaces the group and keeps its identity."""
    result = await _to_preview(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"confirm": True}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    assert hass.config_entries.async_get_entry(group.entry_id) is None
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert entry.title == "Kitchen pendant"
    assert entry.options["members"] == MEMBERS
    assert CONF_TAKEOVER not in entry.data

    registry = er.async_get(hass)
    light = registry.async_get(GROUP)
    assert light.platform == DOMAIN
    assert light.icon == "mdi:ceiling-light"
    assert light.aliases == {"pendant"}
    assert light.options["conversation"] == {"should_expose": True}
    device = dr.async_get(hass).async_get(light.device_id)
    assert ar.async_get(hass).async_get_area(device.area_id).name == "Kitchen"
    for member in MEMBERS:
        assert registry.async_get(member).hidden_by is er.RegistryEntryHider.INTEGRATION

    await hass.services.async_call(
        LIGHT_DOMAIN,
        "turn_on",
        {ATTR_ENTITY_ID: GROUP, ATTR_BRIGHTNESS: 90},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert hass.states.get(GROUP).state == STATE_ON
    assert hass.states.get(MEMBERS[0]).attributes[ATTR_BRIGHTNESS] == 90

    # A reload does not apply the takeover twice.
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert registry.async_get(GROUP).platform == DOMAIN


async def test_not_a_group(hass: HomeAssistant, group: MockConfigEntry) -> None:
    """A plain light cannot be taken over."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "takeover"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"group": MEMBERS[0]}
    )
    assert result["errors"] == {"group": "not_a_light_group"}


async def test_yaml_group(hass: HomeAssistant, bulbs: dict[str, FakeBulb]) -> None:
    """A group defined in YAML cannot be deleted, so it is refused."""
    setup_test_component_platform(hass, "light", list(bulbs.values()))
    assert await async_setup_component(
        hass,
        "light",
        {
            "light": [
                {"platform": "test"},
                {
                    "platform": "group",
                    "name": "Kitchen pendant",
                    "unique_id": "yaml_group",
                    "entities": MEMBERS,
                },
            ]
        },
    )
    await hass.async_block_till_done()
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "takeover"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"group": GROUP}
    )
    assert result["errors"] == {"group": "yaml_group"}
