"""Entité de base commune à toutes les plateformes Škoda."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_VIN, DOMAIN
from .coordinator import SkodaDataUpdateCoordinator


class SkodaEntity(CoordinatorEntity[SkodaDataUpdateCoordinator]):
    """Rattache l'entité à l'appareil du véhicule.

    `has_entity_name` : HA préfixe le nom de l'entité par celui de l'appareil,
    c'est-à-dire le nom choisi lors de la configuration (titre de l'entrée).
    Exemple : appareil « Elroq » -> `sensor.elroq_niveau_de_batterie`.
    Plusieurs véhicules peuvent ainsi coexister sans collision d'entity_id.
    """

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: SkodaDataUpdateCoordinator, entry: ConfigEntry, key: str
    ) -> None:
        super().__init__(coordinator)
        vin = entry.data[CONF_VIN]
        # unique_id inchangé par rapport aux versions précédentes (VIN_clé),
        # pour ne pas recréer les entités existantes.
        self._attr_unique_id = f"{vin}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, vin)},
            manufacturer="Škoda",
            name=entry.title,
            serial_number=vin,
        )
