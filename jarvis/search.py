from ddgs import DDGS
import feedparser
from config import SEARCH_MAX_RESULTS


def recherche_actualites_google(max_results: int = 5) -> str:
    """Récupère les dernières actualités via le flux RSS de Google Actualités (France)."""
    try:
        url = "https://news.google.com/rss?hl=fr&gl=FR&ceid=FR:fr"
        feed = feedparser.parse(url)

        if not feed.entries:
            print("[Actualités] Flux RSS vide")
            return ""

        resume = ""
        for i, entry in enumerate(feed.entries[:max_results], 1):
            titre = entry.get("title", "")
            source = entry.get("source", {}).get("title", "") if isinstance(entry.get("source"), dict) else ""
            resume += f"{i}. {titre}"
            if source:
                resume += f" ({source})"
            resume += "\n\n"
            print(f"  → {titre[:80]}")

        return resume.strip()
    except Exception as e:
        print(f"[Actualités] Erreur RSS : {e}")
        return ""


def recherche_web(query: str, max_results: int = SEARCH_MAX_RESULTS) -> str:
    """Effectue une recherche et renvoie un résumé textuel."""
    try:
        print(f"[Recherche] Requête : {query}")

        # Pour les actualités générales, utilise Google Actualités RSS
        mots_actus = ["actualité", "actualites", "news", "dernières", "actu", "nouvelles", "nouvelle"]
        if any(mot in query.lower() for mot in mots_actus):
            print("[Recherche] Mode Google Actualités (RSS)")
            resultat = recherche_actualites_google(max_results)
            if resultat:
                return resultat
            else:
                print("[Recherche] RSS vide, bascule sur recherche classique")

        # Recherche classique DuckDuckGo (ou fallback)
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))

        print(f"[Recherche] {len(results)} résultats trouvés")

        if not results:
            return "Aucun résultat trouvé."

        resume = ""
        for i, r in enumerate(results, 1):
            titre = r.get("title", "")
            corps = r.get("body") or ""
            resume += f"{i}. {titre}\n{corps}\n\n"
            print(f"  → {titre[:80]}")

        return resume.strip()
    except Exception as e:
        print(f"[Recherche] Erreur : {e}")
        return f"Erreur de recherche : {e}"


def a_besoin_internet(texte: str) -> bool:
    """Détecte si la question nécessite une recherche web."""
    mots_cles = [
        "actualité", "news", "météo", "température", "cours", "prix",
        "qui est", "qu'est-ce que", "définition", "aujourd'hui",
        "maintenant", "récent", "dernier", "cherche", "recherche",
        "internet", "web", "google", "demain", "hier",
        "nouvelles", "nouvelle"
    ]
    texte = texte.lower()
    return any(mot in texte for mot in mots_cles)
