# Jarvis

Assistant vocal personnel pour Windows 11.

## Fonctionnalités actuelles

- Reconnaissance vocale (faster-whisper)
- Cerveau local (Ollama)
- Synthèse vocale (edge-tts)
- Recherche internet + actualités (Google Actualités)
- Contrôle du volume Windows
- Ouverture d'applications
- Écoute continue avec mot d'activation ("Jarvis")
- Arrêt vocal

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

Dis **"Jarvis"** suivi de ta demande.

## Commandes utiles

### Volume
- "Jarvis, monte le volume"
- "Jarvis, volume à 40 %"

### Applications
- "Jarvis, ouvre Chrome"
- "Jarvis, lance Deezer"

### Actualités
- "Jarvis, quelles sont les dernières actualités ?"

### Arrêt
- "Jarvis, arrête" / "Jarvis, au revoir"
