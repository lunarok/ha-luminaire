"""Config flow for the Luminaire integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import DOMAIN as LIGHT_DOMAIN
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_NAME
from homeassistant.helpers import selector
import voluptuous as vol

from .const import CONF_MEMBERS, DOCS_LANGUAGES, DOCS_URL, DOMAIN, MIN_MEMBERS

STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_NAME): selector.TextSelector(),
        vol.Required(CONF_MEMBERS): selector.EntitySelector(
            selector.EntitySelectorConfig(domain=LIGHT_DOMAIN, multiple=True)
        ),
    }
)


class LuminaireConfigFlow(ConfigFlow, domain=DOMAIN):
    """Create one config entry per luminaire."""

    VERSION = 1
    MINOR_VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the luminaire name and its member bulbs."""
        errors: dict[str, str] = {}
        if user_input is not None:
            name = user_input[CONF_NAME].strip()
            members: list[str] = list(dict.fromkeys(user_input[CONF_MEMBERS]))
            if not name:
                errors[CONF_NAME] = "name_required"
            elif len(members) < MIN_MEMBERS:
                errors[CONF_MEMBERS] = "not_enough_members"
            else:
                self._async_abort_entries_match({CONF_NAME: name})
                return self.async_create_entry(
                    title=name,
                    data={CONF_NAME: name},
                    options={CONF_MEMBERS: members},
                )

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                STEP_USER_SCHEMA, user_input
            ),
            errors=errors,
            description_placeholders={"docs_url": self._docs_url()},
        )

    def _docs_url(self) -> str:
        """Return the documentation link in the user's language when we have it."""
        language = self.hass.config.language.split("-")[0]
        if language not in DOCS_LANGUAGES:
            language = "en"
        return DOCS_URL.format(language=language)
