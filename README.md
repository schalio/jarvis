# Jarvis

Assistant vocal personnel pour Windows 11.

## Fonctionnalités actuelles

- Reconnaissance vocale (faster-whisper)
- Cerveau local (Ollama)
- Synthèse vocale (edge-tts)
- Recherche internet (DuckDuckGo)
- Contrôle du volume Windows
- Ouverture d'applications (menu Démarrer + Microsoft Store)
- Écoute continue (détection de voix)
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

Jarvis écoute en continu. Parle quand tu veux.

## Commandes utiles

### Volume
- "Monte le volume" / "Baisse le volume"
- "Volume à 50 %"
- "Mute" / "Coupe le son"

### Applications
- "Ouvre Chrome"
- "Lance Deezer"
- "Ouvre l'explorateur"

### Arrêt
- "Arrête" / "Au revoir" / "Quitte"

## Configuration

Modifie `config.py` et les seuils dans `jarvis/audio.py` si besoin.
