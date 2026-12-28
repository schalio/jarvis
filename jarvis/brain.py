import ollama
import re
from datetime import datetime
from jarvis.search import recherche_web, a_besoin_internet
from jarvis.utils import nettoyer_requete
from config import (
    OLLAMA_MODEL,
    OLLAMA_TEMPERATURE,
    OLLAMA_NUM_PREDICT,
    OLLAMA_NUM_CTX,
)


def repondre(texte: str) -> str:
    """Génère une réponse via Ollama, avec recherche web si nécessaire."""
    print("Réflexion en cours (Ollama)...")

    maintenant = datetime.now()
    date_str = maintenant.strftime("%A %d %B %Y")
    heure_str = maintenant.strftime("%H:%M")

    # Recherche web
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
                    f"Si des informations récentes te sont fournies, utilise-les obligatoirement. "
                    f"Ne dis jamais que tu n’as pas accès aux informations en temps réel."
                )
            }
        ]

        if contexte_web:
            messages.append({
                "role": "system",
                "content": f"Informations récentes trouvées sur internet :\n{contexte_web}"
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
            }
        )

        reponse = response["message"]["content"].strip()
        print(f"[DEBUG brut] {reponse}")

        # Nettoyage des balises de réflexion
        reponse = re.sub(r"<think>.*?</think>", "", reponse, flags=re.DOTALL | re.IGNORECASE)
        reponse = re.sub(r"Thinking\.\.\..*?(done thinking\.|$)", "", reponse, flags=re.DOTALL | re.IGNORECASE)
        reponse = reponse.strip()

        return reponse if reponse else "Je n’ai pas bien compris."

    except Exception as e:
        print(f"Erreur Ollama : {e}")
        return "Désolé, une erreur est survenue."
