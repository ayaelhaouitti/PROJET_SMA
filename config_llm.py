"""
config_llm.py
-------------
Les modèles utilisés par les agents CrewAI.

L'API NVIDIA est compatible OpenAI : on utilise le connecteur OpenAI de CrewAI
(préfixe "openai/" devant le nom du modèle) avec l'adresse de l'API NVIDIA.

    - llm_agents      : les agents spécialisés (rapide, raisonnement court)
    - llm_superviseur : le manager du processus hiérarchique
                        (NVIDIA_THINKING_MODEL s'il est défini, sinon le même modèle)

Ce fichier n'est pas lancé directement : il est importé par les autres scripts.
"""

import config  # noqa: F401  (charge le .env et désactive la télémétrie AVANT crewai)
from config import CLE_API, EFFORT, FENETRE_CONTEXTE, MODELE, MODELE_SUPERVISEUR, URL_API

from crewai import LLM  # noqa: E402

llm_agents = LLM(
    model=f"openai/{MODELE}",
    base_url=URL_API,
    api_key=CLE_API,
    temperature=0,
    max_tokens=2048,
    reasoning_effort=EFFORT,
    timeout=120,
    context_window_size=FENETRE_CONTEXTE,
)

llm_superviseur = LLM(
    model=f"openai/{MODELE_SUPERVISEUR}",
    base_url=URL_API,
    api_key=CLE_API,
    temperature=0,
    max_tokens=4096,
    reasoning_effort="medium",
    timeout=180,
    context_window_size=FENETRE_CONTEXTE,
)
