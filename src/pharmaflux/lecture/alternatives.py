"""Les spécialités du même groupe générique, avec leurs présentations et leurs signalements.

L'ordre est celui de la BDPM. Rien ici ne classe, ni ne dit qu'une substitution convient : chaque
réponse le rappelle.
"""

from __future__ import annotations

from typing import Any

import pyarrow as pa

from pharmaflux.gold import vues
from pharmaflux.gold.rendu import en_json
from pharmaflux.lecture import Code, LectureRefusee, curseur
from pharmaflux.lecture import rendu as rd
from pharmaflux.lecture.etat import Etat
from pharmaflux.lecture.medicament import (
    DISPONIBILITE,
    PRESENTATIONS,
    SPECIALITES,
    disponibilite,
    origine_disponibilite,
    prudence,
    reperer,
    situer,
)
from pharmaflux.lecture.modeles import ReponseAlternatives
from pharmaflux.silver.etat import filtre_validite
from pharmaflux.silver.expressions import dans, et
from pharmaflux.silver.schema import texte_instant

GENERIQUES = "bdpm.generiques"
ENTITES_LUES = (DISPONIBILITE, GENERIQUES, PRESENTATIONS, SPECIALITES)
# Ce qui désigne un signalement dans la vue des alternatives, pour en retrouver la provenance.
CLE_DU_SIGNALEMENT = (
    "code_cip13",
    "etat_signalement",
    "lien_ansm",
    "code_statut",
    "date_debut",
    "date_remise_a_disposition",
)


def lire(
    etat: Etat,
    cis: str,
    a: str | None,
    limite: int | None,
    suite: str | None,
    caracteres_max: int | None,
) -> ReponseAlternatives:
    parametres = {"cis": cis, "a": a}
    repere = curseur.lire(suite, "alternatives", parametres) if suite else None
    fenetre = etat.fenetre(ENTITES_LUES)
    instant = etat.instant(repere.instant if repere else a, fenetre, fenetre.fin)
    rang = repere.rang if repere else 0
    avertissements = [
        *rd.sur_la_fenetre(etat, ENTITES_LUES),
        *rd.a_un_instant(etat, ENTITES_LUES, instant),
    ]
    groupes = _valeurs(etat, GENERIQUES, "identifiant_groupe", dans("code_cis", [cis]), instant)
    membres = (
        _valeurs(etat, GENERIQUES, "code_cis", dans("identifiant_groupe", groupes), instant)
        if groupes
        else [cis]
    )
    etats = etat.etats(membres, instant, ENTITES_LUES)
    specialites = {s["code_cis"]: s for s in etats[SPECIALITES].table.to_pylist()}
    present, observation = (True, None) if cis in specialites else situer(etat, cis, instant)

    lignes: list[rd.Brut] = []
    signalements: dict[tuple[object, ...], rd.Brut] = {}
    if groupes:
        vue = disponibilite(etat, etats, membres, instant)
        signalements = {tuple(s[c] for c in CLE_DU_SIGNALEMENT): s for s in vue}
        dispo = pa.Table.from_pylist(vue, vues.SCHEMA_DISPONIBILITE)
        voulus = set(groupes)
        lignes = [
            ligne
            for ligne in vues.alternatives(etats, dispo).to_pylist()
            if ligne["identifiant_groupe"] in voulus
        ]
        avertissements += [rd.PAS_UNE_RECOMMANDATION, *prudence(lignes)]
    if rang and rang >= len(lignes):
        raise LectureRefusee(Code.SUITE_REFUSEE, "La suite demandée est illisible.")
    nombre = min(rd.limite(limite), len(lignes) - rang)
    origines = {
        entite: reperer(etat, etats[entite], champs)
        for entite, champs in (
            (GENERIQUES, ("identifiant_groupe", "code_cis")),
            (SPECIALITES, ("code_cis",)),
            (PRESENTATIONS, ("code_cip13",)),
        )
    }

    def origine(entite: str, *cle: object) -> rd.Provenance | None:
        trouvee = origines[entite].get(cle)
        return None if trouvee is None else trouvee[0]

    def rendre(ligne: dict[str, Any], sources: rd.Sources) -> rd.Brut:
        signalement = (
            None
            if ligne["etat_signalement"] is None
            else signalements[tuple(ligne[c] for c in CLE_DU_SIGNALEMENT)]
        )
        groupe = origine(GENERIQUES, ligne["identifiant_groupe"], ligne["code_cis"])
        assert groupe is not None
        return {nom: en_json(valeur) for nom, valeur in ligne.items()} | {
            "medicament_demande": ligne["code_cis"] == cis,
            "sources": {
                "groupe": sources.numero(groupe),
                "specialite": sources.facultatif(origine(SPECIALITES, ligne["code_cis"])),
                "presentation": sources.facultatif(origine(PRESENTATIONS, ligne["code_cip13"])),
                "disponibilite": sources.facultatif(
                    None
                    if signalement is None
                    else origine_disponibilite(etat, signalement, instant)
                ),
            },
        }

    def construire(rendus: int, sources: rd.Sources) -> tuple[rd.Brut, str | None]:
        fin = rang + rendus
        donnees = {
            "code_cis": cis,
            "denomination": (specialites.get(cis) or {}).get("denomination"),
            "present": present,
            "observation": observation,
            "groupes": groupes,
            "total": len(lignes),
            "alternatives": [rendre(ligne, sources) for ligne in lignes[rang:fin]],
        }
        repere_suivant = curseur.Curseur(texte_instant(instant), fin)
        return donnees, (
            curseur.ecrire("alternatives", parametres, repere_suivant)
            if fin < len(lignes)
            else None
        )

    return rd.rendre(
        ReponseAlternatives,
        rd.Page(construire, nombre, instant, fenetre, avertissements),
        caracteres_max,
    )


def _valeurs(etat: Etat, entite: str, colonne: str, filtre: Any, instant: Any) -> list[str]:
    lues = etat.lire(entite, et(filtre_validite(instant), filtre), (colonne,))
    return sorted({str(v) for v in lues[colonne].to_pylist() if v is not None})
