import edge_tts
import asyncio
import uuid
from jarvis.audio import play_audio_file
from jarvis.utils import nettoyer_pour_voix
from config import TTS_VOICE


async def _generate_and_play(text: str):
    mp3_path = f"jarvis_{uuid.uuid4().hex[:8]}.mp3"
    communicate = edge_tts.Communicate(text, TTS_VOICE)
    await communicate.save(mp3_path)
    play_audio_file(mp3_path)


def speak(text: str):
    """Synthétise et joue le texte (après nettoyage vocal)."""
    if not text:
        return
    texte_propre = nettoyer_pour_voix(text)
    asyncio.run(_generate_and_play(texte_propre))
