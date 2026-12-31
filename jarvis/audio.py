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


def _open_input_stream(blocksize: int = 2048):
    """Ouvre un flux micro avec retry si le device est occupé."""
    for attempt in range(3):
        try:
            stream = sd.InputStream(
                device=MICROPHONE_DEVICE,
                samplerate=SAMPLE_RATE,
                channels=1,
                dtype="float32",
                blocksize=blocksize,
            )
            stream.start()
            return stream
        except Exception as e:
            if attempt == 2:
                print(f"[Audio] Impossible d'ouvrir le micro : {e}")
                return None
            time.sleep(0.15)
    return None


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

    stream = _open_input_stream(2048)
    if stream is None:
        return None

    try:
        while True:
            data, overflowed = stream.read(2048)
            if overflowed:
                continue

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

            if time.time() - start_time > MAX_RECORDING and speech_started:
                break

            if keyboard.is_pressed("esc"):
                print("\nInterrompu.")
                return None
    finally:
        try:
            stream.stop()
            stream.close()
        except Exception:
            pass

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


def record_ptt() -> np.ndarray | None:
    """
    Enregistre tant que la touche push-to-talk est maintenue.
    Baisse le volume pendant l'enregistrement et le restaure à la fin.

    Returns:
        Tableau numpy de l'audio, ou None si rien n'a été capté.
    """
    print(f"[PTT] Enregistrement (relâche '{PTT_KEY}' pour terminer)...")

    # Ducking : sauvegarde et baisse le volume
    original_volume = get_volume()
    print(f"[PTT] Volume avant : {original_volume}%")

    try:
        set_volume(PTT_DUCK_VOLUME)
        print(f"[PTT] Volume baissé à {PTT_DUCK_VOLUME}%")
    except Exception as e:
        print(f"[PTT] Erreur baisse volume : {e}")
        original_volume = None

    recording = []
    start_time = time.time()

    stream = _open_input_stream(2048)
    if stream is None:
        # Restaure le volume si on n'a pas pu ouvrir le micro
        if original_volume is not None:
            try:
                set_volume(original_volume)
                print(f"[PTT] Volume restauré à {original_volume}% (erreur micro)")
            except Exception:
                pass
        return None

    try:
        while keyboard.is_pressed(PTT_KEY):
            data, overflowed = stream.read(2048)
            if overflowed:
                continue

            chunk = data.copy().flatten()
            recording.append(chunk)

            if time.time() - start_time > MAX_RECORDING:
                break

            if keyboard.is_pressed("esc"):
                return None

    finally:
        try:
            stream.stop()
            stream.close()
        except Exception:
            pass

        # Restaure toujours le volume
        if original_volume is not None:
            try:
                set_volume(original_volume)
                print(f"[PTT] Volume restauré à {original_volume}%")
            except Exception as e:
                print(f"[PTT] Erreur restauration volume : {e}")

    if not recording:
        print("[PTT] Rien enregistré.")
        return None

    audio = np.concatenate(recording)
    max_val = np.max(np.abs(audio))
    if max_val > 0:
        audio = audio / max_val * 0.9

    duration = len(audio) / SAMPLE_RATE
    print(f"[PTT] Audio capturé : {duration:.1f} secondes")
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
