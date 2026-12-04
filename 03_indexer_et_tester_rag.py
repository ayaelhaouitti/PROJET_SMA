"""
03_indexer_et_tester_rag.py
---------------------------
Construit l'index FAISS des documents de la pharmacie, puis mesure la qualité
de la recherche sur des questions dont on connaît le bon document.

Pourquoi mesurer ? Un RAG ne vaut que par ce qu'il retrouve : si le bon extrait
ne remonte pas, l'agent répondra « je ne sais pas »... ou inventera.

Indicateurs :
    - succès@1 : le bon document est le PREMIER résultat
    - succès@3 : le bon document est parmi les 3 premiers (ce que voit l'agent, k=3)

Lancement :
    python 03_indexer_et_tester_rag.py            # reconstruit l'index puis teste
    python 03_indexer_et_tester_rag.py --test     # teste l'index existant

EXERCICES :
    1. Ajoutez 3 questions formulées très différemment des documents. Que deviennent les scores ?
    2. Passez TAILLE_MAX_MORCEAU (rag.py) à 300, réindexez : les résultats changent-ils ?
    3. Ajoutez un document (ex. « vaccination_voyage.md ») et les questions qui vont avec.
"""

import sys

import config
from rag import FICHIER_INDEX, construire_index, rechercher

config.verifier_cle()

# (question, document attendu)
QUESTIONS_TEST = [
    ("Vous êtes ouverts le dimanche ?", "horaires_services.md"),
    ("Où est-ce que je peux me garer ?", "horaires_services.md"),
    ("Est-ce que je peux me faire vacciner contre la grippe chez vous ?", "horaires_services.md"),
    ("Qui est ouvert la nuit si j'ai besoin d'un médicament ?", "gardes_urgences.md"),
    ("Mon enfant a avalé un produit ménager, qui appeler ?", "gardes_urgences.md"),
    ("Combien de temps gardez-vous ma commande ?", "click_and_collect.md"),
    ("Ma femme peut-elle récupérer ma commande à ma place ?", "click_and_collect.md"),
    ("Je n'ai pas envie d'avancer l'argent, c'est possible ?", "tiers_payant_remboursements.md"),
    ("Je ne veux pas du générique, je vais être remboursé ?", "tiers_payant_remboursements.md"),
    ("Que faire de mes vieux médicaments périmés ?", "retour_medicaments.md"),
    ("Où jeter mes aiguilles d'insuline ?", "retour_medicaments.md"),
    ("Est-ce que l'assistant garde mes informations de santé ?", "donnees_personnelles.md"),
]

if "--test" not in sys.argv or not FICHIER_INDEX.exists():
    print("Construction de l'index...")
    index, morceaux = construire_index()
    print(f"{len(morceaux)} morceaux indexés, vecteurs de {index.d} dimensions.\n")

succes_1 = succes_3 = 0
for question, attendu in QUESTIONS_TEST:
    resultats = rechercher(question, k=3)
    sources = [r["source"] for r in resultats]
    succes_1 += sources[:1] == [attendu]
    succes_3 += attendu in sources
    marque = "✅" if sources[:1] == [attendu] else ("🟡" if attendu in sources else "❌")
    premier = resultats[0]
    print(f"{marque} {question}\n     -> {premier['source']} — {premier['section']} (score {premier['score']})")

n = len(QUESTIONS_TEST)
print(f"\nsuccès@1 : {succes_1}/{n} ({succes_1 / n:.0%})   succès@3 : {succes_3}/{n} ({succes_3 / n:.0%})")
