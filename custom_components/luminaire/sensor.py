"""Estimated power and energy of a luminaire."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.sensor import (
    DOMAIN as SENSOR_DOMAIN,
    RestoreSensor,
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfEnergy, UnitOfPower
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

from . import LuminaireConfigEntry
from .const import CONF_ESTIMATE_POWER, DEFAULT_ESTIMATE_POWER, DOMAIN
from .controller import LuminaireController
from .entity import LuminaireEntity
from .power import bulb_power, power_profile

PARALLEL_UPDATES = 0
ENERGY_UPDATE_INTERVAL = timedelta(minutes=1)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LuminaireConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the available bulbs sensor, and power and energy unless turned off."""
    controller = entry.runtime_data
    entities: list[SensorEntity] = [AvailableSensor(controller)]
    if entry.options.get(CONF_ESTIMATE_POWER, DEFAULT_ESTIMATE_POWER):
        entities += [PowerSensor(controller), EnergySensor(controller)]
    else:
        # Turned off: remove the sensors rather than leave them unavailable.
        registry = er.async_get(hass)
        for key in ("power", "energy"):
            if entity_id := registry.async_get_entity_id(
                SENSOR_DOMAIN, DOMAIN, f"{entry.entry_id}_{key}"
            ):
                registry.async_remove(entity_id)
    async_add_entities(entities)


class AvailableSensor(LuminaireEntity, SensorEntity):
    """Number of bulbs that can receive a command."""

    _attr_translation_key = "available_bulbs"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, controller: LuminaireController) -> None:
        """Create the available bulbs sensor."""
        super().__init__(controller, "available_bulbs")

    @property
    def native_value(self) -> int:
        """Return how many bulbs are available."""
        return len(self.controller.available_members)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the total and the unavailable bulbs."""
        available = set(self.controller.available_members)
        return {
            "total": len(self.controller.members),
            "unavailable": [m for m in self.controller.members if m not in available],
        }


def luminaire_power(controller: LuminaireController) -> tuple[float, list[str]]:
    """Return the estimated power and the bulbs whose power is unknown."""
    total = 0.0
    unknown = []
    for member in controller.members:
        profile = power_profile(controller.bulb_settings.get(member, {}))
        if profile.watts is None:
            unknown.append(member)
        state = controller.hass.states.get(member)
        total += bulb_power(
            profile, state.state if state else None, state.attributes if state else {}
        )
    return round(total, 2), unknown


class PowerSensor(LuminaireEntity, SensorEntity):
    """Estimated power drawn by the bulbs."""

    _attr_translation_key = "power"
    _attr_device_class = SensorDeviceClass.POWER
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_suggested_display_precision = 1

    def __init__(self, controller: LuminaireController) -> None:
        """Create the power sensor."""
        super().__init__(controller, "power")

    @property
    def native_value(self) -> float:
        """Return the estimated power."""
        return luminaire_power(self.controller)[0]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the bulbs whose rated power is unknown."""
        return {"bulbs_without_power": luminaire_power(self.controller)[1]}


class EnergySensor(LuminaireEntity, RestoreSensor):
    """Estimated energy used by the bulbs, the integral of the power."""

    _attr_translation_key = "energy"
    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_native_unit_of_measurement = UnitOfEnergy.KILO_WATT_HOUR
    _attr_suggested_display_precision = 3

    def __init__(self, controller: LuminaireController) -> None:
        """Create the energy sensor."""
        super().__init__(controller, "energy")
        self._energy = 0.0
        self._power = 0.0
        self._since: datetime = dt_util.utcnow()

    async def async_added_to_hass(self) -> None:
        """Restore the total, then add up the power as it changes."""
        await super().async_added_to_hass()
        if (last := await self.async_get_last_sensor_data()) is not None:
            try:
                self._energy = float(last.native_value or 0)
            except (TypeError, ValueError):
                self._energy = 0.0
        self._power = luminaire_power(self.controller)[0]
        self._since = dt_util.utcnow()
        self.async_on_remove(
            async_track_time_interval(self.hass, self._tick, ENERGY_UPDATE_INTERVAL)
        )

    @callback
    def _accumulate(self) -> None:
        now = dt_util.utcnow()
        hours = (now - self._since).total_seconds() / 3600
        self._energy += self._power * hours / 1000
        self._since = now
        self._power = luminaire_power(self.controller)[0]

    @callback
    def _tick(self, _now: datetime) -> None:
        self.async_write_ha_state()

    @callback
    def async_write_ha_state(self) -> None:
        """Account for the power up to now before every update."""
        if self.hass is not None and self._since is not None:
            self._accumulate()
        super().async_write_ha_state()

    @property
    def native_value(self) -> float:
        """Return the energy used so far."""
        return round(self._energy, 4)
