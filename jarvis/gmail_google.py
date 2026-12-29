"""
Module Gmail pour Jarvis.

Permet de :
- Compter les mails non lus
- Lire les derniers mails non lus
"""

import os
import base64
from email.mime.text import MIMEText
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Scope en lecture seule
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

TOKEN_PATH = "token_gmail.json"
CREDENTIALS_PATH = "credentials.json"


def get_gmail_service():
    """
    Authentifie et retourne le service Gmail.

    Returns:
        Service Gmail authentifié.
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
                    "Fichier credentials.json manquant."
                )
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
            creds = flow.run_local_server(port=0)

        with open(TOKEN_PATH, "w") as token:
            token.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)


def get_unread_count() -> str:
    """
    Retourne le nombre de mails non lus.

    Returns:
        Message avec le nombre de mails non lus.
    """
    try:
        service = get_gmail_service()
        results = service.users().messages().list(
            userId="me",
            q="is:unread",
            maxResults=1
        ).execute()

        # On utilise resultSizeEstimate pour le nombre
        count = results.get("resultSizeEstimate", 0)

        if count == 0:
            return "Tu n'as aucun mail non lu."
        elif count == 1:
            return "Tu as 1 mail non lu."
        else:
            return f"Tu as {count} mails non lus."

    except Exception as e:
        return f"Erreur lors de la lecture des mails : {e}"


def get_recent_unread(max_results: int = 3) -> str:
    """
    Récupère les derniers mails non lus.

    Args:
        max_results: Nombre maximum de mails à récupérer.

    Returns:
        Résumé des mails.
    """
    try:
        service = get_gmail_service()

        results = service.users().messages().list(
            userId="me",
            q="is:unread",
            maxResults=max_results
        ).execute()

        messages = results.get("messages", [])

        if not messages:
            return "Tu n'as aucun mail non lu."

        resume = []
        for msg in messages:
            msg_data = service.users().messages().get(
                userId="me",
                id=msg["id"],
                format="metadata",
                metadataHeaders=["From", "Subject"]
            ).execute()

            headers = msg_data.get("payload", {}).get("headers", [])
            subject = next((h["value"] for h in headers if h["name"] == "Subject"), "(sans objet)")
            sender = next((h["value"] for h in headers if h["name"] == "From"), "Inconnu")

            # Nettoie l'expéditeur (garde juste le nom ou l'email)
            if "<" in sender:
                sender = sender.split("<")[0].strip().strip('"')

            resume.append(f"De {sender} : {subject}")

        return ". ".join(resume) + "."

    except Exception as e:
        return f"Erreur lors de la lecture des mails : {e}"


def is_mail_command(texte: str) -> bool:
    """
    Détecte si la phrase concerne les mails.

    Args:
        texte: Phrase de l'utilisateur.

    Returns:
        True si c'est une commande mail.
    """
    t = texte.lower()
    mots = [
        "mail", "mails", "email", "emails",
        "courrier", "boîte mail", "boite mail",
        "non lu", "non lus", "nouveaux mails"
    ]
    return any(mot in t for mot in mots)
