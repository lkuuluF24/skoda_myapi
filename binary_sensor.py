"""Binary sensors dérivés de l'état du véhicule.

Important : cette API ne fournit aucun endpoint pour VERROUILLER/DÉVERROUILLER
le véhicule. L'état de verrouillage ci-dessous est donc en LECTURE SEULE
(remonté par le véhicule), il n'y a pas d'entité `lock.` actionnable.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_VIN, DOMAIN
from .coordinator import SkodaDataUpdateCoordinator
from .util import deep_get


@dataclass(frozen=True, kw_only=True)
class SkodaBinarySensorDescription(BinarySensorEntityDescription):
    value_fn: Callable[[dict[str, Any]], bool | None] = lambda data: None


BINARY_SENSOR_DESCRIPTIONS: tuple[SkodaBinarySensorDescription, ...] = (
    SkodaBinarySensorDescription(
        key="locked",
        translation_key="locked",
        name="Déverrouillé",
        device_class=BinarySensorDeviceClass.LOCK,  # on = déverrouillé (lecture seule)
        value_fn=lambda d: _lock_to_bool(deep_get(d, "status", "overall", "locked")),
    ),
    SkodaBinarySensorDescription(
        key="windows_open",
        translation_key="windows_open",
        name="Fenêtres ouvertes",
        device_class=BinarySensorDeviceClass.WINDOW,
        value_fn=lambda d: _open_to_bool(deep_get(d, "status", "overall", "windows")),
    ),
    SkodaBinarySensorDescription(
        key="is_charging",
        translation_key="is_charging",
        name="En charge",
        device_class=BinarySensorDeviceClass.BATTERY_CHARGING,
        value_fn=lambda d: deep_get(d, "charging", "status", "state") == "CHARGING",
    ),
    # Chauffage des vitres : l'API n'expose que le STATUT, aucune action pour
    # l'activer/le désactiver à la demande (ce réglage se pilote depuis
    # l'app MySkoda ou automatiquement avec la climatisation).
    SkodaBinarySensorDescription(
        key="window_heating_front",
        translation_key="window_heating_front",
        name="Chauffage vitre avant",
        device_class=BinarySensorDeviceClass.HEAT,
        value_fn=lambda d: _on_off_to_bool(
            deep_get(d, "airConditioning", "windowHeating", "front")
        ),
    ),
    SkodaBinarySensorDescription(
        key="window_heating_rear",
        translation_key="window_heating_rear",
        name="Chauffage vitre arrière",
        device_class=BinarySensorDeviceClass.HEAT,
        value_fn=lambda d: _on_off_to_bool(
            deep_get(d, "airConditioning", "windowHeating", "rear")
        ),
    ),
)


def _lock_to_bool(value: str | None) -> bool | None:
    if value == "YES":
        return False  # verrouillé
    if value == "NO":
        return True  # déverrouillé
    return None  # UNKNOWN / absent


def _open_to_bool(value: str | None) -> bool | None:
    if value in ("OPEN",):
        return True
    if value in ("CLOSED",):
        return False
    return None  # UNKNOWN / UNSUPPORTED / absent


def _on_off_to_bool(value: str | None) -> bool | None:
    if value == "ON":
        return True
    if value == "OFF":
        return False
    return None  # UNKNOWN / UNSUPPORTED / absent


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: SkodaDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        SkodaBinarySensor(coordinator, entry, description)
        for description in BINARY_SENSOR_DESCRIPTIONS
    )


class SkodaBinarySensor(CoordinatorEntity[SkodaDataUpdateCoordinator], BinarySensorEntity):
    entity_description: SkodaBinarySensorDescription

    def __init__(
        self,
        coordinator: SkodaDataUpdateCoordinator,
        entry: ConfigEntry,
        description: SkodaBinarySensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        vin = entry.data[CONF_VIN]
        self._attr_unique_id = f"{vin}_{description.key}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, vin)})

    @property
    def is_on(self) -> bool | None:
        return self.entity_description.value_fn(self.coordinator.data)
