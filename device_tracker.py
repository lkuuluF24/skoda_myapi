"""Traceur de position basé sur `parkingPosition` (dernière position connue)."""
from __future__ import annotations

from homeassistant.components.device_tracker import SourceType, TrackerEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import SkodaDataUpdateCoordinator
from .entity import SkodaEntity
from .util import deep_get


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: SkodaDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([SkodaDeviceTracker(coordinator, entry)])


class SkodaDeviceTracker(SkodaEntity, TrackerEntity):
    """Position de stationnement. Absente/`None` quand le véhicule est en mouvement."""

    _attr_icon = "mdi:car"

    def __init__(self, coordinator: SkodaDataUpdateCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "position")
        self._attr_name = "Position"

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
