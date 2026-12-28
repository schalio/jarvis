from jarvis.audio import record_until_release
from jarvis.stt import transcribe
from jarvis.brain import repondre
from jarvis.tts import speak


def main():
    print("\n=== Jarvis prêt ===")
    print("Maintiens la barre ESPACE pour parler, relâche pour envoyer.")

    while True:
        try:
            audio = record_until_release()
            if audio is None or len(audio) < 8000:
                print("Trop court, réessaie.")
                continue

            text = transcribe(audio)
            if not text:
                print("Rien compris.")
                continue

            print(f"\nTu as dit : {text}")
            reply = repondre(text)
            print(f"Jarvis : {reply}\n")
            speak(reply)

        except KeyboardInterrupt:
            print("\nArrêt.")
            break
        except Exception as e:
            print(f"Erreur : {e}")


if __name__ == "__main__":
    main()
