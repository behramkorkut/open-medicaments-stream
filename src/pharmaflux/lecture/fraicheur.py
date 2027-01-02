"""Ce que valent les données : par fichier, sa dernière version, son dernier relevé, et son état.

L'instant de l'index se demande à Qdrant, deux secondes au plus : sans réponse, il est dit inconnu.
Aucune autre lecture n'en dépend.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from typing import Any

from pharmaflux.evenements.volume import Decision
from pharmaflux.lecture import rendu as rd
from pharmaflux.lecture.etat import ENTITES, Etat
from pharmaflux.lecture.modeles import EtatDuFichier, ReponseFraicheur
from pharmaflux.silver.schema import texte_instant

DELAI_INDEX_S = 2.0

type SondeIndex = Callable[[], dict[str, Any] | None]


def sonder_qdrant() -> dict[str, Any] | None:
    """L'état que l'index a écrit dans Qdrant, ou None s'il ne répond pas ou n'existe pas."""
    from pharmaflux.index.qdrant import (
        QDRANT_PAR_DEFAUT,
        VARIABLE_QDRANT,
        Qdrant,
        QdrantIndisponible,
    )

    url = os.environ.get(VARIABLE_QDRANT) or QDRANT_PAR_DEFAUT
    try:
        with Qdrant(url, delai_s=DELAI_INDEX_S) as client:
            return client.lire_etat()
    except (QdrantIndisponible, OSError, KeyError, TypeError, ValueError):
        return None


def lire(etat: Etat, sonde: SondeIndex) -> ReponseFraicheur:
    entites = [e for e in ENTITES if e in etat.tables]
    fenetre = etat.fenetre(entites)
    relus = etat.releves
    bloques = {e.entite: e for e in relus.bloques(entites)}
    lignes = []
    for entite in entites:
        propre = etat.fenetre([entite])
        retenus = [c for c in relus.contenus[entite] if c.retenu and c.instant <= propre.fin]
        ecart = bloques.get(entite)
        if ecart is None:
            situation = EtatDuFichier.A_JOUR
        elif ecart.decision == Decision.ECARTE.value:
            situation = EtatDuFichier.ECARTE
        else:  # en attente, ou confirmé et pas encore appliqué
            situation = EtatDuFichier.EN_ATTENTE
        lignes.append(
            {
                "entite": entite,
                "fichier": etat.contrats[entite].fichier,
                "premier_releve": texte_instant(propre.debut),
                "derniere_version": texte_instant(retenus[-1].instant),
                "date_source": relus.date_affichee(entite, propre.fin),
                "dernier_releve": texte_instant(propre.fin),
                "etat": situation.value,
                "en_recul": bool(relus.reculs_actifs([entite], propre.fin)),
                "lignes_du_premier_releve": etat.ouvertes_au_premier.get(entite, 0),
            }
        )
    index = sonde() or {}
    donnees = {
        "dernier_passage_de_collecte": texte_instant(relus.passages[-1].debut),
        "collecte_en_cours": relus.en_cours is not None,
        "entites": lignes,
        "index": {
            "etat": "lu" if index.get("instant") else "inconnu",
            "instant": index.get("instant"),
            "pages_has_collectees_jusqu_au": (index.get("has") or {}).get("collecte"),
        },
    }
    page = rd.Page(
        lambda _nombre, _sources: (donnees, None),
        0,
        fenetre.fin,
        fenetre,
        [*rd.sur_la_fenetre(etat, entites), *rd.a_un_instant(etat, entites, fenetre.fin)],
    )
    return rd.rendre(ReponseFraicheur, page, None)
