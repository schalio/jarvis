"""
Cerveau de Jarvis.

Gère le routage des commandes :
- Contrôle du volume système
- Ouverture d'applications
- Lecture et création d'événements dans le calendrier Google
- Lecture des mails Gmail
- Contrôle Home Assistant (lumières, ventilateurs, capteurs)
- Contrôle média SMTC (Deezer : play/pause/next/previous)
- Recherche web / actualités
- Réponse via le LLM local (Ollama)
"""

import ollama
import re
from datetime import datetime, timedelta
from jarvis.search import recherche_web, a_besoin_internet
from jarvis.utils import nettoyer_requete
from jarvis.volume import get_volume, set_volume, change_volume, mute, unmute, toggle_mute, is_muted
from jarvis.apps import open_app, is_open_command
from jarvis.calendar_google import get_events, is_calendar_command, is_create_event_command, create_event
from jarvis.gmail_google import get_unread_count, get_recent_unread, is_mail_command
from jarvis.homeassistant import turn_on, turn_off, get_temperature, get_humidity
from jarvis.media import play_pause, next_track, previous_track, get_now_playing
from config import (
    OLLAMA_MODEL,
    OLLAMA_TEMPERATURE,
    OLLAMA_NUM_PREDICT,
    OLLAMA_NUM_CTX,
)

# Mapping des jours de la semaine
JOURS = {
    "lundi": 0, "mardi": 1, "mercredi": 2, "jeudi": 3,
    "vendredi": 4, "samedi": 5, "dimanche": 6
}

# Mapping des appareils Home Assistant
HA_LIGHTS = {
    "buanderie": "light.buanderie_buanderie",
    "chevet": "light.chambre_chevet",
    "plafond": "light.chambre_plafond",
    "chambre": "light.chambre_plafond",
    "cuisine": "light.cuisine_cuisine",
    "escalier": "light.escalier_escalier",
    "salle de bain": "light.salle_de_bain_salle_de_bains",
    "salle de bains": "light.salle_de_bain_salle_de_bains",
}

HA_FANS = {
    "chambre": "fan.chambre",
    "bureau": "fan.bureau",
}

HA_TEMPERATURES = {
    "chambre": "sensor.chambre_temperature",
    "bureau": "sensor.bureau_temperature",
    "cuisine": "sensor.cuisine_temperature",
    "buanderie": "sensor.buanderie_temperature",
    "escalier": "sensor.escalier_temperature",
}

HA_HUMIDITY = {
    "chambre": "sensor.chambre_humidite",
    "bureau": "sensor.bureau_humidite",
    "cuisine": "sensor.cuisine_humidite",
}

# Genre des pièces (True = féminin, False = masculin)
PIECE_FEMININ = {
    "buanderie": True,
    "chevet": False,
    "plafond": False,
    "chambre": True,
    "cuisine": True,
    "escalier": False,
    "salle de bain": True,
    "salle de bains": True,
    "bureau": False,
}


def _article(piece: str, preposition: str = "dans") -> str:
    """
    Retourne l'article correct selon le genre de la pièce.
    Gère l'élision pour les mots commençant par une voyelle.

    Args:
        piece: Nom de la pièce.
        preposition: "dans" ou "de".

    Returns:
        Article + préposition correcte (ex. "dans la", "dans le", "dans l'", "de la", "du", "de l'").
    """
    feminin = PIECE_FEMININ.get(piece, True)
    starts_with_vowel = piece[0].lower() in "aeiouyh"

    if preposition == "dans":
        if starts_with_vowel:
            return "dans l'"
        return "dans la" if feminin else "dans le"
    elif preposition == "de":
        if starts_with_vowel:
            return "de l'"
        return "de la" if feminin else "du"

    if starts_with_vowel:
        return "l'"
    return "la" if feminin else "le"


