"""Entités number : limite de charge (%) et température cible de climatisation."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.number import NumberEntity, NumberEntityDescription, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import SkodaApiError
from .const import (
    AC_DEFAULT_TARGET_TEMP,
    AC_TARGET_TEMP_MAX,
    AC_TARGET_TEMP_MIN,
    AC_TARGET_TEMP_STEP,
    CHARGE_LIMIT_MAX,
    CHARGE_LIMIT_MIN,
    CHARGE_LIMIT_STEP,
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
            SkodaChargeLimitNumber(coordinator, entry),
            SkodaAcTargetTemperatureNumber(coordinator, entry),
        ]
    )


class SkodaChargeLimitNumber(CoordinatorEntity[SkodaDataUpdateCoordinator], NumberEntity):
    """Limite de charge cible (%). Écrit via PUT charging/limit."""

    _attr_native_min_value = CHARGE_LIMIT_MIN
    _attr_native_max_value = CHARGE_LIMIT_MAX
    _attr_native_step = CHARGE_LIMIT_STEP
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_mode = NumberMode.SLIDER
    _attr_icon = "mdi:battery-charging-80"

    def __init__(self, coordinator: SkodaDataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self.entity_description = NumberEntityDescription(
            key="charge_limit", translation_key="charge_limit", name="Limite de charge"
        )
        vin = entry.data[CONF_VIN]
        self._attr_unique_id = f"{vin}_charge_limit"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, vin)})

    @property
    def native_value(self) -> float | None:
        return deep_get(
            self.coordinator.data, "charging", "settings", "targetStateOfChargeInPercent"
        )

    async def async_set_native_value(self, value: float) -> None:
        try:
            await self.coordinator.api.set_charging_limit(int(value))
        except SkodaApiError as err:
            _LOGGER.error(
                "Le véhicule a refusé la limite de charge %s%% (valeurs typiquement "
                "acceptées : 50-100 par pas de 10) : %s",
                value,
                err,
            )
            raise
        await self.coordinator.async_request_refresh()


class SkodaAcTargetTemperatureNumber(
    CoordinatorEntity[SkodaDataUpdateCoordinator], NumberEntity
):
    """Température cible de la climatisation.

    L'API ne permet pas de changer la cible sans (re)démarrer la
    climatisation : régler cette valeur relance donc `air-conditioning/start`
    si la climatisation est déjà active, et met simplement à jour la valeur
    utilisée au prochain démarrage sinon.
    """

    _attr_native_min_value = AC_TARGET_TEMP_MIN
    _attr_native_max_value = AC_TARGET_TEMP_MAX
    _attr_native_step = AC_TARGET_TEMP_STEP
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_mode = NumberMode.BOX
    _attr_icon = "mdi:thermometer"

    def __init__(self, coordinator: SkodaDataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self.entity_description = NumberEntityDescription(
            key="ac_target_temperature",
            translation_key="ac_target_temperature",
            name="Température cible climatisation",
        )
        vin = entry.data[CONF_VIN]
        self._attr_unique_id = f"{vin}_ac_target_temperature"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, vin)})

    @property
    def native_value(self) -> float | None:
        reported = deep_get(self.coordinator.data, "airConditioning", "targetTemperature", "value")
        if reported is not None:
            return reported
        return self.coordinator.desired_ac_target_temp or AC_DEFAULT_TARGET_TEMP

    async def async_set_native_value(self, value: float) -> None:
        self.coordinator.desired_ac_target_temp = value

        ac_state = deep_get(self.coordinator.data, "airConditioning", "state")
        is_running = ac_state not in (None, "OFF", "UNKNOWN", "UNSUPPORTED", "COMPLETED")
        if is_running:
            try:
                await self.coordinator.api.start_air_conditioning(value)
            except SkodaApiError as err:
                _LOGGER.error("Impossible de mettre à jour la température cible : %s", err)
                raise
            await self.coordinator.async_request_refresh()
        else:
            # Rien à envoyer tant que la clim n'est pas démarrée : on met
            # juste à jour l'affichage local.
            self.async_write_ha_state()
