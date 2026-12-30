# Jarvis

Assistant vocal personnel pour Windows, inspiré de Jarvis (Iron Man).

## Fonctionnalités

- **Wake word** : activation par « Hey Jarvis » (openWakeWord)
- **Reconnaissance vocale** : faster-whisper
- **Synthèse vocale** : Piper TTS (local, voix Siwis FR + Lessac EN)
- **Cerveau** : modèle local via Ollama
- **Recherche web** et actualités (Google Actualités)
- **Calendrier Google** (lecture et création)
- **Gmail** (lecture des mails non lus)
- **Contrôle du volume** Windows
- **Ouverture d'applications** (Menu Démarrer + Microsoft Store)
- **HUD** graphique déplaçable avec animations et couleurs de statut

## Prérequis

- **Python 3.12** (ne pas utiliser 3.14, problème avec pygame)
- Ollama avec un modèle chargé (ex. `huihui_ai/qwen3-abliterated`)
- Microphone

## Installation

```bash
git clone https://github.com/schalio/jarvis.git
cd jarvis

# Utiliser Python 3.12 explicitement
py -3.12 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Configuration

### Calendrier Google

1. Créer un projet sur [Google Cloud Console](https://console.cloud.google.com/)
2. Activer l'API Google Calendar
3. Créer des identifiants OAuth (Application de bureau)
4. Télécharger le fichier et le renommer en `credentials.json`
5. Le placer à la racine du projet
6. Ajouter ton compte Gmail comme utilisateur de test dans l'écran de consentement OAuth

### Microphone

Le périphérique micro est défini dans `config.py` (`MICROPHONE_DEVICE`).

## Lancement

```bash
python main.py
```

Dis **« Hey Jarvis »** suivi de ta demande.

Pour quitter : **« Hey Jarvis, au revoir »**

## Structure du projet

```
jarvis/
├── main.py                 # Boucle principale
├── config.py               # Configuration
├── jarvis/
│   ├── audio.py            # Enregistrement audio
│   ├── stt.py              # Transcription (Whisper)
│   ├── tts.py              # Synthèse vocale (Piper)
│   ├── brain.py            # Routage des commandes + LLM
│   ├── wakeword.py         # Détection « Hey Jarvis »
│   ├── hud.py              # Interface graphique
│   ├── volume.py           # Contrôle du volume
│   ├── apps.py             # Ouverture d'applications
│   ├── calendar_google.py  # Calendrier Google
│   ├── gmail_google.py     # Gmail
│   ├── search.py           # Recherche web / actualités
│   └── utils.py            # Utilitaires
└── requirements.txt
```

## Commandes vocales utiles

- « Quelle heure est-il ? »
- « Qu'est-ce que j'ai aujourd'hui ? »
- « Quelle est la météo à Mulhouse ? »
- « Quelles sont les actualités ? »
- « Lis mes derniers mails »
- « Ouvre Chrome »
- « Volume à 30 % »
- « Au revoir »
