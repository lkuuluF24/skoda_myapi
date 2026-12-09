"""DataUpdateCoordinator pour l'intégration Škoda (API officielle Connect)."""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import SkodaApiClient, SkodaApiError, SkodaAuthError
from .const import DOMAIN, VEHICLE_INCLUDE

_LOGGER = logging.getLogger(__name__)


class SkodaDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Interroge périodiquement GET /api/v1/vehicles/{vin} et stocke `vehicle`."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        api: SkodaApiClient,
        vin: str,
        scan_interval: int,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN}_{vin}",
            update_interval=timedelta(seconds=scan_interval),
        )
        self.api = api
        self.vin = vin
        # Valeur "désirée" pour la climatisation, utilisée quand on démarre l'AC
        # depuis l'entité number/switch (l'API ne permet pas de définir une
        # température cible sans démarrer la climatisation).
        self.desired_ac_target_temp: float | None = None
        # Idem pour le chauffage auxiliaire (température cible séparée de
        # celle de la climatisation, même si les deux réutilisent souvent la
        # même plage 16-30°C côté API).
        self.desired_aux_heating_target_temp: float | None = None

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            response = await self.api.get_vehicle(include=VEHICLE_INCLUDE)
        except SkodaAuthError as err:
            raise UpdateFailed(f"Authentification refusée : {err.detail}") from err
        except SkodaApiError as err:
            raise UpdateFailed(f"Erreur API Škoda : {err.detail}") from err
        return response.get("vehicle", {})
