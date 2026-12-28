# Jarvis

Assistant vocal personnel pour Windows 11.

## Fonctionnalités actuelles

- Reconnaissance vocale (faster-whisper)
- Cerveau local (Ollama)
- Synthèse vocale (edge-tts)
- Recherche internet (DuckDuckGo)
- Contrôle du volume Windows
- Ouverture d'applications (menu Démarrer)
- Activation par touche (ESPACE)
- Arrêt vocal

## Installation

```bash
# Créer un environnement Python 3.12
py -3.12 -m venv venv
venv\Scripts\activate

# Installer les dépendances
pip install -r requirements.txt
```

## Lancement

```bash
python main.py
```

Maintiens la touche **ESPACE** pour parler.

## Commandes utiles

### Volume
- "Monte le volume" / "Baisse le volume"
- "Volume à 50 %"
- "Mute" / "Coupe le son"
- "Quel est le volume ?"

### Applications
- "Ouvre Chrome"
- "Lance Spotify"
- "Ouvre l'explorateur"
- "Démarre la calculatrice"

### Arrêt
- "Arrête" / "Stop" / "Au revoir" / "Quitte"

## Configuration

Modifie `config.py` pour changer :
- Le modèle Ollama
- Le périphérique micro
- La voix TTS
- etc.
