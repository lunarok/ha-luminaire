"""Tests for the Luminaire config flow."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import (
    area_registry as ar,
    config_validation as cv,
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)
from pytest_homeassistant_custom_component.common import MockConfigEntry
import voluptuous_serialize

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
    assert result["data"] == {
        CONF_NAME: "Kitchen pendant",
        "device_name": "Kitchen pendant",
    }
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


async def test_same_name_in_two_areas(hass: HomeAssistant) -> None:
    """Two luminaires may share a name; the area tells them apart."""
    areas = ar.async_get(hass)
    for area, members in (
        ("Kitchen", MEMBERS),
        ("Bathroom", ["light.bath_spot_left", "light.bath_spot_right"]),
    ):
        area_id = areas.async_create(area).id
        flow_id = await _start(hass)
        result = await hass.config_entries.flow.async_configure(
            flow_id, {CONF_NAME: "Spots", "area": area_id, CONF_MEMBERS: members}
        )
        assert result["type"] is FlowResultType.CREATE_ENTRY
        assert result["title"] == f"Spots ({area})"
        await hass.async_block_till_done()

    registry = er.async_get(hass)
    devices = dr.async_get(hass)
    lights = [e for e in registry.entities.values() if e.domain == "light"]
    assert sorted(e.entity_id for e in lights) == ["light.spots", "light.spots_2"]
    placed = set()
    for light in lights:
        device = devices.async_get(light.device_id)
        assert device.name == "Spots"
        placed.add(areas.async_get_area(device.area_id).name)
        entry = hass.config_entries.async_get_entry(light.config_entry_id)
        assert "area" not in entry.data
    assert placed == {"Kitchen", "Bathroom"}


async def test_radio_group_checked(hass: HomeAssistant) -> None:
    """The radio group must be another light that holds exactly the bulbs."""
    hass.states.async_set(
        "light.pendant_group", "off", {"entity_id": [MEMBERS[0], "light.other"]}
    )
    for group, error in (
        (MEMBERS[0], "radio_group_invalid"),
        ("light.pendant_group", "radio_group_mismatch"),
    ):
        flow_id = await _start(hass)
        result = await hass.config_entries.flow.async_configure(
            flow_id,
            {CONF_NAME: "Spots", CONF_MEMBERS: MEMBERS, "radio_group": group},
        )
        assert result["errors"] == {"radio_group": error}

    hass.states.async_set("light.pendant_group", "off", {"entity_id": MEMBERS})
    flow_id = await _start(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id,
        {
            CONF_NAME: "Spots",
            CONF_MEMBERS: MEMBERS,
            "radio_group": "light.pendant_group",
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"]["radio_group"] == "light.pendant_group"


async def test_older_entry_unchanged(hass: HomeAssistant) -> None:
    """An entry made before 0.2.1 keeps its title as its device name."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Spots bathroom",
        data={CONF_NAME: "Spots bathroom"},
        options={CONF_MEMBERS: MEMBERS},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.title == "Spots bathroom"
    assert entry.data == {CONF_NAME: "Spots bathroom"}
    device = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)[0]
    assert device.name == "Spots bathroom"


async def test_shared_bulbs_warning(hass: HomeAssistant) -> None:
    """A bulb in two luminaires raises a warning that goes away once fixed."""
    first = MockConfigEntry(
        domain=DOMAIN, title="Spots", options={CONF_MEMBERS: MEMBERS}
    )
    second = MockConfigEntry(
        domain=DOMAIN,
        title="Ceiling",
        options={CONF_MEMBERS: [MEMBERS[0], "light.ceiling"]},
    )
    for entry in (first, second):
        entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    issues = ir.async_get(hass)
    issue = issues.async_get_issue(DOMAIN, f"shared_bulbs_{first.entry_id}")
    assert issue.translation_placeholders["others"] == "Ceiling"
    assert issue.translation_placeholders["bulbs"] == f"`{MEMBERS[0]}`"
    assert issues.async_get_issue(DOMAIN, f"shared_bulbs_{second.entry_id}")

    await hass.config_entries.async_remove(second.entry_id)
    await hass.async_block_till_done()
    assert issues.async_get_issue(DOMAIN, f"shared_bulbs_{first.entry_id}") is None
    assert issues.async_get_issue(DOMAIN, f"shared_bulbs_{second.entry_id}") is None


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


async def _bulb_form(hass: HomeAssistant, entry: MockConfigEntry) -> dict:
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "bulb"}
    )
    return await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_BULB: MEMBERS[0]}
    )


async def test_bulb_settings_prefilled(
    hass: HomeAssistant, luminaire: MockConfigEntry
) -> None:
    """Every saved setting shows in the form, and saving it unchanged keeps it."""
    saved = {
        CONF_LUMENS: 806.0,
        "watts": 7.0,
        CONF_MIN_LEVEL: 3.0,
        CONF_GAMMA: 1.3,
        "kelvin_offset": -700.0,
        "no_transition_on": True,
        "standby_watts": 0.3,
        "start_level": 20.0,
        "real_min_kelvin": 2700.0,
        "real_max_kelvin": 6500.0,
        "warm_offset": -700.0,
        "cool_offset": -200.0,
        "bulb_verify_delay": 12.0,
    }
    result = await _bulb_form(hass, luminaire)
    result = await hass.config_entries.options.async_configure(result["flow_id"], saved)
    await hass.async_block_till_done()
    assert luminaire.options[CONF_BULBS][MEMBERS[0]] == saved

    result = await _bulb_form(hass, luminaire)
    shown = {}
    for field in voluptuous_serialize.convert(
        result["data_schema"], custom_serializer=cv.custom_serializer
    ):
        assert field["description"]["suggested_value"] == saved[field["name"]]
        if "default" in field:
            assert field["default"] == saved[field["name"]]
        shown[field["name"]] = field["description"]["suggested_value"]
    assert shown == saved

    # What the frontend sends back when nothing is changed.
    result = await hass.config_entries.options.async_configure(result["flow_id"], shown)
    await hass.async_block_till_done()
    assert luminaire.options[CONF_BULBS][MEMBERS[0]] == saved


async def test_bulb_real_range_checked(
    hass: HomeAssistant, luminaire: MockConfigEntry
) -> None:
    """The real minimum must be below the real maximum."""
    result = await _bulb_form(hass, luminaire)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_MIN_LEVEL: 1, "real_min_kelvin": 6000, "real_max_kelvin": 3000},
    )
    assert result["errors"] == {"real_max_kelvin": "real_range_invalid"}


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
