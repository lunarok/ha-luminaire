"""Config flow for the Luminaire integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import DOMAIN as LIGHT_DOMAIN
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import ATTR_ENTITY_ID, CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er, selector
import voluptuous as vol

from .const import (
    CONF_AREA,
    CONF_BULB,
    CONF_BULB_VERIFY_DELAY,
    CONF_BULBS,
    CONF_CONFIRM,
    CONF_COOL_OFFSET,
    CONF_DEVICE_NAME,
    CONF_DISTRIBUTION,
    CONF_ESTIMATE_POWER,
    CONF_EXTERNAL_CHANGES,
    CONF_GAMMA,
    CONF_GROUP,
    CONF_HIDE_MEMBERS,
    CONF_KELVIN_OFFSET,
    CONF_LOW_LEVEL,
    CONF_LUMENS,
    CONF_MAX_UNAVAILABLE,
    CONF_MEMBERS,
    CONF_MIN_LEVEL,
    CONF_NO_TRANSITION_ON,
    CONF_RADIO_GROUP,
    CONF_REAL_MAX_KELVIN,
    CONF_REAL_MIN_KELVIN,
    CONF_RETRIES,
    CONF_STANDBY_WATTS,
    CONF_START_LEVEL,
    CONF_TAKEOVER,
    CONF_TEMPERATURE_RANGE,
    CONF_VERIFY_DELAY,
    CONF_WARM_OFFSET,
    CONF_WATTS,
    CONF_WHITE_IN_COLOR,
    DEFAULT_DISTRIBUTION,
    DEFAULT_ESTIMATE_POWER,
    DEFAULT_EXTERNAL_CHANGES,
    DEFAULT_GAMMA,
    DEFAULT_HIDE_MEMBERS,
    DEFAULT_LOW_LEVEL,
    DEFAULT_MIN_LEVEL,
    DEFAULT_RETRIES,
    DEFAULT_STANDBY_WATTS,
    DEFAULT_TEMPERATURE_RANGE,
    DEFAULT_VERIFY_DELAY,
    DEFAULT_WHITE_IN_COLOR,
    DOCS_LANGUAGES,
    DOCS_URL,
    DOMAIN,
    EXTERNAL_CHANGES,
    MIN_MEMBERS,
    TEMPERATURE_RANGES,
    WHITE_IN_COLOR,
)
from .distribution import Distribution
from .takeover import (
    GROUP_DOMAIN,
    GroupSnapshot,
    TakeoverError,
    describe,
    entry_title,
    read_group,
)


def _kelvin_selector(low: int, high: int) -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=low,
            max=high,
            step=50,
            unit_of_measurement="K",
            mode=selector.NumberSelectorMode.BOX,
        )
    )


OPTIONS_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_MEMBERS): selector.EntitySelector(
            selector.EntitySelectorConfig(domain=LIGHT_DOMAIN, multiple=True)
        ),
        vol.Required(
            CONF_HIDE_MEMBERS, default=DEFAULT_HIDE_MEMBERS
        ): selector.BooleanSelector(),
        vol.Required(
            CONF_VERIFY_DELAY, default=DEFAULT_VERIFY_DELAY
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=0.5,
                max=60,
                step=0.5,
                unit_of_measurement="s",
                mode=selector.NumberSelectorMode.BOX,
            )
        ),
        vol.Required(CONF_RETRIES, default=DEFAULT_RETRIES): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=0, max=5, step=1, mode=selector.NumberSelectorMode.BOX
            )
        ),
        vol.Required(
            CONF_DISTRIBUTION, default=DEFAULT_DISTRIBUTION
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[mode.value for mode in Distribution],
                translation_key=CONF_DISTRIBUTION,
                mode=selector.SelectSelectorMode.DROPDOWN,
            )
        ),
        vol.Required(
            CONF_LOW_LEVEL, default=DEFAULT_LOW_LEVEL
        ): selector.BooleanSelector(),
        vol.Required(
            CONF_ESTIMATE_POWER, default=DEFAULT_ESTIMATE_POWER
        ): selector.BooleanSelector(),
        vol.Required(
            CONF_EXTERNAL_CHANGES, default=DEFAULT_EXTERNAL_CHANGES
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=list(EXTERNAL_CHANGES),
                translation_key=CONF_EXTERNAL_CHANGES,
                mode=selector.SelectSelectorMode.DROPDOWN,
            )
        ),
        vol.Required(
            CONF_TEMPERATURE_RANGE, default=DEFAULT_TEMPERATURE_RANGE
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=list(TEMPERATURE_RANGES),
                translation_key=CONF_TEMPERATURE_RANGE,
                mode=selector.SelectSelectorMode.DROPDOWN,
            )
        ),
        vol.Required(
            CONF_WHITE_IN_COLOR, default=DEFAULT_WHITE_IN_COLOR
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=list(WHITE_IN_COLOR),
                translation_key=CONF_WHITE_IN_COLOR,
                mode=selector.SelectSelectorMode.DROPDOWN,
            )
        ),
        vol.Optional(CONF_MAX_UNAVAILABLE): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=0, max=20, step=1, mode=selector.NumberSelectorMode.BOX
            )
        ),
        vol.Optional(CONF_RADIO_GROUP): selector.EntitySelector(
            selector.EntitySelectorConfig(domain=LIGHT_DOMAIN)
        ),
    }
)
BULB_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_LUMENS): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=1,
                max=20000,
                step=1,
                unit_of_measurement="lm",
                mode=selector.NumberSelectorMode.BOX,
            )
        ),
        vol.Optional(CONF_WATTS): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=0.1,
                max=200,
                step=0.1,
                unit_of_measurement="W",
                mode=selector.NumberSelectorMode.BOX,
            )
        ),
        vol.Required(
            CONF_MIN_LEVEL, default=DEFAULT_MIN_LEVEL
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=0,
                max=50,
                step=0.5,
                unit_of_measurement="%",
                mode=selector.NumberSelectorMode.BOX,
            )
        ),
        vol.Required(CONF_GAMMA, default=DEFAULT_GAMMA): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=0.3, max=3, step=0.05, mode=selector.NumberSelectorMode.BOX
            )
        ),
        vol.Required(CONF_KELVIN_OFFSET, default=0): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=-1500,
                max=1500,
                step=50,
                unit_of_measurement="K",
                mode=selector.NumberSelectorMode.BOX,
            )
        ),
        vol.Required(CONF_NO_TRANSITION_ON, default=False): selector.BooleanSelector(),
        vol.Required(
            CONF_STANDBY_WATTS, default=DEFAULT_STANDBY_WATTS
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=0,
                max=10,
                step=0.1,
                unit_of_measurement="W",
                mode=selector.NumberSelectorMode.BOX,
            )
        ),
        vol.Optional(CONF_START_LEVEL): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=1,
                max=100,
                step=1,
                unit_of_measurement="%",
                mode=selector.NumberSelectorMode.BOX,
            )
        ),
        vol.Optional(CONF_REAL_MIN_KELVIN): _kelvin_selector(1000, 10000),
        vol.Optional(CONF_REAL_MAX_KELVIN): _kelvin_selector(1000, 10000),
        vol.Optional(CONF_WARM_OFFSET): _kelvin_selector(-1500, 1500),
        vol.Optional(CONF_COOL_OFFSET): _kelvin_selector(-1500, 1500),
        vol.Optional(CONF_BULB_VERIFY_DELAY): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=0.5,
                max=60,
                step=0.5,
                unit_of_measurement="s",
                mode=selector.NumberSelectorMode.BOX,
            )
        ),
    }
)
STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_NAME): selector.TextSelector(),
        vol.Optional(CONF_AREA): selector.AreaSelector(),
    }
).extend(OPTIONS_SCHEMA.schema)


def _prefilled(schema: vol.Schema, saved: dict[str, Any]) -> vol.Schema:
    """Show the saved values in a form, whatever the field.

    A required field gets the saved value as its default too: the frontend
    does not use the suggested value of every required field with a default,
    so saving the form unchanged could reset a setting. An optional field only
    gets it as suggested value, so that it can still be emptied.
    """
    fields: dict[Any, Any] = {}
    for key, value in schema.schema.items():
        name = key.schema
        if name in saved and saved[name] is not None:
            extra = {"default": saved[name]} if isinstance(key, vol.Required) else {}
            marker = type(key)(
                name, description={"suggested_value": saved[name]}, **extra
            )
            fields[marker] = value
        else:
            fields[key] = value
    return vol.Schema(fields)


def _docs_url(language: str) -> str:
    """Return the documentation link in the user's language when we have it."""
    language = language.split("-")[0]
    return DOCS_URL.format(language=language if language in DOCS_LANGUAGES else "en")


