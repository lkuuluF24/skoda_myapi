"""Capteurs exposant les données de lecture du véhicule."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfLength, UnitOfPower, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_VIN, DOMAIN
from .coordinator import SkodaDataUpdateCoordinator
from .util import deep_get


@dataclass(frozen=True, kw_only=True)
class SkodaSensorDescription(SensorEntityDescription):
    value_fn: Callable[[dict[str, Any]], Any] = lambda data: None


SENSOR_DESCRIPTIONS: tuple[SkodaSensorDescription, ...] = (
    SkodaSensorDescription(
        key="state_of_charge",
        translation_key="state_of_charge",
        name="Niveau de batterie",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: deep_get(d, "charging", "status", "battery", "stateOfChargeInPercent"),
    ),
    SkodaSensorDescription(
        key="remaining_range",
        translation_key="remaining_range",
        name="Autonomie électrique restante",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda d: _meters_to_km(
            deep_get(d, "charging", "status", "battery", "remainingCruisingRangeInMeters")
        ),
    ),
    SkodaSensorDescription(
        key="charging_power",
        translation_key="charging_power",
        name="Puissance de charge",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.KILO_WATT,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: deep_get(d, "charging", "status", "chargePowerInKw"),
    ),
    SkodaSensorDescription(
        key="remaining_time_to_full",
        translation_key="remaining_time_to_full",
        name="Temps restant avant charge complète",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: deep_get(
            d, "charging", "status", "remainingTimeToFullyChargedInMinutes"
        ),
    ),
    SkodaSensorDescription(
        key="charging_state",
        translation_key="charging_state",
        name="État de charge",
        icon="mdi:ev-station",
        value_fn=lambda d: deep_get(d, "charging", "status", "state"),
    ),
    SkodaSensorDescription(
        key="charge_target",
        translation_key="charge_target",
        name="Limite de charge configurée",
        native_unit_of_measurement=PERCENTAGE,
        icon="mdi:battery-charging-80",
        value_fn=lambda d: deep_get(
            d, "charging", "settings", "targetStateOfChargeInPercent"
        ),
    ),
    SkodaSensorDescription(
        key="odometer",
        translation_key="odometer",
        name="Kilométrage",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda d: deep_get(d, "odometer", "mileageInKm"),
    ),
    SkodaSensorDescription(
        key="air_conditioning_state",
        translation_key="air_conditioning_state",
        name="État climatisation",
        icon="mdi:air-conditioner",
        value_fn=lambda d: deep_get(d, "airConditioning", "state"),
    ),
    SkodaSensorDescription(
        key="auxiliary_heating_state",
        translation_key="auxiliary_heating_state",
        name="État chauffage auxiliaire",
        icon="mdi:radiator",
        value_fn=lambda d: deep_get(d, "auxiliaryHeating", "state"),
    ),
)


def _meters_to_km(value: Any) -> float | None:
    if value is None:
        return None
    return round(value / 1000, 1)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: SkodaDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        SkodaSensor(coordinator, entry, description)
        for description in SENSOR_DESCRIPTIONS
    )


class SkodaSensor(CoordinatorEntity[SkodaDataUpdateCoordinator], SensorEntity):
    entity_description: SkodaSensorDescription

    def __init__(
        self,
        coordinator: SkodaDataUpdateCoordinator,
        entry: ConfigEntry,
        description: SkodaSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        vin = entry.data[CONF_VIN]
        self._attr_unique_id = f"{vin}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, vin)},
            manufacturer="Škoda",
            name=entry.title,
        )

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator.data)
