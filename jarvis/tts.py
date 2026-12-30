"""
Module de synthèse vocale pour Jarvis.

Teste Piper TTS (local, voix française Siwis) avec repli sur edge-tts.
"""

import asyncio
import uuid
import os
import wave
import numpy as np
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

# Chemin du modèle Siwis
PIPER_MODEL = "fr_FR-siwis-medium.onnx"
PIPER_CONFIG = "fr_FR-siwis-medium.onnx.json"


def _download_piper_model():
    """Télécharge le modèle Siwis si nécessaire."""
    if os.path.exists(PIPER_MODEL) and os.path.exists(PIPER_CONFIG):
        return True

    print("[TTS] Téléchargement du modèle Piper Siwis...")
    try:
        import urllib.request
        base_url = "https://huggingface.co/rhasspy/piper-voices/resolve/main/fr/fr_FR/siwis/medium/"
        urllib.request.urlretrieve(base_url + PIPER_MODEL, PIPER_MODEL)
        urllib.request.urlretrieve(base_url + PIPER_CONFIG, PIPER_CONFIG)
        print("[TTS] Modèle téléchargé.")
        return True
    except Exception as e:
        print(f"[TTS] Erreur de téléchargement : {e}")
        return False


def _speak_piper(text: str):
    """
    Synthétise avec Piper (voix Siwis).

    Args:
        text: Texte à synthétiser.
    """
    if not _download_piper_model():
        _speak_edge(text)
        return

    try:
        voice = PiperVoice.load(PIPER_MODEL, config_path=PIPER_CONFIG)
        wav_path = f"jarvis_{uuid.uuid4().hex[:8]}.wav"

        # Récupère les samples audio bruts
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

        # Écrit le WAV manuellement
        with wave.open(wav_path, "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(22050)
            wav_file.writeframes(audio_array.tobytes())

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

    Utilise Piper (Siwis) si disponible, sinon edge-tts.

    Args:
        text: Texte à prononcer.
    """
    if not text:
        return

    texte_propre = nettoyer_pour_voix(text)

    if PIPER_AVAILABLE:
        _speak_piper(texte_propre)
    else:
        _speak_edge(texte_propre)