def _validate_options(
    hass: HomeAssistant, user_input: dict[str, Any], own_entity_ids: set[str]
) -> tuple[dict[str, Any], dict[str, str]]:
    """Clean the options and return them with the form errors."""
    members = [
        m for m in dict.fromkeys(user_input[CONF_MEMBERS]) if m not in own_entity_ids
    ]
    errors: dict[str, str] = {}
    if len(members) < MIN_MEMBERS:
        errors[CONF_MEMBERS] = "not_enough_members"
    options = {
        CONF_MEMBERS: members,
        CONF_HIDE_MEMBERS: user_input[CONF_HIDE_MEMBERS],
        CONF_VERIFY_DELAY: float(user_input[CONF_VERIFY_DELAY]),
        CONF_RETRIES: int(user_input[CONF_RETRIES]),
        CONF_DISTRIBUTION: user_input[CONF_DISTRIBUTION],
        CONF_LOW_LEVEL: user_input[CONF_LOW_LEVEL],
        CONF_ESTIMATE_POWER: user_input[CONF_ESTIMATE_POWER],
        CONF_EXTERNAL_CHANGES: user_input[CONF_EXTERNAL_CHANGES],
        CONF_TEMPERATURE_RANGE: user_input[CONF_TEMPERATURE_RANGE],
        CONF_WHITE_IN_COLOR: user_input[CONF_WHITE_IN_COLOR],
    }
    if user_input.get(CONF_MAX_UNAVAILABLE) is not None:
        options[CONF_MAX_UNAVAILABLE] = int(user_input[CONF_MAX_UNAVAILABLE])
    if radio_group := user_input.get(CONF_RADIO_GROUP):
        state = hass.states.get(radio_group)
        listed = state.attributes.get(ATTR_ENTITY_ID) if state else None
        if radio_group in own_entity_ids or radio_group in members:
            errors[CONF_RADIO_GROUP] = "radio_group_invalid"
        elif isinstance(listed, list) and set(listed) != set(members):
            # Groups that list their lights must hold exactly these bulbs.
            errors[CONF_RADIO_GROUP] = "radio_group_mismatch"
        options[CONF_RADIO_GROUP] = radio_group
    return options, errors


