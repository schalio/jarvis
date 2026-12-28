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
ENERGY_THRESHOLD = 0.015
SILENCE_DURATION = 1.2  # secondes de silence pour terminer l'enregistrement
MAX_RECORDING = 20      # secondes max


def record_until_release() -> np.ndarray | None:
    """Ancienne méthode : enregistre tant que ESPACE est maintenue."""
    print("\nAppuie et maintiens ESPACE pour parler...")
    keyboard.wait("space", suppress=True)
    print("Enregistrement... (relâche quand tu as fini)")

    recording = []
    start = time.time()

    with sd.InputStream(device=MICROPHONE_DEVICE, samplerate=SAMPLE_RATE, channels=1, dtype="float32") as stream:
        while keyboard.is_pressed("space"):
            data, _ = stream.read(2048)
            recording.append(data.copy())
            if time.time() - start > 30:
                break

    print("\r" + " " * 80 + "\r", end="")

    if not recording:
        print("Rien enregistré.")
        return None

    audio = np.concatenate(recording, axis=0).flatten()
    max_val = np.max(np.abs(audio))
    if max_val > 0:
        audio = audio / max_val * 0.9

    duration = len(audio) / SAMPLE_RATE
    print(f"Audio capturé : {duration:.1f} secondes | max amplitude = {np.max(np.abs(audio)):.3f}")
    return audio


def record_continuous() -> np.ndarray | None:
    """Écoute continue : démarre l'enregistrement dès qu'une voix est détectée."""
    print("\nEn écoute... (parle quand tu veux)")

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
                    print("Voix détectée, enregistrement...")
                    speech_started = True
                recording.append(chunk)
                silence_start = None
            elif speech_started:
                recording.append(chunk)
                if silence_start is None:
                    silence_start = time.time()
                elif time.time() - silence_start > SILENCE_DURATION:
                    break

            # Timeout de sécurité
            if time.time() - start_time > MAX_RECORDING and speech_started:
                break

            # Permet d'interrompre avec Ctrl+C
            if keyboard.is_pressed("esc"):
                print("\nInterrompu.")
                return None

    if not recording or not speech_started:
        return None

    audio = np.concatenate(recording)
    max_val = np.max(np.abs(audio))
    if max_val > 0:
        audio = audio / max_val * 0.9

    duration = len(audio) / SAMPLE_RATE
    print(f"Audio capturé : {duration:.1f} secondes | max amplitude = {np.max(np.abs(audio)):.3f}")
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
