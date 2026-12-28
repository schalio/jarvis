from jarvis.wakeword import wait_for_wakeword
from jarvis.audio import record_command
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
    print("\n=== Jarvis prêt ===")
    print("Dis 'Hey Jarvis' pour m'activer, puis ta demande.")
    print("Exemple : 'Hey Jarvis, quelle heure est-il ?'")
    print("Dis 'Hey Jarvis, au revoir' pour quitter.")

    premiere_reponse = True

    while True:
        try:
            # 1. Attend le wake word
            if not wait_for_wakeword():
                continue

            # 2. Enregistre la commande qui suit
            audio = record_command()
            if audio is None or len(audio) < 8000:
                print("Trop court, réessaie.")
                continue

            text = transcribe(audio)
            if not text:
                print("Rien compris.")
                continue

            print(f"\nTu as dit : {text}")

            if doit_quitter(text):
                print("Arrêt demandé.")
                speak("Au revoir Monsieur.")
                break

            reply = repondre(text)

            # Ajoute "Bonjour Monsieur" uniquement à la première réponse
            if premiere_reponse:
                reply = "Bonjour Monsieur. " + reply
                premiere_reponse = False

            print(f"Jarvis : {reply}\n")
            speak(reply)

        except KeyboardInterrupt:
            print("\nArrêt.")
            break
        except Exception as e:
            print(f"Erreur : {e}")


if __name__ == "__main__":
    main()
