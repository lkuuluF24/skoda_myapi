"""Switches : démarrer/arrêter la charge et la climatisation."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import SkodaApiError
from .const import (
    AC_DEFAULT_TARGET_TEMP,
    AUX_HEATING_DEFAULT_DURATION_SECONDS,
    AUX_HEATING_DEFAULT_TARGET_TEMP,
    AUX_HEATING_START_MODE_HEATING,
    CONF_SPIN,
    CONF_VIN,
    DOMAIN,
)
from .coordinator import SkodaDataUpdateCoordinator
from .util import deep_get

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: SkodaDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            SkodaChargingSwitch(coordinator, entry),
            SkodaAirConditioningSwitch(coordinator, entry),
            SkodaAuxiliaryHeatingSwitch(coordinator, entry),
        ]
    )


class _SkodaSwitchBase(CoordinatorEntity[SkodaDataUpdateCoordinator], SwitchEntity):
    def __init__(
        self,
        coordinator: SkodaDataUpdateCoordinator,
        entry: ConfigEntry,
        description: SwitchEntityDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._entry = entry
        vin = entry.data[CONF_VIN]
        self._attr_unique_id = f"{vin}_{description.key}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, vin)})

    async def _refresh_soon(self) -> None:
        # Les endpoints d'action renvoient 202 (accepté) avant que le véhicule
        # n'ait forcément confirmé l'état -> on redemande l'état actuel, en
        # sachant qu'il peut mettre quelques dizaines de secondes à converger.
        await self.coordinator.async_request_refresh()


class SkodaChargingSwitch(_SkodaSwitchBase):
    def __init__(self, coordinator: SkodaDataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(
            coordinator,
            entry,
            SwitchEntityDescription(
                key="charging",
                translation_key="charging",
                name="Charge",
                icon="mdi:ev-station",
            ),
        )

    @property
    def is_on(self) -> bool:
        return deep_get(self.coordinator.data, "charging", "status", "state") == "CHARGING"

    async def async_turn_on(self, **kwargs: Any) -> None:
        try:
            await self.coordinator.api.start_charging()
        except SkodaApiError as err:
            _LOGGER.error("Impossible de démarrer la charge : %s", err)
            raise
        await self._refresh_soon()

    async def async_turn_off(self, **kwargs: Any) -> None:
        try:
            await self.coordinator.api.stop_charging()
        except SkodaApiError as err:
            _LOGGER.error("Impossible d'arrêter la charge : %s", err)
            raise
        await self._refresh_soon()


class SkodaAirConditioningSwitch(_SkodaSwitchBase):
    def __init__(self, coordinator: SkodaDataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(
            coordinator,
            entry,
            SwitchEntityDescription(
                key="air_conditioning",
                translation_key="air_conditioning",
                name="Climatisation",
                icon="mdi:air-conditioner",
            ),
        )

    @property
    def is_on(self) -> bool:
        state = deep_get(self.coordinator.data, "airConditioning", "state")
        return state not in (None, "OFF", "UNKNOWN", "UNSUPPORTED", "COMPLETED")

    async def async_turn_on(self, **kwargs: Any) -> None:
        target_temp = self.coordinator.desired_ac_target_temp or AC_DEFAULT_TARGET_TEMP
        try:
            await self.coordinator.api.start_air_conditioning(target_temp)
        except SkodaApiError as err:
            _LOGGER.error("Impossible de démarrer la climatisation : %s", err)
            raise
        await self._refresh_soon()

    async def async_turn_off(self, **kwargs: Any) -> None:
        try:
            await self.coordinator.api.stop_air_conditioning()
        except SkodaApiError as err:
            _LOGGER.error("Impossible d'arrêter la climatisation : %s", err)
            raise
        await self._refresh_soon()


class SkodaAuxiliaryHeatingSwitch(_SkodaSwitchBase):
    """Chauffage auxiliaire (stationnaire).

    Contrairement à la charge et à la climatisation, cette action exige un
    code SPIN (sécurité physique du véhicule), configurable dans les options
    de l'intégration. Si le SPIN n'est pas renseigné, l'activation échoue
    avec un message explicite plutôt qu'un appel API voué à échouer en 4xx.
    """

    def __init__(self, coordinator: SkodaDataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(
            coordinator,
            entry,
            SwitchEntityDescription(
                key="auxiliary_heating",
                translation_key="auxiliary_heating",
                name="Chauffage auxiliaire",
                icon="mdi:radiator",
            ),
        )

    @property
    def is_on(self) -> bool:
        state = deep_get(self.coordinator.data, "auxiliaryHeating", "state")
        return state not in (None, "OFF", "UNKNOWN", "UNSUPPORTED")

    async def async_turn_on(self, **kwargs: Any) -> None:
        spin = self._entry.options.get(CONF_SPIN, "").strip()
        if not spin:
            raise HomeAssistantError(
                "Aucun code SPIN configuré : allez dans les options de "
                "l'intégration Skoda pour le renseigner (nécessaire pour le "
                "chauffage auxiliaire)."
            )
        target_temp = (
            self.coordinator.desired_aux_heating_target_temp
            or AUX_HEATING_DEFAULT_TARGET_TEMP
        )
        try:
            await self.coordinator.api.start_auxiliary_heating(
                target_temp,
                spin,
                AUX_HEATING_DEFAULT_DURATION_SECONDS,
                AUX_HEATING_START_MODE_HEATING,
            )
        except SkodaApiError as err:
            _LOGGER.error("Impossible de démarrer le chauffage auxiliaire : %s", err)
            raise
        await self._refresh_soon()

    async def async_turn_off(self, **kwargs: Any) -> None:
        try:
            await self.coordinator.api.stop_auxiliary_heating()
        except SkodaApiError as err:
            _LOGGER.error("Impossible d'arrêter le chauffage auxiliaire : %s", err)
            raise
        await self._refresh_soon()
