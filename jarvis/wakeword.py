import numpy as np
import sounddevice as sd
import openwakeword
import keyboard
from openwakeword.model import Model
from config import MICROPHONE_DEVICE, SAMPLE_RATE

# Modèle pré-entraîné "hey jarvis"
oww_model = None

# Touche push-to-talk (doit correspondre à celle de audio.py)
PTT_KEY = "ctrl"


def init_wakeword():
    global oww_model
    if oww_model is None:
        print("Téléchargement / chargement du modèle wake word...")
        # Télécharge les modèles pré-entraînés si nécessaire
        openwakeword.utils.download_models()
        oww_model = Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")
        print("Modèle wake word chargé.")


def wait_for_activation(threshold: float = 0.5) -> str | None:
    """
    Écoute en continu jusqu'à :
    - détection de 'Hey Jarvis' → retourne "wake"
    - appui sur la touche push-to-talk → retourne "ptt"

    Returns:
        "wake", "ptt" ou None (interruption).
    """
    init_wakeword()
    print("\nEn écoute... (dis 'Hey Jarvis' ou maintiens Ctrl)")

    # openWakeWord attend des frames de 1280 samples (80 ms à 16 kHz)
    frame_length = 1280

    try:
        with sd.InputStream(device=MICROPHONE_DEVICE, samplerate=SAMPLE_RATE, channels=1, dtype="int16", blocksize=frame_length) as stream:
            while True:
                # Vérifie le push-to-talk en priorité
                if keyboard.is_pressed(PTT_KEY):
                    print("Push-to-talk détecté !")
                    return "ptt"

                data, _ = stream.read(frame_length)
                audio_frame = data.flatten()

                prediction = oww_model.predict(audio_frame)
                score = prediction.get("hey_jarvis", 0)

                if score > threshold:
                    print(f"Wake word détecté ! (score: {score:.2f})")
                    return "wake"

                if keyboard.is_pressed("esc"):
                    return None
    except KeyboardInterrupt:
        return None
