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
PTT_KEYS = ["@"]
PTT_SCAN_CODE = 41
PTT_JOY_BUTTON = 0        # Bouton manette (souvent A / Croix)
PTT_DUCK_VOLUME = 20      # Volume pendant l'enregistrement (%)

_joystick = None


def _init_joystick():
    """Initialise la première manette si disponible."""
    global _joystick
    if _joystick is not None:
        return
    try:
        if not pygame.get_init():
            pygame.init()
        if not pygame.joystick.get_init():
            pygame.joystick.init()
        if pygame.joystick.get_count() > 0:
            _joystick = pygame.joystick.Joystick(0)
            _joystick.init()
    except Exception:
        pass


def _is_keyboard_ptt() -> bool:
    try:
        if keyboard.is_pressed("@"):
            return True
    except Exception:
        pass
    try:
        if keyboard.is_pressed(PTT_SCAN_CODE):
            return True
    except Exception:
        pass
    return False


def _is_joy_ptt() -> bool:
    if _joystick is None:
        _init_joystick()
    if _joystick is None:
        return False
    try:
        pygame.event.pump()
        return bool(_joystick.get_button(PTT_JOY_BUTTON))
    except Exception:
        return False


def _is_ptt_pressed() -> bool:
    """Clavier ou manette."""
    return _is_keyboard_ptt() or _is_joy_ptt()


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
    Enregistre tant que le push-to-talk est maintenu (clavier ou manette).
    Baisse le volume pendant l'enregistrement et le restaure à la fin.

    Returns:
        Tableau numpy de l'audio, ou None si rien n'a été capté.
    """
    print("[PTT] Début enregistrement")

    original_volume = get_volume()
    print(f"[PTT] Volume système avant : {original_volume}%")

    ducked = False
    try:
        set_volume(PTT_DUCK_VOLUME)
        print(f"[PTT] Volume baissé à {PTT_DUCK_VOLUME}%")
        ducked = True
    except Exception as e:
        print(f"[PTT] Erreur baisse volume : {e}")

    recording = []
    start_time = time.time()

    stream = _open_input_stream(2048)
    if stream is None:
        if ducked:
            try:
                set_volume(original_volume)
                print("[PTT] Volume restauré (erreur micro)")
            except Exception:
                pass
        return None

    try:
        while _is_ptt_pressed():
            data, overflowed = stream.read(2048)
            if overflowed:
                continue

            chunk = data.copy().flatten()
            recording.append(chunk)

            if time.time() - start_time > MAX_RECORDING:
                print("[PTT] Durée max atteinte")
                break

            if keyboard.is_pressed("esc"):
                print("[PTT] Interrompu")
                return None

    finally:
        try:
            stream.stop()
            stream.close()
        except Exception:
            pass

        if ducked:
            try:
                set_volume(original_volume)
                print(f"[PTT] Volume restauré à {original_volume}%")
            except Exception as e:
                print(f"[PTT] Erreur restauration : {e}")

    if not recording:
        print("[PTT] Rien enregistré")
        return None

    audio = np.concatenate(recording)
    max_val = np.max(np.abs(audio))
    if max_val > 0:
        audio = audio / max_val * 0.9

    duration = len(audio) / SAMPLE_RATE
    print(f"[PTT] Audio capturé : {duration:.1f}s")
    return audio


def play_audio_file(path: str):
    """
    Joue un fichier audio avec pygame (Sound) et le supprime ensuite.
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
