# Jarvis

Assistant vocal personnel pour Windows 11.

## Fonctionnalités actuelles

- Reconnaissance vocale (faster-whisper)
- Cerveau local (Ollama)
- Synthèse vocale (edge-tts)
- Recherche internet (DuckDuckGo)
- Activation par touche (ESPACE)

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

## Configuration

Modifie `config.py` pour changer :
- Le modèle Ollama
- Le périphérique micro
- La voix TTS
- etc.
