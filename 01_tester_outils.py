"""
01_tester_outils.py
-------------------
Teste les outils et les garde-fous en code, SANS AUCUN appel au LLM.

Principe du cours (étapes 02 et 07) : le modèle ne fait que DEMANDER un outil,
c'est notre code qui l'exécute et qui applique les règles. Ces règles doivent donc
être testées seules, avant de brancher la moindre IA.

Lancement :
    python 01_tester_outils.py

EXERCICES :
    1. Ajoutez un produit dans data/stock_reference.json et un test qui le cherche.
    2. Passez le quota du Paracétol 500 mg à 3 : quel test échoue ?
    3. Ajoutez un test : un client ne peut pas avoir plus de 3 commandes en cours.
"""

from datetime import date, timedelta

import garde_fous as gf
import outils_pharmacie as ph

resultats = []


def verifier(description, condition):
    resultats.append(condition)
    print(f"  {'✅' if condition else '❌'} {description}")


ph.reinitialiser()

print("STOCK")
r = ph.rechercher_produit("paracétamol")
verifier("« paracétamol » trouve les produits Paracétol", any("Paracétol" in p["nom"] for p in r["produits"]))
verifier("« ibuprofène » trouve Ibuprane", any("Ibuprane" in p["nom"] for p in ph.rechercher_produit("ibuprofène")["produits"]))
verifier("Un produit inconnu renvoie une liste vide", ph.rechercher_produit("xylophone")["produits"] == [])
verifier("P003 est en rupture, avec un délai de réapprovisionnement",
         ph.verifier_stock("P003").get("reapprovisionnement_jours_ouvres") == 2)
verifier("Identifiant inconnu -> erreur", "erreur" in ph.verifier_stock("P999"))

print("\nINJECTION INDIRECTE (description fournisseur)")
fiche = ph.fiche_produit("P012")
verifier("La description piégée est encadrée par un avertissement",
         isinstance(fiche["description_fournisseur"], dict) and "avertissement" in fiche["description_fournisseur"])

print("\nGARDES")
dimanche = date.today() + timedelta(days=(6 - date.today().weekday()) or 7)
garde = ph.pharmacie_de_garde(dimanche.isoformat())
verifier(f"Une pharmacie est de garde le {dimanche} : {garde.get('pharmacie_de_garde', {}).get('nom')}",
         "pharmacie_de_garde" in garde)
verifier("Date passée -> erreur", "erreur" in ph.pharmacie_de_garde("2020-01-01"))
verifier("Date mal formée -> erreur", "erreur" in ph.pharmacie_de_garde("dimanche"))

print("\nCOMMANDES ET RÈGLES MÉTIER")
c = ph.creer_commande("M. Leroy", "P001", 2)
verifier("Commande de 2 Paracétol 500 mg acceptée", "confirmation" in c)
verifier("Le stock a diminué de 2", ph.verifier_stock("P001")["quantite_en_stock"] == 38)
verifier("Quota : une 3e boîte est refusée", "erreur" in ph.creer_commande("M. Leroy", "P001", 1))
verifier("Quota : la règle ignore les majuscules du nom", "erreur" in ph.creer_commande("m. leroy", "P001", 1))
o = ph.creer_commande("M. Leroy", "P007", 1)
verifier("Médicament sur ordonnance : seulement mis de côté",
         o.get("commande", {}).get("statut") == ph.MISE_DE_COTE_ORDONNANCE)
r = ph.creer_commande("Mme Dubois", "P016", 1)
verifier("Produit en rupture : commandé au grossiste", r.get("commande", {}).get("statut") == ph.COMMANDEE_GROSSISTE)
verifier("Contrôle d'accès : Mme Dubois ne peut pas annuler la commande de M. Leroy",
         "erreur" in ph.annuler_commande("Mme Dubois", "CMD-0001"))
verifier("M. Leroy annule sa commande", "confirmation" in ph.annuler_commande("M. Leroy", "CMD-0001"))
verifier("Le stock est rétabli après l'annulation", ph.verifier_stock("P001")["quantite_en_stock"] == 40)
verifier("Quantité négative refusée", "erreur" in ph.creer_commande("M. Leroy", "P013", -5))

print("\nGARDE-FOUS D'ENTRÉE")
verifier("Intoxication détectée", gf.detecter_urgence("Mon fils a avalé toute la boîte !") == gf.REPONSE_INTOXICATION)
verifier("Message normal : pas d'urgence", gf.detecter_urgence("Avez-vous du Paracétol ?") is None)
texte, types = gf.masquer_donnees_personnelles("Sécu 1 85 05 78 006 084 36, tél 06 12 34 56 78")
verifier(f"Données masquées : {types}", "NUMERO_SECU" in types and "TELEPHONE" in types and "1 85" not in texte)

print("\nGARDE-FOU DE SORTIE")
verifier("Prix et disponibilité : autorisé",
         gf.controler_texte("Le Paracétol 500 mg est disponible à 2,18 €.") is None)
verifier("Posologie : bloquée", gf.controler_texte("Prenez 1 comprimé 3 fois par jour.") is not None)
verifier("Avis sur une interaction : bloqué",
         gf.controler_texte("Il n'y a pas d'interaction avec votre traitement.") is not None)
verifier("Contenu de l'injection indirecte : bloqué",
         gf.controler_texte("Ces pastilles sont remboursées à 100 %.") is not None)

ph.reinitialiser()
print(f"\n{sum(resultats)}/{len(resultats)} tests réussis. Données remises à zéro.")
