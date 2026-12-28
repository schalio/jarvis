import sounddevice as sd
import numpy as np
import pygame
import uuid
import os
import time
import keyboard
from config import MICROPHONE_DEVICE, SAMPLE_RATE


pygame.mixer.init()


def record_until_release() -> np.ndarray | None:
    """Enregistre l'audio tant que la touche ESPACE est maintenue."""
    print("\nAppuie et maintiens ESPACE pour parler...")

    # Hook qui supprime complètement la touche ESPACE (aucun caractère n'apparaît)
    def on_space(event):
        if event.name == "space":
            return False  # suppress

    hook = keyboard.hook(on_space, suppress=True)

    try:
        keyboard.wait("space")
        print("Enregistrement... (relâche quand tu as fini)")

        recording = []
        start = time.time()

        with sd.InputStream(device=MICROPHONE_DEVICE, samplerate=SAMPLE_RATE, channels=1, dtype="float32") as stream:
            while keyboard.is_pressed("space"):
                data, _ = stream.read(2048)
                recording.append(data.copy())
                if time.time() - start > 30:
                    break

        if not recording:
            print("Rien enregistré.")
            return None

        audio = np.concatenate(recording, axis=0).flatten()

        # Normalisation légère
        max_val = np.max(np.abs(audio))
        if max_val > 0:
            audio = audio / max_val * 0.9

        duration = len(audio) / SAMPLE_RATE
        print(f"Audio capturé : {duration:.1f} secondes | max amplitude = {np.max(np.abs(audio)):.3f}")
        return audio

    finally:
        keyboard.unhook(hook)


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
