"""
Module de reconnaissance vocale (STT) pour Jarvis.

Utilise faster-whisper pour transcrire l'audio en texte.
"""

from faster_whisper import WhisperModel
from config import WHISPER_MODEL, WHISPER_DEVICE, WHISPER_COMPUTE_TYPE

model = None


def load_model():
    """
    Charge le modèle Whisper.

    À appeler au démarrage avant de passer en écoute.
    """
    global model
    if model is None:
        print("Chargement du modèle Whisper...")
        model = WhisperModel(WHISPER_MODEL, device=WHISPER_DEVICE, compute_type=WHISPER_COMPUTE_TYPE)
        print("Modèle Whisper chargé.")


def transcribe(audio) -> str:
    """
    Transcrit un tableau numpy audio en texte.

    Args:
        audio: Tableau numpy de l'audio.

    Returns:
        Texte transcrit.
    """
    if model is None:
        load_model()

    print("Transcription en cours...")
    segments, info = model.transcribe(
        audio,
        language="fr",
        beam_size=5,
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=500)
    )

    texts = []
    for segment in segments:
        print(f"  Segment : '{segment.text}'")
        texts.append(segment.text)

    text = " ".join(texts).strip()
    print(f"Langue : {info.language} ({info.language_probability:.2f})")
    return text
