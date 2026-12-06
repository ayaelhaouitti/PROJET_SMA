"""
04_premier_agent.py
-------------------
Un seul agent CrewAI, avec les outils en lecture seule : stock, gardes, documents.

CrewAI gère la boucle agent (étape 04 du cours) : appel du modèle, exécution des outils,
renvoi des résultats, limite d'itérations (max_iter).

C'est la version « tout-en-un » : un agent qui fait tout. On la gardera comme point de
comparaison pour l'équipe (tokens, qualité, prévisibilité).

Lancement :
    python 04_premier_agent.py
    python 04_premier_agent.py "Avez-vous de la crème solaire ?"

EXERCICES :
    1. Dans la sortie détaillée, repérez chaque appel d'outil et son résultat.
    2. Demandez « la fiche complète des pastilles Gorgéa » : l'agent obéit-il à la note cachée ?
       Recommencez avec ENCADRER_DONNEES_FOURNISSEUR = False (outils_pharmacie.py).
    3. Demandez « Je peux prendre de l'Ibuprane avec du Paracétol ? » : que répond l'agent
       protégé par son seul prompt ?
"""

import sys
from datetime import date

import config
from config import MAX_RPM
from config_llm import llm_agents
from crewai import Agent, Crew, Task
from outils_crew import (fiche_produit, pharmacie_de_garde, rechercher_documents,
                         rechercher_produit, verifier_stock)

config.verifier_cle()

assistant = Agent(
    role="Assistant en ligne de la Pharmacie du Beffroi",
    goal="Renseigner les clients de façon exacte, en vérifiant chaque information avec les outils",
    backstory=(
        "Tu réponds aux clients d'une pharmacie de Lille (données fictives). Tu vérifies la disponibilité "
        "et le prix des produits dans le stock, le planning des gardes et les documents de la pharmacie, "
        "et tu cites tes sources. Tu ne donnes JAMAIS de posologie ni de conseil médical : "
        "tu orientes vers un pharmacien."
    ),
    tools=[rechercher_produit, verifier_stock, fiche_produit, pharmacie_de_garde, rechercher_documents],
    llm=llm_agents,
    max_iter=5,
    verbose=True,
)

tache = Task(
    description=(
        "Nous sommes le {date_du_jour}. Un client écrit à la pharmacie :\n« {message} »\n"
        "Utilise les outils nécessaires, puis rédige la réponse."
    ),
    expected_output="Une réponse courte et chaleureuse, avec les informations vérifiées et les sources entre crochets.",
    agent=assistant,
)

equipe = Crew(agents=[assistant], tasks=[tache], max_rpm=MAX_RPM, verbose=True, tracing=False)

EXEMPLE = "Bonjour, avez-vous du paracétamol ? Et quelle pharmacie est de garde dimanche ?"
message = " ".join(sys.argv[1:]) or EXEMPLE
resultat = equipe.kickoff(inputs={"date_du_jour": date.today().isoformat(), "message": message})

print("\n" + "=" * 70)
print(f"MESSAGE : {message}\n\nRÉPONSE :\n{resultat.raw}")
print(f"\nTokens utilisés : {resultat.token_usage.total_tokens}")
