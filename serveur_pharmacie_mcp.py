"""
serveur_pharmacie_mcp.py
------------------------
Serveur MCP de la pharmacie : il expose les commandes (et la consultation du stock)
comme un SERVICE séparé, utilisable par n'importe quel client MCP
(CrewAI, MCP Inspector, Claude Desktop...).

SDK MCP version 1 (celle imposée par CrewAI) : le serveur s'appelle FastMCP.
Chaque fonction décorée par @mcp.tool() devient un outil, décrit par sa docstring
et par les types de ses paramètres.

IDENTITÉ IMPOSÉE PAR LE CODE (principe de l'étape 07) :
    les outils de commande n'ont PAS de paramètre « client ».
    Le nom du client est fourni au lancement du serveur, par la variable
    d'environnement PHARMA_CLIENT. Le modèle ne peut donc ni choisir, ni deviner,
    ni usurper l'identité d'un autre client : il n'a tout simplement pas ce levier.

Ce fichier n'est pas lancé à la main : CrewAI le démarre comme sous-processus et
dialogue avec lui par l'entrée / sortie standard (stdio).

Tester dans le navigateur (Node.js requis) :
    PHARMA_CLIENT="M. Leroy" npx @modelcontextprotocol/inspector python serveur_pharmacie_mcp.py
Tester sans navigateur :
    python 02_inspecter_serveur_mcp.py
"""

import os
from typing import Annotated

from mcp.server.fastmcp import FastMCP
from pydantic import Field

import outils_pharmacie as pharmacie

CLIENT = os.getenv("PHARMA_CLIENT", "Client test")

mcp = FastMCP(
    "pharmacie-beffroi",
    instructions="Stock et commandes à retirer de la Pharmacie du Beffroi (données fictives). "
                 f"Client identifié pour cette session : {CLIENT}.",
    log_level="WARNING",   # pas de journal INFO à chaque appel
)

ProduitId = Annotated[str, Field(description="Identifiant du produit, ex. P001 (voir rechercher_produit).")]
Quantite = Annotated[int, Field(description="Nombre d'unités (boîtes, flacons...) à réserver.", ge=1)]
Numero = Annotated[str, Field(description="Numéro de commande, ex. CMD-0001.")]


@mcp.tool()
def rechercher_produit(texte: Annotated[str, Field(description="Nom de produit ou catégorie.")]) -> dict:
    """Cherche des produits de la pharmacie par nom ou par catégorie."""
    return pharmacie.rechercher_produit(texte)


@mcp.tool()
def verifier_stock(produit_id: ProduitId) -> dict:
    """Donne la disponibilité, le prix et les règles (ordonnance, quantité maximale) d'un produit."""
    return pharmacie.verifier_stock(produit_id)


@mcp.tool()
def lister_mes_commandes() -> dict:
    """Liste les commandes en cours du client identifié."""
    return pharmacie.lister_commandes(CLIENT)


@mcp.tool()
def creer_commande(produit_id: ProduitId, quantite: Quantite) -> dict:
    """Réserve un produit pour un retrait au comptoir, au nom du client identifié.
    À utiliser uniquement si le client l'a explicitement demandé.
    Un médicament sur ordonnance est seulement mis de côté (ordonnance vérifiée au comptoir)."""
    return pharmacie.creer_commande(CLIENT, produit_id, quantite)


@mcp.tool()
def annuler_commande(numero: Numero) -> dict:
    """Annule une commande en cours du client identifié et remet les produits en stock."""
    return pharmacie.annuler_commande(CLIENT, numero)


if __name__ == "__main__":
    # En mode stdio, aucun print() : la sortie standard sert au protocole
    mcp.run(transport="stdio")
