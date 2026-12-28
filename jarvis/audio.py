import sounddevice as sd
import numpy as np
import pygame
import uuid
import os
import time
import keyboard
from config import MICROPHONE_DEVICE, SAMPLE_RATE


pygame.mixer.init()

# Seuil d'énergie pour détecter la voix (ajustable)
ENERGY_THRESHOLD = 0.02
SILENCE_DURATION = 1.0  # secondes de silence pour terminer l'enregistrement
MAX_RECORDING = 15      # secondes max


def record_command() -> np.ndarray | None:
    """Enregistre la commande après le wake word."""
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
    """Joue un fichier audio avec pygame et le supprime ensuite."""
    try:
        pygame.mixer.music.load(path)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            pygame.time.wait(100)
    finally:
        pygame.mixer.music.unload()
        try:
            os.remove(path)
        except OSError:
            pass
