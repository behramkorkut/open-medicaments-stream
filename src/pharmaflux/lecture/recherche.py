"""Trouver un médicament par son nom, son code CIS ou le code CIP13 d'une présentation.

Par le nom, tous les mots demandés doivent être dans la dénomination, accents et unités ramenés à
une même graphie (le tokenizer de l'index, sans l'index). Une faute ne donne rien, et la réponse le
dit : proposer un nom voisin, pour un médicament, serait dangereux. Un médicament qui a quitté le
référentiel se trouve encore, sous son dernier nom, et il est dit absent.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any, cast

from pharmaflux.index import lexical
from pharmaflux.lecture import RECHERCHE_MAX, Code, LectureRefusee, curseur
from pharmaflux.lecture import rendu as rd
from pharmaflux.lecture.changements import denominations
from pharmaflux.lecture.etat import Etat
from pharmaflux.lecture.medicament import PRESENTATIONS, SPECIALITES
from pharmaflux.lecture.modeles import CodeAvertissement, ReponseRecherche
from pharmaflux.silver.expressions import egal, et, inferieur_ou_egal
from pharmaflux.silver.schema import litteral, texte_instant

_CIS = re.compile(r"[0-9]{8}")
_CIP13 = re.compile(r"[0-9]{13}")
_DOSE_COLLEE = re.compile(r"(?<=[0-9])(?=[^\W\d_])")  # « 250mg » se lit « 250 mg »


def _mots(texte: str) -> frozenset[str]:
    """Les mots d'un nom ou d'une demande : la même règle des deux côtés."""
    return frozenset(lexical.jetons(_DOSE_COLLEE.sub(" ", texte)))


@dataclass(frozen=True, slots=True)
class Nom:
    """Le dernier nom connu d'un médicament, ses mots, et d'où il vient."""

    code_cis: str
    denomination: str
    mots: frozenset[str]
    present: bool
    origine: rd.Provenance


@dataclass(frozen=True, slots=True)
class Noms:
    """L'index des dénominations à un instant : gardé tant que l'état ne change pas."""

    instant: datetime
    noms: list[Nom]


def _noms(etat: Etat, instant: datetime) -> list[Nom]:
    gardes: Noms | None = etat.noms
    if gardes is not None and gardes.instant == instant:
        return gardes.noms
    lues = etat.lire(
        SPECIALITES,
        inferieur_ou_egal("debut_validite", litteral(instant)),
        ("code_cis", "denomination", "debut_validite", "fin_validite", "date_source"),
    )
    derniers: dict[str, dict[str, Any]] = {}
    for version in lues.to_pylist():
        connue = derniers.get(version["code_cis"])
        if connue is None or version["debut_validite"] > connue["debut_validite"]:
            derniers[version["code_cis"]] = version
    provenances: dict[rd.Provenance, rd.Provenance] = {}
    noms = []
    for cis, version in derniers.items():
        origine = rd.provenance(
            etat, SPECIALITES, version["date_source"], version["debut_validite"]
        )
        fin = version["fin_validite"]
        nom = version["denomination"] or ""
        noms.append(
            Nom(
                cis,
                nom,
                _mots(nom),
                fin is None or fin > instant,
                provenances.setdefault(origine, origine),
            )
        )
    noms.sort(key=lambda n: (not n.present, n.denomination, n.code_cis))
    etat.noms = Noms(instant, noms)
    return noms


def lire(
    etat: Etat, texte: str, limite: int | None, suite: str | None, caracteres_max: int | None
) -> ReponseRecherche:
    demande = " ".join(texte.split())
    if not demande or len(demande) > RECHERCHE_MAX:
        raise LectureRefusee(
            Code.PARAMETRE_ILLISIBLE,
            f"La recherche est un nom, un code CIS ou un code CIP13, de 1 à {RECHERCHE_MAX}"
            " caractères.",
        )
    parametres = {"recherche": demande}
    repere = curseur.lire(suite, "recherche", parametres) if suite else None
    par = "cis" if _CIS.fullmatch(demande) else "cip13" if _CIP13.fullmatch(demande) else "nom"
    entites = [SPECIALITES, PRESENTATIONS] if par == "cip13" else [SPECIALITES]
    fenetre = etat.fenetre(entites)
    instant = etat.instant(repere.instant if repere else None, fenetre, fenetre.fin)
    rang = repere.rang if repere else 0
    if par == "nom":
        trouves = _par_nom(etat, demande, instant)
    else:
        codes = [demande] if par == "cis" else _par_cip13(etat, demande, instant)
        vus = etat.observations(codes) if codes else {}
        trouves = [n for c, n in denominations(etat, codes, instant).items() if c in vus]
    if rang and rang >= len(trouves):
        raise LectureRefusee(Code.SUITE_REFUSEE, "La suite demandée est illisible.")
    nombre = min(rd.limite(limite), len(trouves) - rang)
    avertissements = rd.sur_la_fenetre(etat, entites)
    avertissements += rd.a_un_instant(etat, entites, instant)
    if not trouves:
        avertissements.append(
            rd.avertir(
                CodeAvertissement.RECHERCHE_SANS_RESULTAT,
                "Aucune dénomination ne contient tous ces mots. La recherche ne corrige pas les"
                " fautes : vérifier l'orthographe, ou essayer avec moins de mots."
                if par == "nom"
                else "Ce code n'a été vu dans aucun fichier.",
            )
        )

    def construire(rendus: int, sources: rd.Sources) -> tuple[rd.Brut, str | None]:
        fin = rang + rendus
        donnees = {
            "recherche": demande,
            "par": par,
            "total": len(trouves),
            "medicaments": [
                nom | {"source": sources.facultatif(nom["source"])} for nom in trouves[rang:fin]
            ],
        }
        repere_suivant = curseur.Curseur(texte_instant(instant), fin)
        return donnees, (
            curseur.ecrire("recherche", parametres, repere_suivant) if fin < len(trouves) else None
        )

    return rd.rendre(
        ReponseRecherche,
        rd.Page(construire, nombre, instant, fenetre, avertissements),
        caracteres_max,
    )


def _par_nom(etat: Etat, demande: str, instant: datetime) -> list[rd.Brut]:
    mots = _mots(demande)
    if not mots:
        return []
    return [
        {
            "code_cis": nom.code_cis,
            "denomination": nom.denomination or None,
            "present": nom.present,
            "source": nom.origine,
        }
        for nom in _noms(etat, instant)
        if mots <= nom.mots
    ]


def _par_cip13(etat: Etat, cip13: str, instant: datetime) -> list[str]:
    """Le médicament de cette présentation : le dernier qui l'a portée."""
    lues = etat.lire(
        PRESENTATIONS,
        et(
            egal("code_cip13", cip13),
            inferieur_ou_egal("debut_validite", litteral(instant)),
        ),
        ("code_cis", "debut_validite"),
    ).to_pylist()
    if not lues:
        return []
    return [str(max(lues, key=lambda v: cast(datetime, v["debut_validite"]))["code_cis"])]
