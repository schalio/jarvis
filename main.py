"""
Point d'entrée principal de Jarvis.

Boucle principale :
1. Attend le wake word ("Hey Jarvis") ou push-to-talk (Ctrl)
2. Enregistre la commande vocale
3. Transcrit avec Whisper
4. Traite la commande (volume, apps, calendrier, recherche, LLM)
5. Répond vocalement
6. Met à jour le HUD
"""

from jarvis.wakeword import wait_for_wakeword
from jarvis.audio import record_command, wait_for_ptt, record_ptt
from jarvis.stt import transcribe, load_model
from jarvis.brain import repondre
from jarvis.tts import speak
from jarvis.hud import start_hud, set_status, stop_hud, set_volume_display, set_next_event, set_weather
from jarvis.volume import get_volume
from jarvis.calendar_google import get_next_upcoming_event
from jarvis.weather import get_weather
from jarvis.media import start_media_monitor, stop_media_monitor

# True = utiliser le push-to-talk (Ctrl) au lieu du wake word
USE_PUSH_TO_TALK = True


def doit_quitter(texte: str) -> bool:
    """
    Détecte si l'utilisateur demande d'arrêter Jarvis.

    Args:
        texte: Phrase transcrite.

    Returns:
        True si la phrase contient un mot-clé de sortie.
    """
    t = texte.lower()
    mots_cles = [
        "arrête", "arrete", "arrête-toi", "arrete-toi",
        "stop", "quitte", "quitter", "au revoir",
        "ferme-toi", "ferme toi", "termine", "fin"
    ]
    return any(mot in t for mot in mots_cles)


def update_hud_info():
    """Met à jour le volume, le prochain événement et la météo dans le HUD."""
    try:
        vol = get_volume()
        set_volume_display(vol)
    except Exception:
        pass

    try:
        next_evt = get_next_upcoming_event()
        set_next_event(next_evt)
    except Exception:
        set_next_event("Calendrier indisponible")

    try:
        weather = get_weather()
        set_weather(weather)
    except Exception:
        pass


def main():
    """Lance Jarvis et gère la boucle principale."""
    print("\n=== Jarvis prêt ===")
    if USE_PUSH_TO_TALK:
        print("Maintiens Ctrl pour parler (volume baissé pendant l'enregistrement).")
    else:
        print("Dis 'Hey Jarvis' pour m'activer, puis ta demande.")
    print("Exemple : 'quelle heure est-il ?'")
    print("Dis 'au revoir' pour quitter.")

    start_hud()
    set_status("Initialisation...")
    update_hud_info()

    # Démarre le monitoring SMTC (Deezer, etc.)
    start_media_monitor()

    # Charge Whisper avant de passer en écoute
    print("Chargement de Whisper...")
    load_model()
    print("Whisper prêt.")

    premiere_reponse = True

    try:
        while True:
            try:
                update_hud_info()

                set_status("En écoute...")

                if USE_PUSH_TO_TALK:
                    if not wait_for_ptt():
                        continue
                    set_status("Je t'écoute...")
                    audio = record_ptt()
                else:
                    if not wait_for_wakeword():
                        continue
                    set_status("Je t'écoute...")
                    audio = record_command()

                if audio is None or len(audio) < 8000:
                    set_status("Rien compris")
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

                # Réponse vide = commande silencieuse (ex. play/pause)
                if not reply or not reply.strip():
                    set_status("En écoute...")
                    continue

                if premiere_reponse:
                    reply = "Bonjour Monsieur. " + reply
                    premiere_reponse = False

                print(f"Jarvis : {reply}\n")
                set_status("Réponse...")
                speak(reply)

            except KeyboardInterrupt:
                print("\nArrêt.")
                break
            except Exception as e:
                print(f"Erreur : {e}")
                set_status("Erreur")
    finally:
        stop_media_monitor()
        stop_hud()
        print("HUD fermé.")


if __name__ == "__main__":
    main()
