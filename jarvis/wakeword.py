import time
import numpy as np
import sounddevice as sd
import openwakeword
import keyboard
from openwakeword.model import Model
from config import MICROPHONE_DEVICE, SAMPLE_RATE

# Modèle pré-entraîné "hey jarvis"
oww_model = None

# Touche push-to-talk : touche à gauche du 1 (détectée comme '@', scan_code 41)
PTT_KEYS = ["@"]
PTT_SCAN_CODE = 41

# Flag pour éviter les déclenchements simultanés
_activation_lock = False


def init_wakeword():
    global oww_model
    if oww_model is None:
        print("Téléchargement / chargement du modèle wake word...")
        openwakeword.utils.download_models()
        oww_model = Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")
        print("Modèle wake word chargé.")


def _is_ptt_pressed() -> bool:
    """Vérifie si la touche @ (scan 41) est pressée."""
    try:
        if keyboard.is_pressed("@"):
            return True
    except Exception:
        pass
    # Fallback sur le scan code
    try:
        if keyboard.is_pressed(PTT_SCAN_CODE):
            return True
    except Exception:
        pass
    return False


def wait_for_activation(threshold: float = 0.5) -> str | None:
    """
    Écoute en continu jusqu'à :
    - détection de 'Hey Jarvis' → retourne "wake"
    - appui sur la touche push-to-talk → retourne "ptt"

    Le flux micro est fermé avant de retourner pour éviter les conflits.

    Returns:
        "wake", "ptt" ou None (interruption).
    """
    global _activation_lock
    if _activation_lock:
        print("[Wake] Lock actif, attente...")
        return None

    init_wakeword()
    print("\nEn écoute... (dis 'Hey Jarvis' ou maintiens la touche @)")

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
                # Vérifie que le PTT n'a pas été pressé pendant le calcul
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
        # Ferme toujours le flux avant de sortir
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