def gerer_volume(texte: str) -> str | None:
    """
    Détecte et exécute les commandes de volume.

    Args:
        texte: Phrase de l'utilisateur.

    Returns:
        Message de confirmation ou None si ce n'est pas une commande volume.
    """
    t = texte.lower()

    if any(mot in t for mot in ["mute", "coupe le son", "silence", "tais-toi"]):
        mute()
        return "Son coupé."
    if any(mot in t for mot in ["démute", "remets le son", "active le son", "unmute"]):
        unmute()
        return "Son réactivé."
    if "toggle mute" in t or "inverse le son" in t:
        etat = toggle_mute()
        return "Son coupé." if etat else "Son réactivé."

    match = re.search(r"volume.*?(\d{1,3})\s*%?", t)
    if match:
        percent = int(match.group(1))
        set_volume(percent)
        return f"Volume réglé à {percent} %."

    if any(mot in t for mot in ["monte le volume", "augmente le volume", "volume plus fort", "plus fort"]):
        new = change_volume(10)
        return f"Volume à {new} %."
    if any(mot in t for mot in ["baisse le volume", "diminue le volume", "volume plus bas", "moins fort"]):
        new = change_volume(-10)
        return f"Volume à {new} %."

    if any(mot in t for mot in ["quel est le volume", "volume actuel", "niveau du volume"]):
        vol = get_volume()
        muted = " (coupé)" if is_muted() else ""
        return f"Le volume est à {vol} %{muted}."

    return None


def gerer_media(texte: str) -> str | None:
    """
    Détecte et exécute les commandes média (play/pause/next/previous).

    Args:
        texte: Phrase de l'utilisateur.

    Returns:
        Message de confirmation, chaîne vide (succès silencieux) ou None.
    """
    t = texte.lower()

    if any(mot in t for mot in ["play", "pause", "lecture", "mets en pause", "reprends", "continue"]):
        if any(mot in t for mot in ["pause", "mets en pause"]):
            return play_pause()
        if any(mot in t for mot in ["play", "lecture", "reprends", "continue"]):
            return play_pause()

    if any(mot in t for mot in ["suivant", "next", "piste suivante", "morceau suivant"]):
        return next_track()

    if any(mot in t for mot in ["précédent", "precedent", "previous", "piste précédente", "morceau précédent"]):
        return previous_track()

    if any(mot in t for mot in ["qu'est-ce qui joue", "que joue", "en lecture", "quelle musique", "titre en cours"]):
        return get_now_playing()

    return None


def gerer_applications(texte: str) -> str | None:
    """
    Détecte et exécute les commandes d'ouverture d'applications.

    Args:
        texte: Phrase de l'utilisateur.

    Returns:
        Message de confirmation ou None.
    """
    if not is_open_command(texte):
        return None

    t = texte.lower()
    for verbe in ["ouvre", "ouvrir", "lance", "lancer", "démarre", "demarre", "start"]:
        if verbe in t:
            app_name = t.split(verbe, 1)[1].strip()
            app_name = re.sub(r"^(l'|le |la |les |un |une |du |des )", "", app_name)
            app_name = re.sub(r"[^\w\sàâäéèêëïîôùûüç-]", "", app_name).strip()
            if app_name:
                return open_app(app_name)
    return None


def gerer_calendrier(texte: str) -> str | None:
    """
    Détecte et exécute les commandes de calendrier (lecture).

    Args:
        texte: Phrase de l'utilisateur.

    Returns:
        Résumé des événements ou None.
    """
    t = texte.lower()

    # Ne pas intercepter les questions météo
    if any(mot in t for mot in ["météo", "meteo", "température", "temps qu'il fait", "quel temps"]):
        return None

    if not is_calendar_command(texte):
        return None

    if "demain" in t:
        return get_events(days=2)
    elif "semaine" in t or "cette semaine" in t:
        return get_events(days=7)
    else:
        return get_events(days=1)


def gerer_mails(texte: str) -> str | None:
    """
    Détecte et exécute les commandes mail.

    Args:
        texte: Phrase de l'utilisateur.

    Returns:
        Réponse concernant les mails ou None.
    """
    if not is_mail_command(texte):
        return None

    t = texte.lower()

    # Demande de lecture des derniers mails
    if any(mot in t for mot in ["lis", "lire", "dernier", "derniers", "résumé", "resume", "lisez"]):
        return get_recent_unread(max_results=3)

    # Par défaut : nombre de non lus
    return get_unread_count()


