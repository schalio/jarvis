import os
import subprocess
from pathlib import Path


# Dossiers du menu Démarrer
START_MENU_DIRS = [
    Path(os.environ.get("PROGRAMDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs",
    Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs",
]


def find_shortcuts(query: str) -> list[Path]:
    """Cherche les raccourcis .lnk dont le nom contient la requête (matching plus souple)."""
    query = query.lower().strip()
    matches = []

    for base in START_MENU_DIRS:
        if not base.exists():
            continue
        for lnk in base.rglob("*.lnk"):
            name = lnk.stem.lower()
            # Matching souple : le query est dans le nom, ou le nom commence par le query
            if query in name or name.startswith(query):
                matches.append(lnk)

    # Trie pour privilégier les correspondances exactes ou au début
    matches.sort(key=lambda p: (not p.stem.lower().startswith(query), len(p.stem)))
    return matches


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

    # Recherche dans les raccourcis
    matches = find_shortcuts(query)
    if matches:
        shortcut = matches[0]
        try:
            os.startfile(shortcut)
            return f"J'ouvre {shortcut.stem}."
        except Exception as e:
            return f"Impossible d'ouvrir {shortcut.stem} : {e}"

    # Tentative de lancement direct via la commande start (pour les apps Store / modernes)
    try:
        subprocess.Popen(f'start "" "{query}"', shell=True)
        return f"J'essaie d'ouvrir {query}."
    except Exception:
        pass

    return f"Je n'ai pas trouvé d'application correspondant à '{query}'."


def is_open_command(texte: str) -> bool:
    """Détecte si le texte est une commande d'ouverture d'application."""
    t = texte.lower()
    return any(mot in t for mot in ["ouvre", "ouvrir", "lance", "lancer", "démarre", "demarre", "start"])
