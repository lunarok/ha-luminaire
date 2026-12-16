"""The luminaire light."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_HS_COLOR,
    ATTR_TRANSITION,
    ColorMode,
    LightEntity,
    LightEntityFeature,
)
from homeassistant.const import STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv, entity_platform
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
import voluptuous as vol

from . import LuminaireConfigEntry
from .const import (
    ATTR_MEMBER,
    DOMAIN,
    SERVICE_IDENTIFY,
    SERVICE_RESYNC,
    SERVICE_SET_MEMBER_LEVEL,
)
from .entity import LuminaireEntity
from .model import Target

ATTR_BRIGHTNESS_PCT = "brightness_pct"

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LuminaireConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the luminaire light."""
    async_add_entities([LuminaireLight(entry.runtime_data)])
    platform = entity_platform.async_get_current_platform()
    platform.async_register_entity_service(SERVICE_RESYNC, None, "async_resync")
    platform.async_register_entity_service(
        SERVICE_SET_MEMBER_LEVEL,
        {
            vol.Required(ATTR_MEMBER): cv.entity_id,
            vol.Required(ATTR_BRIGHTNESS_PCT): vol.All(
                vol.Coerce(float), vol.Range(min=0, max=100)
            ),
            vol.Optional(ATTR_TRANSITION): cv.positive_float,
        },
        "async_set_member_level",
    )
    platform.async_register_entity_service(
        SERVICE_IDENTIFY,
        {vol.Required(ATTR_MEMBER): cv.entity_id},
        "async_identify",
    )


class LuminaireLight(LuminaireEntity, LightEntity, RestoreEntity):
    """One light that drives several bulbs and checks that they follow."""

    _attr_name = None
    _attr_translation_key = "luminaire"
    _attr_supported_features = LightEntityFeature.TRANSITION

    def __init__(self, controller) -> None:
        """Create the light of a luminaire."""
        super().__init__(controller, "light")

    async def async_added_to_hass(self) -> None:
        """Restore the last state asked of the luminaire, without sending it."""
        await super().async_added_to_hass()
        self.controller.entity_id = self.entity_id
        if (last := await self.async_get_last_state()) is None:
            return
        attrs = last.attributes
        target = Target(is_on=last.state == STATE_ON)
        if attrs.get(ATTR_BRIGHTNESS):
            target.brightness = attrs[ATTR_BRIGHTNESS]
        if attrs.get("color_mode") in (ColorMode.HS, ColorMode.COLOR_TEMP):
            target.color_mode = ColorMode(attrs["color_mode"])
        target.color_temp_kelvin = attrs.get(ATTR_COLOR_TEMP_KELVIN)
        if hs := attrs.get(ATTR_HS_COLOR):
            target.hs_color = (hs[0], hs[1])
        self.controller.target = target

    @property
    def available(self) -> bool:
        """Stay usable as long as one bulb is."""
        return self.controller.is_available

    @property
    def is_on(self) -> bool:
        """Return the state asked of the luminaire."""
        return self.controller.target.is_on

    @property
    def brightness(self) -> int | None:
        """Return the brightness asked of the luminaire, not an average."""
        return self.controller.target.brightness if self._dimmable else None

    @property
    def supported_color_modes(self) -> set[ColorMode]:
        """Return the colour modes the bulbs allow together."""
        return set(self.controller.capabilities.color_modes)

    @property
    def color_mode(self) -> ColorMode:
        """Return the colour mode of the last command."""
        modes = self.supported_color_modes
        mode = self.controller.target.color_mode
        if mode in modes:
            return mode  # type: ignore[return-value]
        for preferred in (ColorMode.COLOR_TEMP, ColorMode.HS, ColorMode.BRIGHTNESS):
            if preferred in modes:
                return preferred
        return ColorMode.ONOFF

    @property
    def color_temp_kelvin(self) -> int | None:
        """Return the colour temperature asked of the luminaire."""
        return self.controller.target.color_temp_kelvin

    @property
    def hs_color(self) -> tuple[float, float] | None:
        """Return the colour asked of the luminaire."""
        return self.controller.target.hs_color

    @property
    def min_color_temp_kelvin(self) -> int:
        """Return the warmest temperature all bulbs can reach."""
        return self.controller.capabilities.min_kelvin or super().min_color_temp_kelvin

    @property
    def max_color_temp_kelvin(self) -> int:
        """Return the coolest temperature all bulbs can reach."""
        return self.controller.capabilities.max_kelvin or super().max_color_temp_kelvin

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the bulbs and those that did not follow."""
        return {
            "members": self.controller.members,
            "member_levels": {
                member: 0
                if level is None
                or not (self.is_on or member in self.controller.overrides)
                else round(level * 100)
                for member, level in self.controller.levels.items()
            },
            "distribution": self.controller.effective_distribution,
            "desynced": sorted(self.controller.desynced),
        }

    @property
    def _dimmable(self) -> bool:
        return not self.supported_color_modes <= {ColorMode.ONOFF}

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the bulbs on."""
        current = self.controller.target
        target = Target(
            is_on=True,
            brightness=current.brightness or 255,
            color_mode=current.color_mode,
            color_temp_kelvin=current.color_temp_kelvin,
            hs_color=current.hs_color,
        )
        if ATTR_BRIGHTNESS in kwargs:
            target.brightness = kwargs[ATTR_BRIGHTNESS]
        if ATTR_COLOR_TEMP_KELVIN in kwargs:
            kelvin = kwargs[ATTR_COLOR_TEMP_KELVIN]
            kelvin = max(
                self.min_color_temp_kelvin, min(self.max_color_temp_kelvin, kelvin)
            )
            target.color_mode = ColorMode.COLOR_TEMP
            target.color_temp_kelvin = kelvin
        if ATTR_HS_COLOR in kwargs:
            target.color_mode = ColorMode.HS
            target.hs_color = kwargs[ATTR_HS_COLOR]
        await self._apply(target, kwargs.get(ATTR_TRANSITION))

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the bulbs off."""
        current = self.controller.target
        target = Target(
            is_on=False,
            brightness=current.brightness,
            color_mode=current.color_mode,
            color_temp_kelvin=current.color_temp_kelvin,
            hs_color=current.hs_color,
        )
        await self._apply(target, kwargs.get(ATTR_TRANSITION))

    async def _apply(self, target: Target, transition: float | None) -> None:
        # Report the asked state at once: no bounce while the bulbs catch up.
        self.controller.target = target
        self.async_write_ha_state()
        await self.controller.async_apply(target, transition)

    async def async_resync(self) -> None:
        """Send the luminaire's state to every bulb again."""
        await self.controller.async_resync()

    def _check_member(self, member: str) -> None:
        if member not in self.controller.members:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="not_a_member",
                translation_placeholders={
                    "member": member,
                    "luminaire": self.entity_id,
                },
            )

    async def async_set_member_level(
        self, member: str, brightness_pct: float, transition: float | None = None
    ) -> None:
        """Set one bulb apart until the next command of the luminaire."""
        self._check_member(member)
        await self.controller.async_set_member_level(
            member, brightness_pct / 100, transition
        )
        self.async_write_ha_state()

    async def async_identify(self, member: str) -> None:
        """Blink one bulb so that it can be found."""
        self._check_member(member)
        await self.controller.async_identify(member)
