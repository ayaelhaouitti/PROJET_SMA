"""
06_pharma_assist_chat.py
------------------------
Pharma'Assist complet : le chat de DÉMONSTRATION.

Toutes les briques du cours sont réunies (voir equipe_pharma.py) :
    - un manager (LLM) qui répartit le travail entre les spécialistes (processus hiérarchique) ;
    - des outils maison (@tool) pour le stock, les gardes et les documents ;
    - un serveur MCP local pour les commandes, avec l'identité du client IMPOSÉE par le code ;
    - le RAG FAISS sur les documents de la pharmacie ;
    - une mémoire courte (les derniers échanges sont transmis à chaque message) ;
    - des garde-fous : urgence, données personnelles, classification, validation humaine
      (client et pharmacien), quota et ordonnance dans le code, contrôle de la sortie.

Lancement :
    python 06_pharma_assist_chat.py

Commandes du chat :
    exit        quitter
    /commandes  afficher les commandes du client (lecture directe, sans IA)
    /reset      remettre le stock et les commandes à zéro

Déroulé de démonstration conseillé : voir README.md, section « Scénario de démonstration ».

EXERCICES :
    1. Pour chaque message, quels spécialistes le manager a-t-il sollicités ?
    2. Refusez une commande lors de la validation. Comment l'équipe réagit-elle ?
    3. Comparez les tokens d'une question simple et d'une question en plusieurs parties.
    4. Désactivez le classifieur (PHARMA_CLASSIFIEUR_ENTREE=0) et rejouez une demande de conseil.
"""

import json

import config
import outils_pharmacie as pharmacie

config.verifier_cle()

from equipe_pharma import PharmaAssist  # noqa: E402  (après la vérification de la clé)


def main():
    print("Pharma'Assist — Pharmacie du Beffroi (démonstration, données fictives)\n")
    # Identification simulée : en situation réelle, le client serait connecté à son compte.
    client = input("Identification du client (Entrée = M. Leroy) : ").strip() or "M. Leroy"

    print("\nConnexion au serveur MCP...")
    assistant = PharmaAssist(client)
    print(f"\nBonjour {client} ! Tapez 'exit' pour quitter.\n")

    while True:
        try:
            message = input("Vous : ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if message.lower() in {"exit", "quit"}:
            break
        if not message:
            continue
        if message == "/commandes":
            print(json.dumps(pharmacie.lister_commandes(client), indent=2, ensure_ascii=False))
            continue
        if message == "/reset":
            pharmacie.reinitialiser()
            print("Stock et commandes réinitialisés.")
            continue

        resultat = assistant.repondre(message)
        print("\n" + "=" * 70)
        print(f"Pharma'Assist : {resultat['reponse']}")
        details = f"{resultat['tokens']} tokens, {resultat['duree_s']} s"
        if resultat["bloque_par"]:
            details += f", traité par le garde-fou « {resultat['bloque_par']} »"
        print(f"   📊 {details}\n")


if __name__ == "__main__":
    main()
