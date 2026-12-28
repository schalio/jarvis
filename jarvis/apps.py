import os
import subprocess
from pathlib import Path


# Dossiers du menu Démarrer (applications classiques)
START_MENU_DIRS = [
    Path(os.environ.get("PROGRAMDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs",
    Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs",
]


def find_shortcuts(query: str) -> list[Path]:
    """Cherche les raccourcis .lnk dont le nom contient la requête."""
    query = query.lower().strip()
    matches = []

    for base in START_MENU_DIRS:
        if not base.exists():
            continue
        for lnk in base.rglob("*.lnk"):
            name = lnk.stem.lower()
            if query in name:
                matches.append(lnk)

    matches.sort(key=lambda p: (not p.stem.lower().startswith(query), len(p.stem)))
    return matches


def find_store_app(query: str) -> str | None:
    """Cherche une application du Microsoft Store via PowerShell et retourne son AppID."""
    queries_to_try = [query]
    # Essaie aussi avec chaque mot si la requête est composée
    words = query.split()
    if len(words) > 1:
        queries_to_try.extend(words)

    for q in queries_to_try:
        try:
            ps_command = f'Get-StartApps | Where-Object {{ $_.Name -like "*{q}*" }} | Select-Object -First 1 -ExpandProperty AppID'
            result = subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps_command],
                capture_output=True,
                text=True,
                timeout=8
            )
            app_id = result.stdout.strip()
            if app_id:
                return app_id
        except Exception:
            continue
    return None


def open_app(query: str) -> str:
    """Tente d'ouvrir une application correspondant à la requête."""
    query = query.lower().strip()

    # Cas spéciaux simples
    if any(word in query for word in ["explorateur", "fichiers", "file explorer", "explorer"]):
        os.startfile("explorer")
        return "Explorateur de fichiers ouvert."

    if "calculatrice" in query or "calc" in query:
        os.startfile("calc")
        return "Calculatrice ouverte."

    if "notepad" in query or "bloc-notes" in query or "bloc notes" in query:
        os.startfile("notepad")
        return "Bloc-notes ouvert."

    # 1. Recherche dans les raccourcis classiques
    matches = find_shortcuts(query)
    if matches:
        shortcut = matches[0]
        try:
            os.startfile(shortcut)
            return f"J'ouvre {shortcut.stem}."
        except Exception as e:
            return f"Impossible d'ouvrir {shortcut.stem} : {e}"

    # 2. Recherche dans les applications du Microsoft Store
    app_id = find_store_app(query)
    if app_id:
        try:
            subprocess.Popen(f'explorer shell:AppsFolder\\{app_id}', shell=True)
            return f"J'ouvre l'application {query}."
        except Exception as e:
            return f"Impossible d'ouvrir l'application : {e}"

    return f"Je n'ai pas trouvé d'application correspondant à '{query}'."


def is_open_command(texte: str) -> bool:
    """Détecte si le texte est une commande d'ouverture d'application."""
    t = texte.lower()
    return any(mot in t for mot in ["ouvre", "ouvrir", "lance", "lancer", "démarre", "demarre", "start"])
