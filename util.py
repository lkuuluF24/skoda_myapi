"""Utilitaires internes."""
from __future__ import annotations

from typing import Any


def deep_get(data: dict[str, Any] | None, *keys: str, default: Any = None) -> Any:
    """Accède à data[k1][k2][...] en renvoyant `default` si une clé manque.

    Nécessaire car chaque partie de la réponse (`charging`, `airConditioning`,
    `parkingPosition`, ...) peut être totalement absente si le véhicule ne la
    supporte pas, si elle est désactivée, ou si sa récupération a échoué
    (voir `errors` dans la réponse de l'API).
    """
    current: Any = data
    for key in keys:
        if not isinstance(current, dict):
            return default
        current = current.get(key)
    return current if current is not None else default
