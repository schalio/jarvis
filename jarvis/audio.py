"""
Module audio de Jarvis.

Gère :
- L'enregistrement de la commande après le wake word
- La lecture des fichiers audio (réponses vocales)
"""

import sounddevice as sd
import numpy as np
import pygame
import uuid
import os
import time
import keyboard
from config import MICROPHONE_DEVICE, SAMPLE_RATE


# Seuil d'énergie pour détecter la voix (ajustable)
ENERGY_THRESHOLD = 0.02
SILENCE_DURATION = 1.0  # secondes de silence pour terminer l'enregistrement
MAX_RECORDING = 15      # secondes max


def _ensure_mixer():
    """S'assure que le mixer pygame est initialisé."""
    if not pygame.mixer.get_init():
        pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)


def record_command() -> np.ndarray | None:
    """
    Enregistre la commande après le wake word.

    Returns:
        Tableau numpy de l'audio, ou None si rien n'a été capté.
    """
    print("Je t'écoute...")

    recording = []
    speech_started = False
    silence_start = None
    start_time = time.time()

    with sd.InputStream(device=MICROPHONE_DEVICE, samplerate=SAMPLE_RATE, channels=1, dtype="float32", blocksize=2048) as stream:
        while True:
            data, _ = stream.read(2048)
            chunk = data.copy().flatten()
            energy = np.max(np.abs(chunk))

            if energy > ENERGY_THRESHOLD:
                if not speech_started:
                    speech_started = True
                recording.append(chunk)
                silence_start = None
            elif speech_started:
                recording.append(chunk)
                if silence_start is None:
                    silence_start = time.time()
                elif time.time() - silence_start > SILENCE_DURATION:
                    break

            # Timeout
            if time.time() - start_time > MAX_RECORDING and speech_started:
                break

            if keyboard.is_pressed("esc"):
                print("\nInterrompu.")
                return None

    if not recording or not speech_started:
        print("Rien entendu.")
        return None

    audio = np.concatenate(recording)
    max_val = np.max(np.abs(audio))
    if max_val > 0:
        audio = audio / max_val * 0.9

    duration = len(audio) / SAMPLE_RATE
    print(f"Audio capturé : {duration:.1f} secondes")
    return audio


def play_audio_file(path: str):
    """
    Joue un fichier audio avec pygame (Sound) et le supprime ensuite.

    Utilise Sound plutôt que music pour une libération plus rapide.

    Args:
        path: Chemin du fichier audio à jouer.
    """
    try:
        _ensure_mixer()
        sound = pygame.mixer.Sound(path)
        channel = sound.play()

        # Attend la fin de la lecture avec un timeout de sécurité
        start = time.time()
        while channel.get_busy() and (time.time() - start) < 30:
            pygame.time.wait(50)

    except Exception as e:
        print(f"[Audio] Erreur de lecture : {e}")
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
