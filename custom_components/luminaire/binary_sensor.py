"""Problem sensor: bulbs that did not follow the luminaire."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import LuminaireConfigEntry
from .entity import LuminaireEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LuminaireConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the out-of-sync sensor."""
    async_add_entities([DesyncedSensor(entry.runtime_data, "desynced")])


class DesyncedSensor(LuminaireEntity, BinarySensorEntity):
    """On when at least one bulb did not follow after the retries."""

    _attr_translation_key = "desynced"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def is_on(self) -> bool:
        """Return whether a bulb is out of sync."""
        return bool(self.controller.desynced)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the bulbs out of sync."""
        return {"members": sorted(self.controller.desynced)}
