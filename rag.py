"""
rag.py
------
La recherche documentaire (RAG) de Pharma'Assist, reprise de l'étape 08 du cours :

    1. découper les documents en morceaux        (decouper_documents)
    2. transformer des textes en vecteurs         (embedder)
    3. construire et sauvegarder un index FAISS   (construire_index)
    4. retrouver les morceaux les plus proches    (rechercher)

Les documents sont les fichiers Markdown de documents/, découpés par section (titre "## ").
L'index est construit automatiquement à la première recherche s'il n'existe pas.
Il est préférable de le construire à l'avance : python 03_indexer_et_tester_rag.py

Ce fichier n'est pas lancé directement : il est importé par les autres scripts.
"""

import json
import re
import time

import faiss
import numpy as np
from openai import APIStatusError, APITimeoutError, OpenAI

from config import CLE_API, DOSSIER_DOCUMENTS, DOSSIER_INDEX, MODELE_EMBEDDING, URL_API

FICHIER_INDEX = DOSSIER_INDEX / "index.faiss"
FICHIER_MORCEAUX = DOSSIER_INDEX / "morceaux.json"
FICHIER_MODELE = DOSSIER_INDEX / "modele.txt"   # modèle d'embedding utilisé pour l'index

TAILLE_MAX_MORCEAU = 1000   # nombre maximum de caractères par morceau
TAILLE_LOT = 16             # nombre de textes par appel à l'API d'embedding
PAUSE_ENTRE_LOTS = 1        # secondes entre deux appels (API gratuite)

client_embedding = OpenAI(base_url=URL_API, api_key=CLE_API, timeout=120, max_retries=5)


# --- 1. Découpage ----------------------------------------------------------------------
def regrouper_phrases(texte, taille_max):
    """Découpe un texte en morceaux d'au plus taille_max caractères, sans couper de phrase."""
    phrases = re.split(r"(?<=[.!?])\s+", texte)
    parties, courante = [], ""
    for phrase in phrases:
        if courante and len(courante) + 1 + len(phrase) > taille_max:
            parties.append(courante)
            courante = phrase
        else:
            courante = f"{courante} {phrase}".strip()
    if courante:
        parties.append(courante)
    return parties


def decouper_documents():
    """Découpe chaque document Markdown en morceaux, un par section (titre "## ").

    Chaque morceau : {"source": "click_and_collect.md", "section": "Paiement", "texte": "..."}
    Le titre du document et de la section sont ajoutés au texte pour donner du contexte.
    """
    morceaux = []
    for fichier in sorted(DOSSIER_DOCUMENTS.glob("*.md")):
        lignes = fichier.read_text(encoding="utf-8").splitlines()
        titre_document = lignes[0].lstrip("# ").strip() if lignes else fichier.stem
        section, contenu = None, []

        def ajouter_section():
            texte = " ".join(l for l in contenu if l.strip())
            if not section or not texte:
                return
            for partie in regrouper_phrases(texte, TAILLE_MAX_MORCEAU):
                morceaux.append({"source": fichier.name, "section": section,
                                 "texte": f"{titre_document} — {section}\n{partie}"})

        for ligne in lignes[1:]:
            if ligne.startswith("## "):
                ajouter_section()
                section, contenu = ligne[3:].strip(), []
            else:
                contenu.append(ligne)
        ajouter_section()
    return morceaux


# --- 2. Embeddings ---------------------------------------------------------------------
def embedder(textes, type_entree):
    """Transforme des textes en vecteurs normalisés.
    type_entree : "passage" pour les documents, "query" pour les questions."""
    vecteurs = []
    nombre_lots = (len(textes) + TAILLE_LOT - 1) // TAILLE_LOT
    for numero, debut in enumerate(range(0, len(textes), TAILLE_LOT), start=1):
        lot = textes[debut:debut + TAILLE_LOT]
        if nombre_lots > 1:
            print(f"   Embeddings : lot {numero}/{nombre_lots} ({len(lot)} textes)", flush=True)
            if numero > 1:
                time.sleep(PAUSE_ENTRE_LOTS)
        try:
            reponse = client_embedding.embeddings.create(
                model=MODELE_EMBEDDING, input=lot, encoding_format="float",
                extra_body={"input_type": type_entree, "truncate": "END"},   # paramètres NVIDIA
            )
        except APIStatusError as e:
            if e.status_code in (404, 410):
                raise SystemExit(
                    f"Le modèle d'embedding '{MODELE_EMBEDDING}' n'est pas disponible "
                    f"(erreur {e.status_code}). Choisissez-en un sur build.nvidia.com et indiquez-le "
                    "dans le .env : NVIDIA_EMBEDDING_MODEL=..."
                ) from None
            raise
        except APITimeoutError:
            raise SystemExit("L'API d'embedding ne répond pas. Réessayez dans quelques minutes.") from None
        vecteurs.extend(element.embedding for element in reponse.data)

    vecteurs = np.array(vecteurs, dtype="float32")
    faiss.normalize_L2(vecteurs)   # produit scalaire de vecteurs normalisés = similarité cosinus
    return vecteurs


# --- 3. Index FAISS ---------------------------------------------------------------------
def construire_index():
    """Découpe les documents, calcule les embeddings et sauvegarde l'index FAISS."""
    morceaux = decouper_documents()
    if not morceaux:
        raise FileNotFoundError(f"Aucun document Markdown dans {DOSSIER_DOCUMENTS}.")
    vecteurs = embedder([m["texte"] for m in morceaux], "passage")
    index = faiss.IndexFlatIP(vecteurs.shape[1])
    index.add(vecteurs)

    DOSSIER_INDEX.mkdir(exist_ok=True)
    faiss.write_index(index, str(FICHIER_INDEX))
    FICHIER_MORCEAUX.write_text(json.dumps(morceaux, indent=2, ensure_ascii=False), encoding="utf-8")
    FICHIER_MODELE.write_text(MODELE_EMBEDDING, encoding="utf-8")
    return index, morceaux


def charger_index():
    """Charge l'index sauvegardé. Le reconstruit s'il a été fait avec un autre modèle."""
    if not FICHIER_INDEX.exists():
        raise FileNotFoundError("Index introuvable.")
    if FICHIER_MODELE.exists() and FICHIER_MODELE.read_text(encoding="utf-8").strip() != MODELE_EMBEDDING:
        print("   Modèle d'embedding changé : reconstruction de l'index...")
        return construire_index()
    index = faiss.read_index(str(FICHIER_INDEX))
    morceaux = json.loads(FICHIER_MORCEAUX.read_text(encoding="utf-8"))
    return index, morceaux


# --- 4. Recherche -------------------------------------------------------------------------
_index, _morceaux = None, None


def rechercher(question, k=3):
    """Renvoie les k morceaux les plus proches de la question, avec leur score (0 à 1)."""
    global _index, _morceaux
    if _index is None:
        if FICHIER_INDEX.exists():
            _index, _morceaux = charger_index()
        else:
            print("   Index absent : construction de l'index FAISS...")
            _index, _morceaux = construire_index()

    scores, positions = _index.search(embedder([question], "query"), k)
    return [{**_morceaux[p], "score": round(float(s), 3)}
            for s, p in zip(scores[0], positions[0]) if p != -1]
