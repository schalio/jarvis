from ddgs import DDGS
from config import SEARCH_MAX_RESULTS


def recherche_web(query: str, max_results: int = SEARCH_MAX_RESULTS) -> str:
    """Effectue une recherche DuckDuckGo et renvoie un résumé textuel."""
    try:
        print(f"[Recherche] Requête : {query}")
        with DDGS() as ddgs:
            results = []

            # Essaie d'abord la recherche d'actualités si pertinent
            if any(mot in query.lower() for mot in ["actualité", "actualites", "news", "dernières"]):
                try:
                    results = list(ddgs.news(query, max_results=max_results))
                    if results:
                        print("[Recherche] Mode actualités")
                except Exception:
                    print("[Recherche] Mode actualités échoué, bascule sur recherche classique")
                    results = []

            # Fallback ou recherche normale
            if not results:
                results = list(ddgs.text(query, max_results=max_results))

        print(f"[Recherche] {len(results)} résultats trouvés")

        if not results:
            return "Aucun résultat trouvé."

        resume = ""
        for i, r in enumerate(results, 1):
            titre = r.get("title", "")
            corps = r.get("body") or r.get("excerpt") or ""
            source = r.get("source", "")
            resume += f"{i}. {titre}"
            if source:
                resume += f" ({source})"
            resume += f"\n{corps}\n\n"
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
        "internet", "web", "google", "demain", "hier"
    ]
    texte = texte.lower()
    return any(mot in texte for mot in mots_cles)
