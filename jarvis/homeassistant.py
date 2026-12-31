"""
Intégration Home Assistant pour Jarvis.

Permet de lire les états et de contrôler les appareils via l'API REST.
"""

import requests
from config import HA_URL, HA_TOKEN

HEADERS = {
    "Authorization": f"Bearer {HA_TOKEN}",
    "Content-Type": "application/json",
}


def get_state(entity_id: str) -> dict | None:
    """
    Récupère l'état d'une entité.

    Args:
        entity_id: ID de l'entité (ex. light.chambre_plafond).

    Returns:
        Dictionnaire de l'état ou None en cas d'erreur.
    """
    try:
        url = f"{HA_URL}/api/states/{entity_id}"
        response = requests.get(url, headers=HEADERS, timeout=5)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"[HA] Erreur get_state {entity_id}: {e}")
        return None


def get_all_states() -> list[dict] | None:
    """
    Récupère l'état de toutes les entités.

    Returns:
        Liste des états ou None en cas d'erreur.
    """
    try:
        url = f"{HA_URL}/api/states"
        response = requests.get(url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"[HA] Erreur get_all_states: {e}")
        return None


def call_service(domain: str, service: str, entity_id: str, data: dict | None = None) -> bool:
    """
    Appelle un service Home Assistant.

    Args:
        domain: Domaine (ex. light, switch, fan).
        service: Service (ex. turn_on, turn_off).
        entity_id: ID de l'entité cible.
        data: Données supplémentaires optionnelles.

    Returns:
        True si succès, False sinon.
    """
    try:
        url = f"{HA_URL}/api/services/{domain}/{service}"
        payload = {"entity_id": entity_id}
        if data:
            payload.update(data)
        response = requests.post(url, headers=HEADERS, json=payload, timeout=5)
        response.raise_for_status()
        return True
    except Exception as e:
        print(f"[HA] Erreur call_service {domain}.{service} sur {entity_id}: {e}")
        return False


def turn_on(entity_id: str, brightness: int | None = None) -> bool:
    """Allume une entité (lumière, switch, fan...)."""
    domain = entity_id.split(".")[0]
    data = {}
    if brightness is not None and domain == "light":
        data["brightness"] = brightness
    return call_service(domain, "turn_on", entity_id, data or None)


def turn_off(entity_id: str) -> bool:
    """Éteint une entité."""
    domain = entity_id.split(".")[0]
    return call_service(domain, "turn_off", entity_id)


def get_temperature(entity_id: str) -> float | None:
    """Récupère la température d'un capteur."""
    state = get_state(entity_id)
    if not state:
        return None
    try:
        return float(state.get("state"))
    except (TypeError, ValueError):
        return None


def get_humidity(entity_id: str) -> float | None:
    """Récupère l'humidité d'un capteur."""
    state = get_state(entity_id)
    if not state:
        return None
    try:
        return float(state.get("state"))
    except (TypeError, ValueError):
        return None
