"""
Module Google Calendar pour Jarvis.

Permet de :
- Lire les événements (aujourd'hui, demain, semaine)
- Créer de nouveaux événements
- Récupérer le prochain événement à venir
"""

import os
import datetime
import locale
import re
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Force la locale française pour les noms de jours
try:
    locale.setlocale(locale.LC_TIME, "fr_FR.UTF-8")
except locale.Error:
    try:
        locale.setlocale(locale.LC_TIME, "French_France.1252")  # Windows
    except locale.Error:
        pass

# Scope en lecture + écriture
SCOPES = ["https://www.googleapis.com/auth/calendar"]

TOKEN_PATH = "token_calendar.json"
CREDENTIALS_PATH = "credentials.json"


def get_calendar_service():
    """
    Authentifie et retourne le service Google Calendar.

    Returns:
        Service Google Calendar authentifié.
    """
    creds = None

    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_PATH):
                raise FileNotFoundError(
                    "Fichier credentials.json manquant. "
                    "Suis les instructions pour le créer sur Google Cloud Console."
                )
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
            creds = flow.run_local_server(port=0)

        with open(TOKEN_PATH, "w") as token:
            token.write(creds.to_json())

    return build("calendar", "v3", credentials=creds)


def get_events(days: int = 1) -> str:
    """
    Récupère les événements des prochains jours.

    Args:
        days: Nombre de jours à regarder.

    Returns:
        Résumé textuel des événements.
    """
    try:
        service = get_calendar_service()

        now = datetime.datetime.now()
        today = now.date()
        tomorrow = today + datetime.timedelta(days=1)

        time_min = datetime.datetime.utcnow().isoformat() + "Z"
        time_max = (datetime.datetime.utcnow() + datetime.timedelta(days=days)).isoformat() + "Z"

        events_result = service.events().list(
            calendarId="primary",
            timeMin=time_min,
            timeMax=time_max,
            maxResults=10,
            singleEvents=True,
            orderBy="startTime"
        ).execute()

        events = events_result.get("items", [])

        if not events:
            if days == 1:
                return "Tu n'as rien de prévu aujourd'hui."
            else:
                return f"Tu n'as rien de prévu dans les {days} prochains jours."

        lignes = []
        for event in events:
            start_raw = event["start"].get("dateTime", event["start"].get("date"))
            end_raw = event["end"].get("dateTime", event["end"].get("date"))
            summary = event.get("summary", "(sans titre)")

            try:
                start_dt = datetime.datetime.fromisoformat(start_raw.replace("Z", "+00:00"))
                end_dt = datetime.datetime.fromisoformat(end_raw.replace("Z", "+00:00"))

                start_date = start_dt.date()
                end_date = end_dt.date()
                heure = start_dt.strftime("%H:%M")

                # Événement sur plusieurs jours
                if (end_date - start_date).days > 1 or (end_date > today and start_date < today):
                    debut = start_dt.strftime("%d %B")
                    lignes.append(f"{summary}, en cours depuis le {debut}")
                    continue

                # Événement normal
                if start_date == today:
                    quand = "Aujourd'hui"
                elif start_date == tomorrow:
                    quand = "Demain"
                else:
                    quand = start_dt.strftime("%A %d %B")

                lignes.append(f"{quand} à {heure}, {summary}")

            except Exception:
                lignes.append(summary)

        return ". ".join(lignes) + "."

    except Exception as e:
        return f"Erreur lors de la lecture du calendrier : {e}"


def get_next_upcoming_event() -> str:
    """
    Retourne le prochain événement qui commence aujourd'hui ou plus tard.

    Ignore les événements multi-jours déjà en cours.

    Returns:
        Texte formaté du prochain événement, ou un message par défaut.
    """
    try:
        service = get_calendar_service()
        now = datetime.datetime.now()
        today = now.date()

        time_min = now.isoformat() + "Z"
        time_max = (now + datetime.timedelta(days=7)).isoformat() + "Z"

        events_result = service.events().list(
            calendarId="primary",
            timeMin=time_min,
            timeMax=time_max,
            maxResults=15,
            singleEvents=True,
            orderBy="startTime"
        ).execute()

        events = events_result.get("items", [])

        for event in events:
            start_raw = event["start"].get("dateTime", event["start"].get("date"))
            summary = event.get("summary", "(sans titre)")

            try:
                start_dt = datetime.datetime.fromisoformat(start_raw.replace("Z", "+00:00"))
                start_date = start_dt.date()

                # On ne garde que les événements qui commencent aujourd'hui ou plus tard
                if start_date < today:
                    continue

                heure = start_dt.strftime("%H:%M")
                if start_date == today:
                    return f"Aujourd'hui à {heure}, {summary}"
                elif start_date == today + datetime.timedelta(days=1):
                    return f"Demain à {heure}, {summary}"
                else:
                    jour = start_dt.strftime("%A %d %B")
                    return f"{jour} à {heure}, {summary}"

            except Exception:
                continue

        return "Aucun événement à venir"

    except Exception:
        return "Calendrier indisponible"


def create_event(summary: str, start_dt: datetime.datetime, duration_hours: float = 1.0) -> str:
    """
    Crée un événement dans le calendrier principal.

    Args:
        summary: Titre de l'événement.
        start_dt: Date et heure de début.
        duration_hours: Durée en heures.

    Returns:
        Message de confirmation ou d'erreur.
    """
    try:
        service = get_calendar_service()

        end_dt = start_dt + datetime.timedelta(hours=duration_hours)

        event = {
            "summary": summary,
            "start": {
                "dateTime": start_dt.isoformat(),
                "timeZone": "Europe/Paris",
            },
            "end": {
                "dateTime": end_dt.isoformat(),
                "timeZone": "Europe/Paris",
            },
        }

        created = service.events().insert(calendarId="primary", body=event).execute()
        heure = start_dt.strftime("%H:%M")
        jour = start_dt.strftime("%A %d %B")
        return f"Événement créé : {summary}, le {jour} à {heure}."

    except Exception as e:
        return f"Erreur lors de la création de l'événement : {e}"


def is_calendar_command(texte: str) -> bool:
    """
    Détecte si la phrase concerne le calendrier (lecture).

    Args:
        texte: Phrase de l'utilisateur.

    Returns:
        True si c'est une commande de lecture de calendrier.
    """
    t = texte.lower()
    mots = [
        "calendrier", "agenda", "rendez-vous", "rdv",
        "aujourd'hui", "demain", "cette semaine",
        "qu'est-ce que j'ai", "qu'est ce que j'ai",
        "mes rendez-vous", "mon agenda"
    ]
    return any(mot in t for mot in mots)


def is_create_event_command(texte: str) -> bool:
    """
    Détecte si la phrase demande de créer un événement.

    Args:
        texte: Phrase de l'utilisateur.

    Returns:
        True si c'est une commande de création.
    """
    t = texte.lower()
    verbes = [
        "ajoute", "ajouter", "crée", "creer", "créer",
        "planifie", "planifier", "planifiez",
        "rappelle-moi", "rappelle moi", "programme", "programmer"
    ]
    objets = [
        "rendez-vous", "rdv", "événement", "evenement", "rappel",
        "réunion", "reunion", "meeting"
    ]
    return any(v in t for v in verbes) and any(o in t for o in objets)
