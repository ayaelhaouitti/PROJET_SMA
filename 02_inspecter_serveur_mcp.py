"""
02_inspecter_serveur_mcp.py
---------------------------
Client MCP SANS IA : démarre le serveur de la pharmacie, liste ses outils et en appelle.
(Équivalent de 05_MCP/01_inspecter_serveur.py du cours, avec le SDK MCP v1 de CrewAI.)

On observe :
    - les outils sont DÉCOUVERTS auprès du serveur (nom, description, schéma JSON) ;
    - les outils de commande n'ont pas de paramètre « client » : l'identité est imposée
      au lancement du serveur (variable PHARMA_CLIENT), le modèle ne peut pas la choisir.

Lancement :
    python 02_inspecter_serveur_mcp.py

EXERCICES :
    1. Lancez le serveur avec PHARMA_CLIENT="Mme Dubois" : voit-elle la commande de M. Leroy ?
    2. Ouvrez le serveur dans le MCP Inspector (voir README) et créez une commande à la main.
"""

import asyncio
import json
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

import config
import outils_pharmacie as ph


async def main():
    ph.reinitialiser()
    serveur = StdioServerParameters(
        command=sys.executable,
        args=[str(config.DOSSIER / "serveur_pharmacie_mcp.py")],
        env={**os.environ, "PHARMA_CLIENT": "M. Leroy"},
        cwd=str(config.DOSSIER),
    )
    async with stdio_client(serveur) as (lecture, ecriture):
        async with ClientSession(lecture, ecriture) as session:
            infos = await session.initialize()
            print(f"Serveur : {infos.serverInfo.name}\nInstructions : {infos.instructions}\n")

            outils = await session.list_tools()
            print("OUTILS DÉCOUVERTS")
            for outil in outils.tools:
                parametres = list(outil.inputSchema.get("properties", {}))
                print(f"  - {outil.name}({', '.join(parametres)})\n      {outil.description.splitlines()[0]}")

            async def appeler(nom, arguments):
                resultat = await session.call_tool(nom, arguments)
                texte = resultat.content[0].text if resultat.content else ""
                print(f"\n▶ {nom}({arguments})\n  {texte}")
                return json.loads(texte) if texte.startswith("{") else texte

            await appeler("rechercher_produit", {"texte": "allergie"})
            await appeler("creer_commande", {"produit_id": "P010", "quantite": 1})
            await appeler("lister_mes_commandes", {})
            await appeler("annuler_commande", {"numero": "CMD-0001"})
    ph.reinitialiser()


if __name__ == "__main__":
    asyncio.run(main())
