"""
Module météo pour Jarvis.

Utilise Open-Meteo (gratuit, sans clé API).
"""

import json
import urllib.request
from datetime import datetime

# Mulhouse par défaut (modifiable)
LATITUDE = 47.75
LONGITUDE = 7.34

# Codes météo Open-Meteo → description + type d'icône
WEATHER_CODES = {
    0: ("Ensoleillé", "sun"),
    1: ("Plutôt ensoleillé", "sun"),
    2: ("Partiellement nuageux", "cloud_sun"),
    3: ("Nuageux", "cloud"),
    45: ("Brouillard", "fog"),
    48: ("Brouillard", "fog"),
    51: ("Bruine légère", "rain"),
    53: ("Bruine", "rain"),
    55: ("Bruine forte", "rain"),
    61: ("Pluie légère", "rain"),
    63: ("Pluie", "rain"),
    65: ("Pluie forte", "rain"),
    71: ("Neige légère", "snow"),
    73: ("Neige", "snow"),
    75: ("Neige forte", "snow"),
    80: ("Averses", "rain"),
    81: ("Averses", "rain"),
    82: ("Averses fortes", "rain"),
    95: ("Orage", "storm"),
    96: ("Orage", "storm"),
    99: ("Orage", "storm"),
}


def get_weather() -> dict:
    """
    Récupère la météo actuelle.

    Returns:
        Dictionnaire avec température, description et type d'icône.
    """
    try:
        url = (
            f"https://api.open-meteo.com/v1/forecast?"
            f"latitude={LATITUDE}&longitude={LONGITUDE}"
            f"&current=temperature_2m,weather_code"
            f"&timezone=Europe/Paris"
        )

        with urllib.request.urlopen(url, timeout=5) as response:
            data = json.loads(response.read().decode())

        current = data.get("current", {})
        temp = round(current.get("temperature_2m", 0))
        code = current.get("weather_code", 0)

        desc, icon = WEATHER_CODES.get(code, ("Inconnu", "cloud"))

        return {
            "temp": temp,
            "description": desc,
            "icon": icon,
        }

    except Exception as e:
        print(f"[Météo] Erreur : {e}")
        return {
            "temp": "--",
            "description": "Indisponible",
            "icon": "cloud",
        }