class LuminaireConfigFlow(ConfigFlow, domain=DOMAIN):
    """Create one config entry per luminaire."""

    VERSION = 1
    MINOR_VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> LuminaireOptionsFlow:
        """Return the options flow."""
        return LuminaireOptionsFlow()

    _snapshot: GroupSnapshot

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Create a new luminaire, or take over an existing light group."""
        return self.async_show_menu(step_id="user", menu_options=["create", "takeover"])

    async def async_step_create(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the luminaire name, its bulbs and how to check them."""
        errors: dict[str, str] = {}
        if user_input is not None:
            name = user_input[CONF_NAME].strip()
            options, errors = _validate_options(self.hass, user_input, set())
            if not name:
                errors[CONF_NAME] = "name_required"
            if not errors:
                # Names are not unique in Home Assistant ("Spots" in two rooms):
                # the area tells them apart in the integration list.
                area = user_input.get(CONF_AREA)
                data = {CONF_NAME: name, CONF_DEVICE_NAME: name}
                if area:
                    data[CONF_AREA] = area
                return self.async_create_entry(
                    title=entry_title(self.hass, name, area),
                    data=data,
                    options=options,
                )

        return self.async_show_form(
            step_id="create",
            data_schema=self.add_suggested_values_to_schema(
                STEP_USER_SCHEMA, user_input
            ),
            errors=errors,
            description_placeholders={"docs_url": _docs_url(self.hass.config.language)},
        )

    async def async_step_takeover(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pick the light group to take over."""
        errors: dict[str, str] = {}
        placeholders = {"docs_url": _docs_url(self.hass.config.language)}
        if user_input is not None:
            try:
                snapshot = read_group(self.hass, user_input[CONF_GROUP])
            except TakeoverError as err:
                errors[CONF_GROUP] = str(err)
            else:
                if len(snapshot.members) < MIN_MEMBERS:
                    errors[CONF_GROUP] = "not_enough_members"
                elif conflict := await self._async_claim_group(snapshot):
                    errors[CONF_GROUP], placeholders["luminaire"] = conflict
                else:
                    self._snapshot = snapshot
                    return await self.async_step_preview()

        return self.async_show_form(
            step_id="takeover",
            data_schema=self._takeover_schema(),
            errors=errors,
            description_placeholders=placeholders,
        )

    @staticmethod
    def _takeover_schema() -> vol.Schema:
        return vol.Schema(
            {
                vol.Required(CONF_GROUP): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain=LIGHT_DOMAIN, integration=GROUP_DOMAIN
                    )
                )
            }
        )

    async def _async_claim_group(
        self, snapshot: GroupSnapshot
    ) -> tuple[str, str] | None:
        """Make this flow the only one taking over the group.

        One luminaire per group, checked on the group's identity, not on its
        name. Return the error and the conflicting luminaire, if any.
        """
        unique_id = snapshot.registry_id
        for entry in self._async_current_entries(include_ignore=False):
            if entry.unique_id == unique_id:
                return "group_taken", entry.title
        for flow in self._async_in_progress(include_uninitialized=True):
            if flow["context"].get("unique_id") == unique_id:
                return "group_in_progress", snapshot.name
        await self.async_set_unique_id(unique_id, raise_on_progress=False)
        return None

    async def async_step_preview(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show what will change; change nothing until confirmed."""
        snapshot = self._snapshot
        errors: dict[str, str] = {}
        if user_input is not None:
            if not user_input.get(CONF_CONFIRM):
                errors[CONF_CONFIRM] = "confirm_required"
            elif (
                self.hass.config_entries.async_get_entry(snapshot.group_entry_id)
                is None
            ):
                # The group went away since it was picked: start over.
                return self.async_show_form(
                    step_id="takeover",
                    data_schema=self._takeover_schema(),
                    errors={CONF_GROUP: "group_gone"},
                    description_placeholders={
                        "docs_url": _docs_url(self.hass.config.language)
                    },
                )
            else:
                await self.hass.config_entries.async_remove(snapshot.group_entry_id)
                return self.async_create_entry(
                    title=entry_title(self.hass, snapshot.name, snapshot.area_id),
                    data={
                        CONF_NAME: snapshot.name,
                        CONF_DEVICE_NAME: snapshot.name,
                        CONF_TAKEOVER: snapshot.as_dict(),
                    },
                    options={
                        CONF_MEMBERS: snapshot.members,
                        CONF_HIDE_MEMBERS: DEFAULT_HIDE_MEMBERS,
                        CONF_VERIFY_DELAY: DEFAULT_VERIFY_DELAY,
                        CONF_RETRIES: DEFAULT_RETRIES,
                        CONF_DISTRIBUTION: DEFAULT_DISTRIBUTION,
                        CONF_LOW_LEVEL: DEFAULT_LOW_LEVEL,
                        CONF_ESTIMATE_POWER: DEFAULT_ESTIMATE_POWER,
                        CONF_EXTERNAL_CHANGES: DEFAULT_EXTERNAL_CHANGES,
                        CONF_TEMPERATURE_RANGE: DEFAULT_TEMPERATURE_RANGE,
                        CONF_WHITE_IN_COLOR: DEFAULT_WHITE_IN_COLOR,
                    },
                )

        return self.async_show_form(
            step_id="preview",
            data_schema=vol.Schema(
                {vol.Required(CONF_CONFIRM, default=False): selector.BooleanSelector()}
            ),
            errors=errors,
            description_placeholders=describe(self.hass, snapshot),
        )


class LuminaireOptionsFlow(OptionsFlow):
    """Change the bulbs, the split and the checks of a luminaire."""

    _bulb: str

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose between the luminaire settings and the settings of one bulb."""
        return self.async_show_menu(step_id="init", menu_options=["settings", "bulb"])

    async def async_step_settings(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the luminaire settings."""
        errors: dict[str, str] = {}
        if user_input is not None:
            own = {
                e.entity_id
                for e in er.async_entries_for_config_entry(
                    er.async_get(self.hass), self.config_entry.entry_id
                )
            }
            options, errors = _validate_options(self.hass, user_input, own)
            if not errors:
                bulbs = {
                    member: settings
                    for member, settings in self.config_entry.options.get(
                        CONF_BULBS, {}
                    ).items()
                    if member in options[CONF_MEMBERS]
                }
                return self.async_create_entry(data={**options, CONF_BULBS: bulbs})

        return self.async_show_form(
            step_id="settings",
            data_schema=self.add_suggested_values_to_schema(
                OPTIONS_SCHEMA, user_input or self.config_entry.options
            ),
            errors=errors,
            description_placeholders={"docs_url": _docs_url(self.hass.config.language)},
        )

    async def async_step_bulb(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pick the bulb to set up."""
        if user_input is not None:
            self._bulb = user_input[CONF_BULB]
            return await self.async_step_bulb_settings()
        members = self.config_entry.options[CONF_MEMBERS]
        options = []
        for member in members:
            state = self.hass.states.get(member)
            name = state.name if state else member
            options.append(
                selector.SelectOptionDict(value=member, label=f"{name} ({member})")
            )
        return self.async_show_form(
            step_id="bulb",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_BULB): selector.SelectSelector(
                        selector.SelectSelectorConfig(options=options)
                    )
                }
            ),
        )

    async def async_step_bulb_settings(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Set one bulb's light output, minimum level and curve."""
        bulbs = dict(self.config_entry.options.get(CONF_BULBS, {}))
        errors: dict[str, str] = {}
        if (
            user_input is not None
            and user_input.get(CONF_REAL_MIN_KELVIN)
            and user_input.get(CONF_REAL_MAX_KELVIN)
            and user_input[CONF_REAL_MIN_KELVIN] >= user_input[CONF_REAL_MAX_KELVIN]
        ):
            errors[CONF_REAL_MAX_KELVIN] = "real_range_invalid"
        if user_input is not None and CONF_MIN_LEVEL in user_input and not errors:
            bulbs[self._bulb] = {
                key: value if isinstance(value, bool) else float(value)
                for key, value in user_input.items()
                if value is not None
            }
            return self.async_create_entry(
                data={**self.config_entry.options, CONF_BULBS: bulbs}
            )

        state = self.hass.states.get(self._bulb)
        return self.async_show_form(
            step_id="bulb_settings",
            data_schema=_prefilled(
                BULB_SCHEMA, user_input if errors else bulbs.get(self._bulb, {})
            ),
            errors=errors,
            description_placeholders={
                "bulb": state.name if state else self._bulb,
                "docs_url": _docs_url(self.hass.config.language),
            },
        )
