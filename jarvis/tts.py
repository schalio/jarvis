"""
Module de synthèse vocale pour Jarvis.

Utilise Piper TTS en local :
- Siwis pour le français
- Lessac pour l'anglais
Repli sur edge-tts si Piper n'est pas disponible.
"""

import asyncio
import uuid
import os
import wave
import numpy as np
import re
from jarvis.audio import play_audio_file
from jarvis.utils import nettoyer_pour_voix
from config import TTS_VOICE

# Tentative d'import de Piper
try:
    from piper import PiperVoice
    PIPER_AVAILABLE = True
    print("[TTS] Piper disponible")
except ImportError:
    PIPER_AVAILABLE = False
    print("[TTS] Piper non installé, utilisation d'edge-tts")

# Modèles
MODELS = {
    "fr": ("fr_FR-siwis-medium.onnx", "fr_FR-siwis-medium.onnx.json",
           "https://huggingface.co/rhasspy/piper-voices/resolve/main/fr/fr_FR/siwis/medium/"),
    "en": ("en_US-lessac-medium.onnx", "en_US-lessac-medium.onnx.json",
           "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/"),
}


def _download_model(lang: str) -> bool:
    """Télécharge le modèle si nécessaire."""
    model, config, base_url = MODELS[lang]
    if os.path.exists(model) and os.path.exists(config):
        return True

    print(f"[TTS] Téléchargement du modèle {lang}...")
    try:
        import urllib.request
        urllib.request.urlretrieve(base_url + model, model)
        urllib.request.urlretrieve(base_url + config, config)
        print(f"[TTS] Modèle {lang} téléchargé.")
        return True
    except Exception as e:
        print(f"[TTS] Erreur de téléchargement ({lang}) : {e}")
        return False


def _detect_language(text: str) -> str:
    """
    Détecte si le texte contient suffisamment d'anglais.
    """
    english_indicators = [
        "the", "and", "is", "in", "to", "of", "for", "with", "on", "at",
        "this", "that", "from", "your", "you", "are", "have", "not", "be",
        "our", "sale", "runs", "through", "new", "year", "eve", "receipt",
        "games", "epic", "nintendo"
    ]

    words = re.findall(r"\b\w+\b", text.lower())
    if not words:
        return "fr"

    english_count = sum(1 for w in words if w in english_indicators)

    if english_count >= 4 or (english_count / len(words) > 0.2):
        return "en"
    return "fr"


def _preprocess_text(text: str) -> str:
    """Nettoie le texte pour une meilleure prononciation."""
    # Températures
    text = text.replace("°C", " degrés Celsius")
    text = text.replace("°c", " degrés Celsius")
    text = text.replace("°", " degrés")

    # Unités
    text = text.replace("km/h", " kilomètres heure")
    text = text.replace("km / h", " kilomètres heure")
    text = text.replace("%", " pour cent")

    return text


def _speak_piper(text: str):
    """
    Synthétise avec Piper (Siwis ou Lessac selon la langue).

    Args:
        text: Texte à synthétiser.
    """
    lang = _detect_language(text)
    if not _download_model(lang):
        _speak_edge(text)
        return

    model, config, _ = MODELS[lang]

    try:
        voice = PiperVoice.load(model, config_path=config)
        wav_path = f"jarvis_{uuid.uuid4().hex[:8]}.wav"

        audio_chunks = []
        for chunk in voice.synthesize(text):
            if hasattr(chunk, "audio_int16_bytes"):
                audio_chunks.append(chunk.audio_int16_bytes)
            elif isinstance(chunk, bytes):
                audio_chunks.append(chunk)

        if not audio_chunks:
            raise ValueError("Aucun audio généré")

        audio_bytes = b"".join(audio_chunks)
        audio_array = np.frombuffer(audio_bytes, dtype=np.int16)

        with wave.open(wav_path, "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(22050)
            wav_file.writeframes(audio_array.tobytes())

        print(f"[TTS] Voix {lang.upper()} utilisée")
        play_audio_file(wav_path)
    except Exception as e:
        print(f"[TTS] Erreur Piper : {e}")
        _speak_edge(text)


async def _generate_edge(text: str):
    """Génère l'audio avec edge-tts."""
    import edge_tts
    mp3_path = f"jarvis_{uuid.uuid4().hex[:8]}.mp3"
    communicate = edge_tts.Communicate(text, TTS_VOICE)
    await communicate.save(mp3_path)
    play_audio_file(mp3_path)


def _speak_edge(text: str):
    """Synthétise avec edge-tts."""
    asyncio.run(_generate_edge(text))


def speak(text: str):
    """
    Synthétise et joue le texte.

    Utilise Piper (Siwis/Lessac) si disponible, sinon edge-tts.

    Args:
        text: Texte à prononcer.
    """
    if not text:
        return

    texte_propre = _preprocess_text(nettoyer_pour_voix(text))

    if PIPER_AVAILABLE:
        _speak_piper(texte_propre)
    else:
        _speak_edge(texte_propre)