def gerer_home_assistant(texte: str) -> str | None:
    """
    Détecte et exécute les commandes Home Assistant.

    Args:
        texte: Phrase de l'utilisateur.

    Returns:
        Message de confirmation ou None.
    """
    t = texte.lower()

    # Températures
    if any(mot in t for mot in ["température", "temperature", "combien fait-il", "il fait combien"]):
        for piece, entity in HA_TEMPERATURES.items():
            if piece in t:
                temp = get_temperature(entity)
                art = _article(piece, "dans")
                if temp is not None:
                    return f"Il fait {temp:.1f} degrés {art}{piece}."
                return f"Je n'arrive pas à lire la température {_article(piece, 'de')}{piece}."
        return "Précise la pièce (chambre, bureau, cuisine, buanderie, escalier)."

    # Humidité
    if any(mot in t for mot in ["humidité", "humidite", "taux d'humidité"]):
        for piece, entity in HA_HUMIDITY.items():
            if piece in t:
                hum = get_humidity(entity)
                art = _article(piece, "dans")
                if hum is not None:
                    return f"L'humidité est de {hum:.0f} pour cent {art}{piece}."
                return f"Je n'arrive pas à lire l'humidité {_article(piece, 'de')}{piece}."
        return "Précise la pièce (chambre, bureau, cuisine)."

    # Ventilateurs
    if "ventilateur" in t or "ventilo" in t:
        for piece, entity in HA_FANS.items():
            if piece in t:
                art_de = _article(piece, "de")
                if any(mot in t for mot in ["allume", "démarre", "mets en marche", "active"]):
                    if turn_on(entity):
                        return f"Ventilateur {art_de}{piece} allumé."
                    return f"Impossible d'allumer le ventilateur {art_de}{piece}."
                if any(mot in t for mot in ["éteins", "eteins", "coupe", "arrête", "arrete"]):
                    if turn_off(entity):
                        return f"Ventilateur {art_de}{piece} éteint."
                    return f"Impossible d'éteindre le ventilateur {art_de}{piece}."
        return "Précise la pièce du ventilateur (chambre ou bureau)."

    # Lumières
    if any(mot in t for mot in ["lumière", "lumiere", "lampe", "éclairage"]):
        for piece, entity in HA_LIGHTS.items():
            if piece in t:
                art_de = _article(piece, "de")
                if any(mot in t for mot in ["allume", "démarre", "mets", "active"]):
                    if turn_on(entity):
                        return f"Lumière {art_de}{piece} allumée."
                    return f"Impossible d'allumer la lumière {art_de}{piece}."
                if any(mot in t for mot in ["éteins", "eteins", "coupe", "arrête", "arrete"]):
                    if turn_off(entity):
                        return f"Lumière {art_de}{piece} éteinte."
                    return f"Impossible d'éteindre la lumière {art_de}{piece}."
        return "Précise la pièce de la lumière."

    return None


def _prochain_jour(jour_cible: int) -> datetime:
    """Retourne la prochaine occurrence d'un jour de la semaine."""
    aujourd_hui = datetime.now()
    jours_a_ajouter = (jour_cible - aujourd_hui.weekday() + 7) % 7
    if jours_a_ajouter == 0:
        jours_a_ajouter = 7
    return aujourd_hui + timedelta(days=jours_a_ajouter)


def gerer_creation_evenement(texte: str) -> str | None:
    """
    Détecte et crée un événement dans le calendrier.

    Args:
        texte: Phrase de l'utilisateur.

    Returns:
        Message de confirmation ou None.
    """
    if not is_create_event_command(texte):
        return None

    t = texte.lower()

    heure_match = re.search(r"(\d{1,2})\s*h(?:eures?)?(?:\s*(\d{2}))?", t)
    if not heure_match:
        return "Je n'ai pas compris l'heure. Précise par exemple 'demain à 15h' ou 'vendredi à 10h30'."

    heure = int(heure_match.group(1))
    minutes = int(heure_match.group(2) or 0)

    now = datetime.now()
    date = None

    if "demain" in t:
        date = now + timedelta(days=1)
    elif "aujourd'hui" in t or "ce soir" in t:
        date = now
    else:
        for nom_jour, num_jour in JOURS.items():
            if nom_jour in t:
                date = _prochain_jour(num_jour)
                break

    if date is None:
        date = now + timedelta(days=1)

    start_dt = date.replace(hour=heure, minute=minutes, second=0, microsecond=0)

    if start_dt < now and "aujourd'hui" not in t:
        start_dt += timedelta(days=1)

    summary = "Rendez-vous"

    avec_match = re.search(r"(?:avec|pour)\s+([\w\sàâäéèêëïîôùûüç-]+?)(?:\s*[.,]|\s+à|\s+demain|\s+lundi|\s+mardi|\s+mercredi|\s+jeudi|\s+vendredi|\s+samedi|\s+dimanche|$)", t)
    if avec_match:
        candidat = avec_match.group(1).strip()
        if len(candidat) > 1:
            summary = candidat.capitalize()

    if summary == "Rendez-vous":
        propre = re.sub(r"[.,!?;:]", " ", t)
        mots = propre.split()

        ignore = {
            "une", "un", "le", "la", "les", "de", "du", "des", "à", "a",
            "planifiez", "planifie", "ajoute", "ajouter", "crée", "creer", "créer",
            "réunion", "reunion", "rendez-vous", "rdv", "événement", "evenement", "rappel",
            "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche",
            "demain", "aujourd'hui", "h", "heures", "heure"
        }

        candidats = [m for m in mots if m not in ignore and not m.isdigit() and len(m) > 2]
        if candidats:
            summary = " ".join(candidats[-2:]).capitalize()

    return create_event(summary, start_dt)


