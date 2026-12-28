from jarvis.audio import record_continuous
from jarvis.stt import transcribe
from jarvis.brain import repondre
from jarvis.tts import speak


def doit_quitter(texte: str) -> bool:
    """Détecte si l'utilisateur demande d'arrêter Jarvis."""
    t = texte.lower()
    mots_cles = [
        "arrête", "arrete", "arrête-toi", "arrete-toi",
        "stop", "quitte", "quitter", "au revoir",
        "ferme-toi", "ferme toi", "termine", "fin"
    ]
    return any(mot in t for mot in mots_cles)


def main():
    print("\n=== Jarvis prêt (écoute continue) ===")
    print("Parle quand tu veux. Dis 'arrête' ou 'au revoir' pour quitter.")
    print("Appuie sur ESC pour interrompre l'enregistrement en cours.")

    while True:
        try:
            audio = record_continuous()
            if audio is None or len(audio) < 8000:
                continue

            text = transcribe(audio)
            if not text:
                print("Rien compris.")
                continue

            print(f"\nTu as dit : {text}")

            if doit_quitter(text):
                print("Arrêt demandé.")
                speak("Au revoir.")
                break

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
