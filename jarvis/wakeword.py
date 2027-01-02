import time
import numpy as np
import sounddevice as sd
import openwakeword
import keyboard
import pygame
from openwakeword.model import Model
from config import MICROPHONE_DEVICE, SAMPLE_RATE

# Modèle pré-entraîné "hey jarvis"
oww_model = None

# Push-to-talk clavier (secours)
PTT_KEYS = ["@"]
PTT_SCAN_CODE = 41

# Push-to-talk manette
# Bouton 0 = souvent A / Croix sur la plupart des manettes
PTT_JOY_BUTTON = 0
_joystick = None

# Flag pour éviter les déclenchements simultanés
_activation_lock = False


def init_wakeword():
    global oww_model
    if oww_model is None:
        print("Téléchargement / chargement du modèle wake word...")
        openwakeword.utils.download_models()
        oww_model = Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")
        print("Modèle wake word chargé.")


def _init_joystick():
    """Initialise la première manette détectée (si pas déjà fait)."""
    global _joystick
    if _joystick is not None:
        return
    try:
        if not pygame.get_init():
            pygame.init()
        if not pygame.joystick.get_init():
            pygame.joystick.init()
        count = pygame.joystick.get_count()
        if count > 0:
            _joystick = pygame.joystick.Joystick(0)
            _joystick.init()
            print(f"[Wake] Manette détectée : {_joystick.get_name()}")
        else:
            print("[Wake] Aucune manette détectée")
    except Exception as e:
        print(f"[Wake] Erreur init manette : {e}")


def _is_keyboard_ptt() -> bool:
    """Vérifie la touche clavier."""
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
    """Vérifie le bouton manette."""
    if _joystick is None:
        return False
    try:
        pygame.event.pump()
        if _joystick.get_button(PTT_JOY_BUTTON):
            return True
    except Exception:
        pass
    return False


def _is_ptt_pressed() -> bool:
    """Clavier ou manette."""
    return _is_keyboard_ptt() or _is_joy_ptt()


def wait_for_activation(threshold: float = 0.5) -> str | None:
    """
    Écoute en continu jusqu'à :
    - détection de 'Hey Jarvis' → retourne "wake"
    - appui sur push-to-talk (clavier ou manette) → retourne "ptt"

    Returns:
        "wake", "ptt" ou None (interruption).
    """
    global _activation_lock
    if _activation_lock:
        print("[Wake] Lock actif, attente...")
        return None

    init_wakeword()
    _init_joystick()

    print("\nEn écoute... (dis 'Hey Jarvis', touche @ ou bouton manette)")

    frame_length = 1280  # 80 ms à 16 kHz

    stream = None
    try:
        stream = sd.InputStream(
            device=MICROPHONE_DEVICE,
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="int16",
            blocksize=frame_length,
        )
        stream.start()

        while True:
            # Priorité au push-to-talk
            if _is_ptt_pressed():
                print("Push-to-talk détecté !")
                _activation_lock = True
                return "ptt"

            data, overflowed = stream.read(frame_length)
            if overflowed:
                continue

            audio_frame = data.flatten()
            prediction = oww_model.predict(audio_frame)
            score = prediction.get("hey_jarvis", 0)

            if score > threshold:
                if _is_ptt_pressed():
                    print("Push-to-talk détecté (prioritaire) !")
                    _activation_lock = True
                    return "ptt"

                print(f"Wake word détecté ! (score: {score:.2f})")
                _activation_lock = True
                return "wake"

            if keyboard.is_pressed("esc"):
                return None

    except KeyboardInterrupt:
        return None
    except Exception as e:
        print(f"[Wake] Erreur : {e}")
        return None
    finally:
        if stream is not None:
            try:
                stream.stop()
                stream.close()
            except Exception:
                pass


def release_activation():
    """À appeler après la fin de l'enregistrement pour réautoriser l'écoute."""
    global _activation_lock
    _activation_lock = False
    print("[Wake] Lock libéré")
