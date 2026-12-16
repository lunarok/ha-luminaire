"""Take over an existing Home Assistant light group.

The luminaire takes the group's members, name, area, icon, labels, aliases,
voice assistant settings and entity id, so that whatever used the group keeps
working. read_group() only reads; nothing changes until the group is deleted
after the user confirmed the preview, and apply() runs on the luminaire's
first setup.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from homeassistant.components.light import DOMAIN as LIGHT_DOMAIN
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
)

from .const import DOMAIN
from .entity import device_name

GROUP_DOMAIN = "group"


class TakeoverError(Exception):
    """The entity cannot be taken over; the message is a translation key."""


@dataclass
class GroupSnapshot:
    """What the luminaire takes from the group."""

    entity_id: str
    group_entry_id: str
    name: str
    members: list[str]
    registry_id: str = ""
    icon: str | None = None
    area_id: str | None = None
    aliases: list[str] = field(default_factory=list)
    labels: list[str] = field(default_factory=list)
    entity_options: dict[str, dict[str, Any]] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        """Return the snapshot as stored in the config entry."""
        return asdict(self)


@callback
def read_group(hass: HomeAssistant, entity_id: str) -> GroupSnapshot:
    """Read a light group helper without changing anything."""
    registry = er.async_get(hass)
    entity = registry.async_get(entity_id)
    if (
        entity is None
        or entity.platform != GROUP_DOMAIN
        or entity.domain != LIGHT_DOMAIN
    ):
        raise TakeoverError("not_a_light_group")
    if entity.config_entry_id is None:
        raise TakeoverError("yaml_group")
    group_entry = hass.config_entries.async_get_entry(entity.config_entry_id)
    if group_entry is None:
        raise TakeoverError("yaml_group")
    members = list(group_entry.options.get("entities", []))
    state = hass.states.get(entity_id)
    name = (
        entity.name
        or (state.name if state else None)
        or group_entry.options.get("name")
        or group_entry.title
    )
    return GroupSnapshot(
        entity_id=entity_id,
        group_entry_id=group_entry.entry_id,
        registry_id=entity.id,
        name=name,
        members=members,
        icon=entity.icon,
        area_id=entity.area_id,
        aliases=[alias for alias in entity.aliases if isinstance(alias, str)],
        labels=sorted(entity.labels),
        entity_options={
            domain: dict(options)
            for domain, options in entity.options.items()
            if domain != LIGHT_DOMAIN
        },
    )


@callback
def area_name(hass: HomeAssistant, area_id: str | None) -> str | None:
    """Return the name of an area, if it exists."""
    area = ar.async_get(hass).async_get_area(area_id) if area_id else None
    return area.name if area else None


@callback
def entry_title(hass: HomeAssistant, name: str, area_id: str | None) -> str:
    """Return a config entry title that tells same-named luminaires apart."""
    area = area_name(hass, area_id)
    return f"{name} ({area})" if area else name


@callback
def describe(hass: HomeAssistant, snapshot: GroupSnapshot) -> dict[str, str]:
    """Return the preview placeholders shown before anything changes."""
    members = []
    for member in snapshot.members:
        state = hass.states.get(member)
        members.append(f"{state.name} (`{member}`)" if state else f"`{member}`")
    return {
        "entity_id": snapshot.entity_id,
        "name": snapshot.name,
        "area": area_name(hass, snapshot.area_id) or "-",
        "icon": snapshot.icon or "-",
        "aliases": ", ".join(snapshot.aliases) or "-",
        "members": ", ".join(members) or "-",
    }


@callback
def apply(hass: HomeAssistant, entry: ConfigEntry, data: dict[str, Any]) -> None:
    """Give the luminaire light the group's identity, once the group is gone."""
    snapshot = GroupSnapshot(**data)
    registry = er.async_get(hass)
    unique_id = f"{entry.entry_id}_light"
    entity = registry.async_get_or_create(
        LIGHT_DOMAIN,
        DOMAIN,
        unique_id,
        config_entry=entry,
        suggested_object_id=snapshot.entity_id.split(".", 1)[1],
    )
    updates: dict[str, Any] = {
        "icon": snapshot.icon,
        "aliases": set(snapshot.aliases),
        "labels": set(snapshot.labels),
    }
    if (
        entity.entity_id != snapshot.entity_id
        and registry.async_get(snapshot.entity_id) is None
    ):
        updates["new_entity_id"] = snapshot.entity_id
    registry.async_update_entity(entity.entity_id, **updates)
    entity_id = updates.get("new_entity_id", entity.entity_id)
    for domain, options in snapshot.entity_options.items():
        registry.async_update_entity_options(entity_id, domain, options)

    if snapshot.area_id:
        devices = dr.async_get(hass)
        device = devices.async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={(DOMAIN, entry.entry_id)},
            name=device_name(entry),
        )
        devices.async_update_device(device.id, area_id=snapshot.area_id)
