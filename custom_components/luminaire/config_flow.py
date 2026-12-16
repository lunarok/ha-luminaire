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
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er, selector
import voluptuous as vol

from .const import (
    CONF_HIDE_MEMBERS,
    CONF_MEMBERS,
    CONF_RETRIES,
    CONF_VERIFY_DELAY,
    DEFAULT_HIDE_MEMBERS,
    DEFAULT_RETRIES,
    DEFAULT_VERIFY_DELAY,
    DOCS_LANGUAGES,
    DOCS_URL,
    DOMAIN,
    MIN_MEMBERS,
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
    }
)
STEP_USER_SCHEMA = vol.Schema(
    {vol.Required(CONF_NAME): selector.TextSelector()}
).extend(OPTIONS_SCHEMA.schema)


def _docs_url(language: str) -> str:
    """Return the documentation link in the user's language when we have it."""
    language = language.split("-")[0]
    return DOCS_URL.format(language=language if language in DOCS_LANGUAGES else "en")


def _validate_options(
    user_input: dict[str, Any], own_entity_ids: set[str]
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
    }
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

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the luminaire name, its bulbs and how to check them."""
        errors: dict[str, str] = {}
        if user_input is not None:
            name = user_input[CONF_NAME].strip()
            options, errors = _validate_options(user_input, set())
            if not name:
                errors[CONF_NAME] = "name_required"
            if not errors:
                self._async_abort_entries_match({CONF_NAME: name})
                return self.async_create_entry(
                    title=name, data={CONF_NAME: name}, options=options
                )

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                STEP_USER_SCHEMA, user_input
            ),
            errors=errors,
            description_placeholders={"docs_url": _docs_url(self.hass.config.language)},
        )


class LuminaireOptionsFlow(OptionsFlow):
    """Change the bulbs and the checks of a luminaire."""

    async def async_step_init(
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
            options, errors = _validate_options(user_input, own)
            if not errors:
                return self.async_create_entry(data=options)

        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                OPTIONS_SCHEMA, user_input or self.config_entry.options
            ),
            errors=errors,
            description_placeholders={"docs_url": _docs_url(self.hass.config.language)},
        )
