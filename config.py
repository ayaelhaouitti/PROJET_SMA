"""
config.py
---------
Configuration commune de Pharma'Assist : chemins, clé API, modèles, options des garde-fous.

Le projet est AUTONOME : tous les chemins sont calculés à partir de ce dossier.
On peut donc copier le dossier projet/ n'importe où, il fonctionne de la même façon.

Le fichier .env est cherché :
    1. dans ce dossier (projet/.env) — recommandé ;
    2. sinon dans les dossiers parents (par exemple le .env du dépôt du cours).

Ce fichier n'est pas lancé directement : il est importé par les autres scripts.
"""

import os
from pathlib import Path

from dotenv import find_dotenv, load_dotenv

# --- Chemins ------------------------------------------------------------------------
DOSSIER = Path(__file__).resolve().parent
DOSSIER_DATA = DOSSIER / "data"
DOSSIER_DOCUMENTS = DOSSIER / "documents"
DOSSIER_INDEX = DOSSIER / "index_faiss"
DOSSIER_RESULTATS = DOSSIER / "resultats"

# --- Variables d'environnement --------------------------------------------------------
# override=False : une variable déjà définie (projet/.env) n'est pas écrasée par un .env parent
load_dotenv(DOSSIER / ".env")
load_dotenv(find_dotenv(usecwd=True), override=False)

# Désactivation de la télémétrie de CrewAI (à faire AVANT d'importer crewai)
os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")

URL_API = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
CLE_API = os.getenv("NVIDIA_API_KEY")
MODELE = os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3.5-super-vl-120b-a12b")
MODELE_SUPERVISEUR = os.getenv("NVIDIA_THINKING_MODEL") or MODELE
MODELE_EMBEDDING = os.getenv("NVIDIA_EMBEDDING_MODEL", "nvidia/nemotron-3.5-embed-1b")
EFFORT = os.getenv("NVIDIA_REASONING_EFFORT", "low")


def lire_option(nom, defaut):
    """Lit une option oui/non dans le .env (1, true, oui, yes = activée)."""
    valeur = os.getenv(nom)
    if valeur is None:
        return defaut
    return valeur.strip().lower() in {"1", "true", "oui", "yes", "o", "y"}


# --- Options des garde-fous et des spécialistes -----------------------------------------
# Classification de chaque message par le LLM avant l'équipe (1 appel en plus par message)
CLASSIFIEUR_ENTREE = lire_option("PHARMA_CLASSIFIEUR_ENTREE", True)
# Vérification de la réponse finale par un LLM juge (1 appel en plus par message)
JUGE_SORTIE = lire_option("PHARMA_JUGE_SORTIE", False)
# Spécialiste data.gouv.fr (serveur MCP public, parfois indisponible)
AVEC_DATAGOUV = lire_option("PHARMA_DATAGOUV", False)

# --- Limites ------------------------------------------------------------------------------
MAX_RPM = 30               # requêtes par minute envoyées par une équipe (API gratuite)
FENETRE_CONTEXTE = 32000   # taille de contexte indiquée à CrewAI (sinon il suppose 8 192)
TOURS_EN_MEMOIRE = 4       # nombre d'échanges précédents transmis à l'équipe (mémoire courte)


def verifier_cle():
    """Arrête le programme avec un message clair si la clé API est absente."""
    if not CLE_API or CLE_API.startswith("nvapi-xxx"):
        raise SystemExit(
            "Clé API absente. Copiez .env.example en .env dans le dossier projet/ "
            "et renseignez NVIDIA_API_KEY (voir README.md, section Installation)."
        )
