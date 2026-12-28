# Jarvis

Assistant vocal personnel pour Windows 11.

## Fonctionnalités actuelles

- Wake word local ("Hey Jarvis" avec openWakeWord)
- Reconnaissance vocale (faster-whisper)
- Cerveau local (Ollama)
- Synthèse vocale (edge-tts)
- Recherche internet + actualités (Google Actualités)
- Contrôle du volume Windows
- Ouverture d'applications

## Installation

```bash
py -3.12 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Lancement

```bash
python main.py
```

Dis **"Hey Jarvis"** puis ta demande.

## Exemples

- "Hey Jarvis, quelle heure est-il ?"
- "Hey Jarvis, ouvre Chrome"
- "Hey Jarvis, quelles sont les actualités ?"
- "Hey Jarvis, au revoir"