def repondre(texte: str) -> str:
    """
    Génère une réponse à partir de la phrase de l'utilisateur.

    Ordre de traitement :
    1. Commandes système (volume, applications, calendrier, mails, Home Assistant, média)
    2. Recherche web si nécessaire
    3. Réponse du LLM local (Ollama)

    Args:
        texte: Phrase transcrite.

    Returns:
        Réponse textuelle à prononcer.
    """
    reponse_volume = gerer_volume(texte)
    if reponse_volume:
        print(f"[Volume] {reponse_volume}")
        return reponse_volume

    # Média : chaîne vide = succès silencieux, on ne tombe pas dans Ollama
    reponse_media = gerer_media(texte)
    if reponse_media is not None:
        if reponse_media:
            print(f"[Media] {reponse_media}")
        else:
            print("[Media] Commande exécutée (silencieuse)")
        return reponse_media

    reponse_app = gerer_applications(texte)
    if reponse_app:
        print(f"[Apps] {reponse_app}")
        return reponse_app

    reponse_ha = gerer_home_assistant(texte)
    if reponse_ha:
        print(f"[Home Assistant] {reponse_ha}")
        return reponse_ha

    reponse_create = gerer_creation_evenement(texte)
    if reponse_create:
        print(f"[Calendrier] {reponse_create}")
        return reponse_create

    reponse_cal = gerer_calendrier(texte)
    if reponse_cal:
        print(f"[Calendrier] {reponse_cal}")
        return reponse_cal

    reponse_mail = gerer_mails(texte)
    if reponse_mail:
        print(f"[Mails] {reponse_mail}")
        return reponse_mail

    print("Réflexion en cours (Ollama)...")

    maintenant = datetime.now()
    date_str = maintenant.strftime("%A %d %B %Y")
    heure_str = maintenant.strftime("%H:%M")

    contexte_web = ""
    if a_besoin_internet(texte):
        requete_propre = nettoyer_requete(texte)
        if requete_propre:
            print(f"Recherche internet en cours... ({requete_propre})")
            contexte_web = recherche_web(requete_propre)
            print("Recherche terminée.")

    try:
        messages = [
            {
                "role": "system",
                "content": (
                    f"Tu es Jarvis, un assistant personnel utile et concis. "
                    f"Nous sommes le {date_str} et il est {heure_str}. "
                    f"Réponds directement en français, en 1 à 3 phrases maximum. "
                    f"Si des informations récentes te sont fournies, base ta réponse UNIQUEMENT sur ces informations. "
                    f"Ne mélange pas avec tes connaissances antérieures. Résume le contenu concret. "
                    f"Ne dis jamais que tu n’as pas accès aux informations en temps réel."
                )
            }
        ]

        if contexte_web:
            messages.append({
                "role": "system",
                "content": f"Informations récentes trouvées sur internet (utilise UNIQUEMENT ceci) :\n{contexte_web}"
            })

        messages.append({
            "role": "user",
            "content": texte
        })

        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=messages,
            options={
                "temperature": OLLAMA_TEMPERATURE,
                "num_predict": OLLAMA_NUM_PREDICT,
                "num_ctx": OLLAMA_NUM_CTX,
                "think": False,
            }
        )

        reponse = response["message"]["content"].strip()
        print(f"[DEBUG brut] {reponse}")

        reponse = re.sub(r"<think>.*?</think>", "", reponse, flags=re.DOTALL | re.IGNORECASE)
        reponse = re.sub(r"Thinking\\.\\.\\..*?(done thinking\\.|$)", "", reponse, flags=re.DOTALL | re.IGNORECASE)
        reponse = reponse.strip()

        return reponse if reponse else "Je n’ai pas bien compris."

    except Exception as e:
        print(f"Erreur Ollama : {e}")
        return "Désolé, une erreur est survenue."
