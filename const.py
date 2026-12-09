"""Constantes pour l'intégration Škoda (API officielle Connect)."""

DOMAIN = "skoda_myapi"

CONF_VIN = "vin"
CONF_API_TOKEN = "api_token"
CONF_SPIN = "spin"

# Intervalle de rafraîchissement par défaut (secondes).
# L'API applique un rate-limit (headers RateLimit-*) : on reste volontairement
# prudent par défaut. Ajustable via les options de l'intégration.
DEFAULT_SCAN_INTERVAL = 300  # 5 minutes

# Parties de la réponse /api/v1/vehicles/{vin} dont l'intégration a besoin.
VEHICLE_INCLUDE = (
    "status,odometer,charging,airConditioning,auxiliaryHeating,parkingPosition,operations"
)

PLATFORMS = [
    "sensor",
    "binary_sensor",
    "switch",
    "number",
    "button",
    "device_tracker",
]

# Bornes observées / documentées par l'API pour la limite de charge.
# La doc indique : "Vehicles typically accept values between 50 and 100 in
# steps of 10 and reject other values." -> c'est indicatif, pas une garantie
# constructeur pour TOUS les modèles ; le véhicule peut refuser une valeur (422).
CHARGE_LIMIT_MIN = 50
CHARGE_LIMIT_MAX = 100
CHARGE_LIMIT_STEP = 10

AC_TARGET_TEMP_MIN = 16.0
AC_TARGET_TEMP_MAX = 30.0
AC_TARGET_TEMP_STEP = 0.5
AC_DEFAULT_TARGET_TEMP = 21.0

# Le schéma TargetTemperature de l'API ne documente pas de bornes min/max
# explicites : on reprend par prudence les mêmes bornes que la climatisation
# (StartAirConditioningConfiguration réutilise exactement le même schéma
# TargetTemperature), mais ce n'est pas garanti identique pour tous les
# véhicules équipés d'un chauffage auxiliaire.
AUX_HEATING_TARGET_TEMP_MIN = AC_TARGET_TEMP_MIN
AUX_HEATING_TARGET_TEMP_MAX = AC_TARGET_TEMP_MAX
AUX_HEATING_TARGET_TEMP_STEP = AC_TARGET_TEMP_STEP
AUX_HEATING_DEFAULT_TARGET_TEMP = AC_DEFAULT_TARGET_TEMP
# Valeur d'exemple de la documentation de l'API (StartAuxiliaryHeatingConfiguration).
AUX_HEATING_DEFAULT_DURATION_SECONDS = 600
AUX_HEATING_START_MODE_HEATING = "HEATING"

ATTR_AC_TARGET_TEMP = "ac_target_temperature"
