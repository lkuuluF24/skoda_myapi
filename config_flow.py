"""Config flow : demande le VIN et le jeton d'API MyŠkoda."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .api import SkodaApiClient, SkodaApiError, SkodaAuthError
from .const import CONF_API_TOKEN, CONF_SPIN, CONF_VIN, DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)

DEFAULT_NAME = "Škoda"

STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_NAME, default=DEFAULT_NAME): str,
        vol.Required(CONF_VIN): str,
        vol.Required(CONF_API_TOKEN): str,
    }
)


class SkodaMyApiConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Gère la création d'une entrée de configuration."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            vin = user_input[CONF_VIN].strip().upper()
            api_token = user_input[CONF_API_TOKEN].strip()
            # Le nom choisi devient le titre de l'entrée et le nom de l'appareil :
            # HA s'en sert pour préfixer les entity_id (ex. sensor.elroq_...).
            name = user_input[CONF_NAME].strip() or DEFAULT_NAME

            if len(vin) != 17:
                errors[CONF_VIN] = "invalid_vin"
            else:
                await self.async_set_unique_id(vin)
                self._abort_if_unique_id_configured()

                session = async_get_clientsession(self.hass)
                client = SkodaApiClient(session, vin, api_token)
                try:
                    # Requête minimale pour valider VIN + clé sans tirer toutes
                    # les données du véhicule.
                    await client.get_vehicle(include="info")
                except SkodaAuthError:
                    errors["base"] = "invalid_auth"
                except SkodaApiError as err:
                    _LOGGER.debug("Erreur lors de la validation du compte : %s", err)
                    errors["base"] = "cannot_connect"
                else:
                    return self.async_create_entry(
                        title=name,
                        data={CONF_VIN: vin, CONF_API_TOKEN: api_token},
                    )

        return self.async_show_form(
            step_id="user", data_schema=STEP_USER_SCHEMA, errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> SkodaMyApiOptionsFlow:
        return SkodaMyApiOptionsFlow(config_entry)


class SkodaMyApiOptionsFlow(config_entries.OptionsFlow):
    """Permet d'ajuster l'intervalle de rafraîchissement."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        if user_input is not None:
            # Un champ SPIN vide veut dire "pas de chauffage auxiliaire" : on
            # le stocke tel quel (chaîne vide), _get_spin() dans __init__.py
            # traite "" comme "non configuré".
            return self.async_create_entry(title="", data=user_input)

        current_scan_interval = self._config_entry.options.get(
            "scan_interval", DEFAULT_SCAN_INTERVAL
        )
        current_spin = self._config_entry.options.get(CONF_SPIN, "")
        schema = vol.Schema(
            {
                vol.Optional("scan_interval", default=current_scan_interval): vol.All(
                    vol.Coerce(int), vol.Range(min=60, max=3600)
                ),
                vol.Optional(CONF_SPIN, default=current_spin): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
