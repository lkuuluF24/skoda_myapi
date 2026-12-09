"""Boutons : ventilation active (start/stop) et rafraîchissement manuel."""
from __future__ import annotations

import logging

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import SkodaApiError
from .const import CONF_VIN, DOMAIN
from .coordinator import SkodaDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: SkodaDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            SkodaStartVentilationButton(coordinator, entry),
            SkodaStopVentilationButton(coordinator, entry),
            SkodaRefreshButton(coordinator, entry),
        ]
    )


class _SkodaButtonBase(CoordinatorEntity[SkodaDataUpdateCoordinator], ButtonEntity):
    def __init__(
        self,
        coordinator: SkodaDataUpdateCoordinator,
        entry: ConfigEntry,
        description: ButtonEntityDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        vin = entry.data[CONF_VIN]
        self._attr_unique_id = f"{vin}_{description.key}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, vin)})


class SkodaStartVentilationButton(_SkodaButtonBase):
    def __init__(self, coordinator: SkodaDataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(
            coordinator,
            entry,
            ButtonEntityDescription(
                key="start_active_ventilation",
                translation_key="start_active_ventilation",
                name="Démarrer la ventilation active",
                icon="mdi:fan",
            ),
        )

    async def async_press(self) -> None:
        try:
            await self.coordinator.api.start_active_ventilation()
        except SkodaApiError as err:
            _LOGGER.error("Impossible de démarrer la ventilation active : %s", err)
            raise
        await self.coordinator.async_request_refresh()


class SkodaStopVentilationButton(_SkodaButtonBase):
    def __init__(self, coordinator: SkodaDataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(
            coordinator,
            entry,
            ButtonEntityDescription(
                key="stop_active_ventilation",
                translation_key="stop_active_ventilation",
                name="Arrêter la ventilation active",
                icon="mdi:fan-off",
            ),
        )

    async def async_press(self) -> None:
        try:
            await self.coordinator.api.stop_active_ventilation()
        except SkodaApiError as err:
            _LOGGER.error("Impossible d'arrêter la ventilation active : %s", err)
            raise
        await self.coordinator.async_request_refresh()


class SkodaRefreshButton(_SkodaButtonBase):
    def __init__(self, coordinator: SkodaDataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(
            coordinator,
            entry,
            ButtonEntityDescription(
                key="refresh",
                translation_key="refresh",
                name="Rafraîchir les données",
                icon="mdi:refresh",
                entity_category=EntityCategory.DIAGNOSTIC,
            ),
        )

    async def async_press(self) -> None:
        await self.coordinator.async_request_refresh()
