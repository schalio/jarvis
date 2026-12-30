"""
Utilitaires de nettoyage de texte pour Jarvis.

Améliore la prononciation vocale et le nettoyage des requêtes.
"""

import re


def nettoyer_pour_voix(texte: str) -> str:
    """
    Transforme les formules, unités et symboles en texte parlable.

    Args:
        texte: Texte brut à nettoyer.

    Returns:
        Texte optimisé pour la synthèse vocale.
    """
    if not texte:
        return ""

    # Supprime le markdown
    texte = texte.replace("**", "")
    texte = texte.replace("__", "")
    texte = texte.replace("*", "")
    texte = texte.replace("`", "")

    # Supprime les dollars
    texte = texte.replace("$", "")

    # Supprime les sources entre parenthèses
    texte = re.sub(r"\s*\([^)]*(?:\.fr|info|monde|BFM|HuffPost|tv5|Reuters)[^)]*\)", "", texte, flags=re.IGNORECASE)

    # Listes numérotées
    texte = re.sub(r"^\s*1\.\s+", "Premièrement, ", texte, flags=re.MULTILINE)
    texte = re.sub(r"^\s*2\.\s+", "Deuxièmement, ", texte, flags=re.MULTILINE)
    texte = re.sub(r"^\s*3\.\s+", "Troisièmement, ", texte, flags=re.MULTILINE)
    texte = re.sub(r"^\s*4\.\s+", "Quatrièmement, ", texte, flags=re.MULTILINE)
    texte = re.sub(r"^\s*5\.\s+", "Cinquièmement, ", texte, flags=re.MULTILINE)
    texte = re.sub(r"^\s*\d+\.\s+", "", texte, flags=re.MULTILINE)

    # Tirets dans les mots composés
    texte = re.sub(r"(?<=[a-zA-Zàâäéèêëïîôùûüç])-(?=[a-zA-Zàâäéèêëïîôùûüç])", " ", texte)

    # Plages de nombres (20-25 → 20 à 25)
    texte = re.sub(r"(\d+)\s*-\s*(\d+)", r"\1 à \2", texte)

    # Unités
    texte = texte.replace("km/h", " kilomètre heure ")
    texte = texte.replace("km / h", " kilomètre heure ")
    texte = texte.replace("°C", " degrés Celsius ")
    texte = texte.replace("°c", " degrés Celsius ")
    texte = texte.replace("°", " degrés ")
    texte = texte.replace("%", " pour cent ")

    # Heures (singulier pour éviter les liaisons)
    texte = re.sub(r"\b00:00\b", "minuit", texte)
    texte = re.sub(r"\b0h00\b", "minuit", texte)
    texte = re.sub(r"(\d{1,2}):00\b", r"\1 heure", texte)
    texte = re.sub(r"(\d{1,2})h00\b", r"\1 heure", texte)
    texte = re.sub(r"(\d{1,2})h(\d{2})", r"\1 heure \2", texte)
    texte = re.sub(r"(\d{1,2})h(?!\d)", r"\1 heure", texte)
    texte = re.sub(r"(\d{1,2}):(\d{2})", r"\1 heure \2", texte)
    # 16 h 40 → 16 heure 40
    texte = re.sub(r"(\d{1,2})\s*h\s*(\d{2})", r"\1 heure \2", texte)

    # Dates
    texte = re.sub(r"\b01\b", "premier", texte)
    texte = re.sub(r"\b0(\d)\b", r"\1", texte)

    # Puissances
    texte = texte.replace("²", " au carré")
    texte = texte.replace("³", " au cube")
    texte = re.sub(r"(\w)\^2", r"\1 au carré", texte)
    texte = re.sub(r"(\w)\^3", r"\1 au cube", texte)
    texte = re.sub(r"(\d+)\^(\d+)", r"\1 à la puissance \2", texte)

    # Racine carrée
    texte = texte.replace("√", "racine carrée de ")
    texte = re.sub(r"racine carrée de \(", "racine carrée de ", texte)

    # Symboles mathématiques
    texte = texte.replace("≈", " environ ")
    texte = texte.replace("=", " égale ")
    texte = texte.replace("+", " plus ")
    texte = texte.replace("-", " moins ")
    texte = texte.replace("/", " divisé par ")
    texte = texte.replace("(", "")
    texte = texte.replace(")", "")

    # Nettoyage final
    texte = re.sub(r"\s+", " ", texte).strip()
    return texte


def nettoyer_requete(texte: str) -> str:
    """
    Nettoie une requête utilisateur pour la recherche web.

    Args:
        texte: Requête brute.

    Returns:
        Requête nettoyée.
    """
    texte = texte.lower()

    a_supprimer = [
        "jarvis", "jarvis,", "hey jarvis", "ok jarvis",
        "donne-moi", "donne moi", "dis-moi", "dis moi",
        "quel est", "quelle est", "quels sont", "quelles sont",
        "c'est quoi", "qu'est-ce que", "qu'est ce que",
        "peux-tu", "peux tu", "pourrais-tu", "pourrais tu",
        "s'il te plaît", "s'il vous plaît", "stp", "svp",
        "fait-il", "fait il"
    ]

    for mot in a_supprimer:
        texte = texte.replace(mot, "")

    # Améliore les requêtes météo
    if any(mot in texte for mot in ["temps", "météo", "meteo"]):
        texte = texte.replace("quel temps", "météo")
        texte = texte.replace("temps", "météo")

    texte = re.sub(r"[^\w\sàâäéèêëïîôùûüç-]", " ", texte)
    texte = re.sub(r"\s+", " ", texte).strip()
    return texte
