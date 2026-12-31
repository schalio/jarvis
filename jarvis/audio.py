"""
Module audio de Jarvis.

Gère :
- L'enregistrement de la commande après le wake word
- Push-to-talk avec réduction de volume (ducking)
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
from jarvis.volume import get_volume, set_volume


# Seuil d'énergie pour détecter la voix (ajustable)
ENERGY_THRESHOLD = 0.02
SILENCE_DURATION = 1.0  # secondes de silence pour terminer l'enregistrement
MAX_RECORDING = 15      # secondes max

# Push-to-talk
PTT_KEY = "ctrl"          # Touche à maintenir
PTT_DUCK_VOLUME = 25      # Volume pendant l'enregistrement (%)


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


def wait_for_ptt() -> bool:
    """Attend que la touche push-to-talk soit appuyée."""
    print(f"\nPush-to-talk : maintiens '{PTT_KEY}' pour parler")
    while True:
        if keyboard.is_pressed(PTT_KEY):
            return True
        if keyboard.is_pressed("esc"):
            return False
        time.sleep(0.05)


def record_ptt() -> np.ndarray | None:
    """
    Enregistre tant que la touche push-to-talk est maintenue.
    Baisse le volume pendant l'enregistrement et le restaure à la fin.

    Returns:
        Tableau numpy de l'audio, ou None si rien n'a été capté.
    """
    print(f"Enregistrement (relâche '{PTT_KEY}' pour terminer)...")

    # Ducking : sauvegarde et baisse le volume
    original_volume = get_volume()
    try:
        set_volume(PTT_DUCK_VOLUME)
    except Exception:
        original_volume = None

    recording = []
    start_time = time.time()

    try:
        with sd.InputStream(device=MICROPHONE_DEVICE, samplerate=SAMPLE_RATE, channels=1, dtype="float32", blocksize=2048) as stream:
            while keyboard.is_pressed(PTT_KEY):
                data, _ = stream.read(2048)
                chunk = data.copy().flatten()
                recording.append(chunk)

                if time.time() - start_time > MAX_RECORDING:
                    break

                if keyboard.is_pressed("esc"):
                    return None

    finally:
        # Restaure le volume quoi qu'il arrive
        if original_volume is not None:
            try:
                set_volume(original_volume)
            except Exception:
                pass

    if not recording:
        print("Rien enregistré.")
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
