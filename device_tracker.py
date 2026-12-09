"""Traceur de position basé sur `parkingPosition` (dernière position connue)."""
from __future__ import annotations

from homeassistant.components.device_tracker import SourceType, TrackerEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_VIN, DOMAIN
from .coordinator import SkodaDataUpdateCoordinator
from .util import deep_get


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: SkodaDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([SkodaDeviceTracker(coordinator, entry)])


class SkodaDeviceTracker(CoordinatorEntity[SkodaDataUpdateCoordinator], TrackerEntity):
    """Position de stationnement. Absente/`None` quand le véhicule est en mouvement."""

    _attr_icon = "mdi:car"

    def __init__(self, coordinator: SkodaDataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        vin = entry.data[CONF_VIN]
        self._attr_unique_id = f"{vin}_position"
        self._attr_name = "Position"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, vin)})

    @property
    def source_type(self) -> SourceType:
        return SourceType.GPS

    @property
    def latitude(self) -> float | None:
        return deep_get(self.coordinator.data, "parkingPosition", "gpsCoordinates", "latitude")

    @property
    def longitude(self) -> float | None:
        return deep_get(self.coordinator.data, "parkingPosition", "gpsCoordinates", "longitude")

    @property
    def extra_state_attributes(self) -> dict:
        return {
            "address": deep_get(self.coordinator.data, "parkingPosition", "formattedAddress"),
            "state": deep_get(self.coordinator.data, "parkingPosition", "state"),
        }
