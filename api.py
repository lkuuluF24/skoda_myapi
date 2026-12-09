"""Client minimal pour la MyŠkoda Public API.

Documentation source : myskoda-public-api.yaml (OpenAPI 3.0.3) fourni par
l'utilisateur. Toutes les routes ci-dessous correspondent exactement aux
`operationId` de cette spécification ; aucune route n'a été inventée.
"""
from __future__ import annotations

import logging
from typing import Any

import aiohttp
import async_timeout

_LOGGER = logging.getLogger(__name__)

BASE_URL = "https://public.api.connect.skoda-auto.cz"
REQUEST_TIMEOUT = 30


class SkodaApiError(Exception):
    """Erreur générique renvoyée par l'API (4xx/5xx)."""

    def __init__(self, status: int, detail: str) -> None:
        super().__init__(f"HTTP {status}: {detail}")
        self.status = status
        self.detail = detail


class SkodaAuthError(SkodaApiError):
    """401 (clé expirée) ou 403 (clé non autorisée pour ce véhicule/opération)."""


class SkodaOperationNotPossibleError(SkodaApiError):
    """422 : le véhicule ne peut pas exécuter l'opération (non supportée / désactivée)."""


class SkodaRateLimitError(SkodaApiError):
    """429 : limite de requêtes atteinte, ou véhicule qui refuse temporairement."""


class SkodaApiClient:
    """Enveloppe fine autour des endpoints REST exposés par la spec fournie."""

    def __init__(self, session: aiohttp.ClientSession, vin: str, api_token: str) -> None:
        self._session = session
        self._vin = vin
        self._headers = {
            "X-API-Key": api_token,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    async def _request(
        self, method: str, path: str, json: dict[str, Any] | None = None
    ) -> dict[str, Any] | None:
        url = f"{BASE_URL}{path}"
        try:
            async with async_timeout.timeout(REQUEST_TIMEOUT):
                async with self._session.request(
                    method, url, headers=self._headers, json=json
                ) as resp:
                    if resp.status in (401, 403):
                        detail = await self._safe_detail(resp)
                        raise SkodaAuthError(resp.status, detail)
                    if resp.status == 422:
                        detail = await self._safe_detail(resp)
                        raise SkodaOperationNotPossibleError(resp.status, detail)
                    if resp.status == 429:
                        detail = await self._safe_detail(resp)
                        raise SkodaRateLimitError(resp.status, detail)
                    if resp.status >= 400:
                        detail = await self._safe_detail(resp)
                        raise SkodaApiError(resp.status, detail)
                    if resp.status == 202 or resp.content_length in (0, None):
                        return None
                    return await resp.json()
        except aiohttp.ClientError as err:
            raise SkodaApiError(0, str(err)) from err

    @staticmethod
    async def _safe_detail(resp: aiohttp.ClientResponse) -> str:
        try:
            data = await resp.json(content_type=None)
            if isinstance(data, dict):
                return str(data.get("detail") or data.get("title") or data)
            return str(data)
        except Exception:  # noqa: BLE001 - on ne veut jamais planter sur le parsing d'erreur
            return await resp.text()

    # -- Lecture ----------------------------------------------------------

    async def get_vehicle(self, include: str | None = None) -> dict[str, Any]:
        path = f"/api/v1/vehicles/{self._vin}"
        if include:
            path += f"?include={include}"
        result = await self._request("GET", path)
        return result or {}

    # -- Charge -------------------------------------------------------------

    async def start_charging(self) -> None:
        await self._request("POST", f"/api/v1/vehicles/{self._vin}/charging/start")

    async def stop_charging(self) -> None:
        await self._request("POST", f"/api/v1/vehicles/{self._vin}/charging/stop")

    async def set_charging_limit(self, target_soc_percent: int) -> None:
        await self._request(
            "PUT",
            f"/api/v1/vehicles/{self._vin}/charging/limit",
            json={"targetStateOfChargeInPercent": target_soc_percent},
        )

    async def set_charge_mode(self, charge_mode: str) -> None:
        await self._request(
            "PUT",
            f"/api/v1/vehicles/{self._vin}/charging/mode",
            json={"chargeMode": charge_mode},
        )

    # -- Climatisation --------------------------------------------------------

    async def start_air_conditioning(
        self, target_temperature_c: float, without_external_power: bool = True
    ) -> None:
        await self._request(
            "POST",
            f"/api/v1/vehicles/{self._vin}/air-conditioning/start",
            json={
                "targetTemperature": {
                    "value": target_temperature_c,
                    "unit": "CELSIUS",
                },
                "airConditioningWithoutExternalPower": without_external_power,
            },
        )

    async def stop_air_conditioning(self) -> None:
        await self._request("POST", f"/api/v1/vehicles/{self._vin}/air-conditioning/stop")

    # -- Ventilation active ---------------------------------------------------

    async def start_active_ventilation(self) -> None:
        await self._request("POST", f"/api/v1/vehicles/{self._vin}/active-ventilation/start")

    async def stop_active_ventilation(self) -> None:
        await self._request("POST", f"/api/v1/vehicles/{self._vin}/active-ventilation/stop")

    # -- Chauffage auxiliaire ---------------------------------------------------
    # Note : contrairement à la climatisation et la charge, `startAuxiliaryHeating`
    # exige un code SPIN (sécurité physique du véhicule). `stopAuxiliaryHeating`
    # n'a besoin d'aucun corps de requête.

    async def start_auxiliary_heating(
        self,
        target_temperature_c: float,
        spin: str,
        duration_seconds: int,
        start_mode: str = "HEATING",
    ) -> None:
        await self._request(
            "POST",
            f"/api/v1/vehicles/{self._vin}/auxiliary-heating/start",
            json={
                "targetTemperature": {
                    "value": target_temperature_c,
                    "unit": "CELSIUS",
                },
                "spin": spin,
                "durationInSeconds": duration_seconds,
                "startMode": start_mode,
            },
        )

    async def stop_auxiliary_heating(self) -> None:
        await self._request("POST", f"/api/v1/vehicles/{self._vin}/auxiliary-heating/stop")
