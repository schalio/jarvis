import numpy as np
import sounddevice as sd
import openwakeword
from openwakeword.model import Model
from config import MICROPHONE_DEVICE, SAMPLE_RATE

# Modèle pré-entraîné "hey jarvis"
oww_model = None

def init_wakeword():
    global oww_model
    if oww_model is None:
        print("Téléchargement / chargement du modèle wake word...")
        # Télécharge les modèles pré-entraînés si nécessaire
        openwakeword.utils.download_models()
        oww_model = Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")
        print("Modèle wake word chargé.")

def wait_for_wakeword(threshold: float = 0.5) -> bool:
    """Écoute en continu jusqu'à détection de 'Hey Jarvis'. Retourne True si détecté."""
    init_wakeword()
    print("\nEn écoute... (dis 'Hey Jarvis')")

    # openWakeWord attend des frames de 1280 samples (80 ms à 16 kHz)
    frame_length = 1280

    try:
        with sd.InputStream(device=MICROPHONE_DEVICE, samplerate=SAMPLE_RATE, channels=1, dtype="int16", blocksize=frame_length) as stream:
            while True:
                data, _ = stream.read(frame_length)
                audio_frame = data.flatten()

                prediction = oww_model.predict(audio_frame)
                score = prediction.get("hey_jarvis", 0)

                if score > threshold:
                    print(f"Wake word détecté ! (score: {score:.2f})")
                    return True
    except KeyboardInterrupt:
        return False
