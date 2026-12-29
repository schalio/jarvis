from jarvis.wakeword import wait_for_wakeword
from jarvis.audio import record_command
from jarvis.stt import transcribe
from jarvis.brain import repondre
from jarvis.tts import speak
from jarvis.hud import start_hud, set_status, stop_hud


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

    start_hud()
    set_status("En écoute...")

    premiere_reponse = True

    try:
        while True:
            try:
                set_status("En écoute...")
                if not wait_for_wakeword():
                    continue

                set_status("Je t'écoute...")
                audio = record_command()
                if audio is None or len(audio) < 8000:
                    set_status("Trop court")
                    continue

                set_status("Transcription...")
                text = transcribe(audio)
                if not text:
                    set_status("Rien compris")
                    continue

                print(f"\nTu as dit : {text}")

                if doit_quitter(text):
                    print("Arrêt demandé.")
                    set_status("Au revoir")
                    speak("Au revoir Monsieur.")
                    break

                set_status("Réflexion...")
                reply = repondre(text)

                if premiere_reponse:
                    reply = "Bonjour Monsieur. " + reply
                    premiere_reponse = False

                print(f"Jarvis : {reply}\n")
                set_status("Réponse...")
                speak(reply)
                set_status("En écoute...")

            except KeyboardInterrupt:
                print("\nArrêt.")
                break
            except Exception as e:
                print(f"Erreur : {e}")
                set_status("Erreur")
    finally:
        stop_hud()
        print("HUD fermé.")


if __name__ == "__main__":
    main()
