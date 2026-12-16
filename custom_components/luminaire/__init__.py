"""The Luminaire integration.

A luminaire is a single Home Assistant light that drives several bulbs,
taking each bulb's capabilities into account and checking that every bulb
actually followed the command.
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import (
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)
from homeassistant.helpers.event import async_track_entity_registry_updated_event

from . import takeover
from .const import (
    CONF_AREA,
    CONF_BULBS,
    CONF_DISTRIBUTION,
    CONF_EXTERNAL_CHANGES,
    CONF_HIDE_MEMBERS,
    CONF_LOW_LEVEL,
    CONF_MAX_UNAVAILABLE,
    CONF_MEMBERS,
    CONF_RADIO_GROUP,
    CONF_RETRIES,
    CONF_TAKEOVER,
    CONF_TEMPERATURE_RANGE,
    CONF_VERIFY_DELAY,
    CONF_WHITE_IN_COLOR,
    DEFAULT_DISTRIBUTION,
    DEFAULT_EXTERNAL_CHANGES,
    DEFAULT_HIDE_MEMBERS,
    DEFAULT_LOW_LEVEL,
    DEFAULT_RETRIES,
    DEFAULT_TEMPERATURE_RANGE,
    DEFAULT_VERIFY_DELAY,
    DEFAULT_WHITE_IN_COLOR,
    DOMAIN,
    RANGE_UNION,
    RANGE_UNION_WHITE,
)
from .controller import LuminaireController
from .distribution import Distribution
from .entity import device_name

PLATFORMS = [Platform.BINARY_SENSOR, Platform.LIGHT, Platform.SENSOR]

type LuminaireConfigEntry = ConfigEntry[LuminaireController]


async def async_setup_entry(hass: HomeAssistant, entry: LuminaireConfigEntry) -> bool:
    """Set up a luminaire from a config entry."""
    if takeover_data := entry.data.get(CONF_TAKEOVER):
        # First setup after taking over a group: take its identity, once.
        takeover.apply(hass, entry, takeover_data)
        hass.config_entries.async_update_entry(
            entry, data={k: v for k, v in entry.data.items() if k != CONF_TAKEOVER}
        )
    if area_id := entry.data.get(CONF_AREA):
        # First setup of a luminaire created with an area: place its device, once,
        # then leave the area to the user.
        devices = dr.async_get(hass)
        device = devices.async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={(DOMAIN, entry.entry_id)},
            name=device_name(entry),
        )
        devices.async_update_device(device.id, area_id=area_id)
        hass.config_entries.async_update_entry(
            entry, data={k: v for k, v in entry.data.items() if k != CONF_AREA}
        )

    options = entry.options
    members: list[str] = list(options[CONF_MEMBERS])
    controller = LuminaireController(
        hass,
        entry,
        members,
        verify_delay=float(options.get(CONF_VERIFY_DELAY, DEFAULT_VERIFY_DELAY)),
        retries=int(options.get(CONF_RETRIES, DEFAULT_RETRIES)),
        distribution=Distribution(options.get(CONF_DISTRIBUTION, DEFAULT_DISTRIBUTION)),
        low_level=options.get(CONF_LOW_LEVEL, DEFAULT_LOW_LEVEL),
        bulbs=options.get(CONF_BULBS, {}),
        external_changes=options.get(CONF_EXTERNAL_CHANGES, DEFAULT_EXTERNAL_CHANGES),
        max_unavailable=(
            int(options[CONF_MAX_UNAVAILABLE])
            if options.get(CONF_MAX_UNAVAILABLE) is not None
            else None
        ),
        union=options.get(CONF_TEMPERATURE_RANGE, DEFAULT_TEMPERATURE_RANGE)
        in (RANGE_UNION, RANGE_UNION_WHITE),
        keep_white=options.get(CONF_TEMPERATURE_RANGE) == RANGE_UNION_WHITE,
        white_in_color=options.get(CONF_WHITE_IN_COLOR, DEFAULT_WHITE_IN_COLOR),
        radio_group=options.get(CONF_RADIO_GROUP) or None,
    )
    entry.runtime_data = controller
    entry.async_on_unload(controller.async_start())

    if options.get(CONF_HIDE_MEMBERS, DEFAULT_HIDE_MEMBERS):
        _async_hide(hass, members)

        @callback
        def _rehide(event: Event[er.EventEntityRegistryUpdatedData]) -> None:
            entity_id = event.data["entity_id"]
            if (
                event.data["action"] == "update"
                and "hidden_by" in event.data.get("changes", {})
                # Options may have changed since: only keep what is still asked.
                and entry.options.get(CONF_HIDE_MEMBERS, DEFAULT_HIDE_MEMBERS)
                and entity_id in entry.options[CONF_MEMBERS]
            ):
                _async_hide(hass, [entity_id])

        entry.async_on_unload(
            async_track_entity_registry_updated_event(hass, members, _rehide)
        )

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    _async_check_shared_bulbs(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: LuminaireConfigEntry) -> bool:
    """Unload a luminaire config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: LuminaireConfigEntry) -> None:
    """Show the bulbs again and drop the repairs when the luminaire is deleted."""
    for member in entry.options.get(CONF_MEMBERS, []):
        ir.async_delete_issue(hass, DOMAIN, f"desynced_{entry.entry_id}_{member}")
    _async_check_shared_bulbs(hass, removed=entry.entry_id)
    _async_unhide(
        hass, entry.options.get(CONF_MEMBERS, []), exclude_entry=entry.entry_id
    )


