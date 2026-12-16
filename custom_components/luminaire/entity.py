"""Base entity for the Luminaire integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .controller import LuminaireController


class LuminaireEntity(Entity):
    """An entity of a luminaire device, updated by its controller."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, controller: LuminaireController, key: str) -> None:
        """Attach the entity to the luminaire's device."""
        entry = controller.entry
        self.controller = controller
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Luminaire",
            model="Luminaire",
        )

    async def async_added_to_hass(self) -> None:
        """Follow the controller's updates."""
        await super().async_added_to_hass()
        self.async_on_remove(
            self.controller.async_add_listener(self.async_write_ha_state)
        )
