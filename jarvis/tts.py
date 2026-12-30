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
import sounddevice as sd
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
    """Détecte si le texte est majoritairement anglais."""
    english_indicators = [
        "the", "and", "is", "in", "to", "of", "for", "with", "on", "at",
        "this", "that", "from", "your", "you", "are", "have", "not", "be",
        "our", "sale", "runs", "through", "new", "year", "eve", "receipt"
    ]

    words = re.findall(r"\b\w+\b", text.lower())
    if not words:
        return "fr"

    english_count = sum(1 for w in words if w in english_indicators)

    if english_count >= 4 or (english_count / len(words) > 0.22):
        return "en"
    return "fr"


def _split_emails(text: str) -> list:
    """Découpe une réponse de mails en segments individuels."""
    parts = re.split(r"\.\s*De ", text)
    segments = []
    for i, part in enumerate(parts):
        if i == 0:
            segments.append(part.strip())
        else:
            segments.append("De " + part.strip())
    return [s for s in segments if s]


def _play_audio_array(audio: np.ndarray, sample_rate: int = 22050):
    """Joue un tableau numpy directement avec sounddevice."""
    try:
        sd.play(audio, sample_rate)
        sd.wait()
    except Exception as e:
        print(f"[TTS] Erreur de lecture : {e}")


def _speak_piper_segment(text: str, lang: str):
    """Synthétise un segment et le joue directement."""
    if not _download_model(lang):
        _speak_edge(text)
        return

    model, config, _ = MODELS[lang]

    try:
        voice = PiperVoice.load(model, config_path=config)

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

        print(f"[TTS] Voix {lang.upper()} utilisée")
        _play_audio_array(audio_array, 22050)

    except Exception as e:
        print(f"[TTS] Erreur Piper : {e}")
        _speak_edge(text)


def _speak_piper(text: str):
    """Synthétise avec Piper."""
    if text.count("De ") >= 2 and ". De " in text:
        segments = _split_emails(text)
        for segment in segments:
            lang = _detect_language(segment)
            _speak_piper_segment(segment, lang)
    else:
        lang = _detect_language(text)
        _speak_piper_segment(text, lang)


async def _generate_edge(text: str):
    """Génère l'audio avec edge-tts."""
    import edge_tts
    from jarvis.audio import play_audio_file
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

    texte_propre = nettoyer_pour_voix(text)

    if PIPER_AVAILABLE:
        _speak_piper(texte_propre)
    else:
        _speak_edge(texte_propre)