async def _async_options_updated(
    hass: HomeAssistant, entry: LuminaireConfigEntry
) -> None:
    """Apply new options: show removed bulbs again and reload."""
    still_hidden = (
        entry.options[CONF_MEMBERS]
        if entry.options.get(CONF_HIDE_MEMBERS, DEFAULT_HIDE_MEMBERS)
        else []
    )
    previous = entry.runtime_data.members
    _async_unhide(
        hass,
        [m for m in previous if m not in still_hidden],
        exclude_entry=entry.entry_id,
    )
    await hass.config_entries.async_reload(entry.entry_id)


@callback
def _async_hide(hass: HomeAssistant, entity_ids: list[str]) -> None:
    registry = er.async_get(hass)
    for entity_id in entity_ids:
        if (entity := registry.async_get(entity_id)) and entity.hidden_by is None:
            registry.async_update_entity(
                entity_id, hidden_by=er.RegistryEntryHider.INTEGRATION
            )


@callback
def _async_unhide(
    hass: HomeAssistant, entity_ids: list[str], exclude_entry: str
) -> None:
    """Show bulbs we hid, unless another luminaire still hides them."""
    in_use: set[str] = set()
    for other in hass.config_entries.async_entries(DOMAIN):
        if other.entry_id != exclude_entry and other.options.get(
            CONF_HIDE_MEMBERS, DEFAULT_HIDE_MEMBERS
        ):
            in_use.update(other.options.get(CONF_MEMBERS, []))
    registry = er.async_get(hass)
    for entity_id in entity_ids:
        if entity_id in in_use:
            continue
        entity = registry.async_get(entity_id)
        if entity and entity.hidden_by is er.RegistryEntryHider.INTEGRATION:
            registry.async_update_entity(entity_id, hidden_by=None)


@callback
def _async_check_shared_bulbs(hass: HomeAssistant, removed: str | None = None) -> None:
    """Warn, without blocking, about bulbs that belong to several luminaires.

    Such a bulb is driven by each of them, and with "restore" each one puts it
    back to its own state.
    """
    entries = [
        e for e in hass.config_entries.async_entries(DOMAIN) if e.entry_id != removed
    ]
    owners: dict[str, list[str]] = {}
    for entry in entries:
        for member in entry.options.get(CONF_MEMBERS, []):
            owners.setdefault(member, []).append(entry.title)
    if removed:
        ir.async_delete_issue(hass, DOMAIN, f"shared_bulbs_{removed}")
    for entry in entries:
        shared = [
            member
            for member in entry.options.get(CONF_MEMBERS, [])
            if len(owners[member]) > 1
        ]
        issue_id = f"shared_bulbs_{entry.entry_id}"
        if not shared:
            ir.async_delete_issue(hass, DOMAIN, issue_id)
            continue
        others = sorted({t for m in shared for t in owners[m]} - {entry.title}) or [
            entry.title
        ]
        ir.async_create_issue(
            hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="shared_bulbs",
            translation_placeholders={
                "luminaire": entry.title,
                "bulbs": ", ".join(f"`{m}`" for m in shared),
                "others": ", ".join(others),
            },
        )
