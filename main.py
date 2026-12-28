from jarvis.audio import record_continuous
from jarvis.stt import transcribe
from jarvis.brain import repondre
from jarvis.tts import speak


def contient_mot_activation(texte: str) -> bool:
    """Vérifie si le texte contient le mot d'activation."""
    t = texte.lower()
    return any(mot in t for mot in ["jarvis", "hey jarvis", "ok jarvis"])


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
    print("Dis 'Jarvis' suivi de ta demande.")
    print("Exemple : 'Jarvis, quelle heure est-il ?'")
    print("Dis 'arrête' ou 'au revoir' pour quitter.")

    while True:
        try:
            audio = record_continuous()
            if audio is None or len(audio) < 8000:
                continue

            text = transcribe(audio)
            if not text:
                continue

            # Ignore si le mot d'activation n'est pas présent
            if not contient_mot_activation(text):
                print(f"(ignoré) {text}")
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
