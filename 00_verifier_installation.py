"""
00_verifier_installation.py
---------------------------
Vérifie que tout est prêt AVANT de travailler : version de Python, paquets, clé API,
modèle de langage et modèle d'embedding.

Lancement (depuis le dossier projet/, environnement activé) :
    python 00_verifier_installation.py

À relancer quelques jours avant la présentation : le catalogue gratuit de NVIDIA évolue,
un modèle peut être retiré (erreur 404 / 410).
"""

import importlib
import sys
import time

print(f"Python {sys.version.split()[0]}", end=" ")
if sys.version_info >= (3, 14):
    print("❌ CrewAI nécessite Python 3.13 au maximum.")
    sys.exit(1)
print("✅")

for paquet in ["crewai", "dotenv", "openai", "faiss", "numpy", "mcp"]:
    try:
        importlib.import_module(paquet)
        print(f"Paquet {paquet:8} ✅")
    except ImportError:
        print(f"Paquet {paquet:8} ❌ (pip install -r requirements.txt)")
        sys.exit(1)

import config  # noqa: E402

config.verifier_cle()
print(f"Clé API          ✅ ({config.CLE_API[:10]}...)")
print(f"Modèle agents    : {config.MODELE}")
print(f"Modèle manager   : {config.MODELE_SUPERVISEUR}")
print(f"Modèle embedding : {config.MODELE_EMBEDDING}")
print(f"Options          : classifieur={config.CLASSIFIEUR_ENTREE}, juge={config.JUGE_SORTIE}, "
      f"data.gouv={config.AVEC_DATAGOUV}")

from config_llm import llm_agents  # noqa: E402

print("\nAppel du modèle de langage...", flush=True)
debut = time.time()
try:
    reponse = llm_agents.call("Réponds uniquement par le mot : OK")
    print(f"   Réponse : {str(reponse).strip()[:80]!r} en {time.time() - debut:.1f} s ✅")
except Exception as e:
    print(f"   ❌ {type(e).__name__} : {e}")
    print("   401 = clé invalide ; 404/410 = modèle retiré ; 429 = trop de requêtes ; 503 = surcharge.")
    sys.exit(1)

print("Appel du modèle d'embedding...", flush=True)
from rag import embedder  # noqa: E402

vecteur = embedder(["test"], "query")
print(f"   Vecteur de {vecteur.shape[1]} dimensions ✅")

print("\nTout est prêt. Étape suivante : python 01_tester_outils.py")
