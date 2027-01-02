"""Ce qui a changé entre deux instants, et l'historique d'un médicament : lus dans le silver.

Une modification ferme une version et en ouvre une autre sous le même identifiant d'événement : le
silver redonne donc les événements, avant et après compris. L'état initial n'est pas un changement :
il se compte à part. Rien n'est filtré ni fusionné : un aller et retour de la source, une
ponctuation retirée, sont des faits du fichier. La réponse les rend lisibles par ses comptes, ses
rapprochements et ses avertissements.

L'intervalle est ouvert à gauche, fermé à droite : reprendre avec l'``instant_des_donnees`` de la
réponse précédente ne saute ni ne répète rien.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime, timedelta
from typing import Any, cast

import pyarrow as pa
import pyarrow.compute as pc
from pyiceberg.expressions import BooleanExpression

from pharmaflux.contrats.normalisation import REGLES_DE_LISIBILITE
from pharmaflux.evenements.schema import ORDRE_TYPES
from pharmaflux.lecture import Code, LectureRefusee, curseur
from pharmaflux.lecture import rendu as rd
from pharmaflux.lecture.etat import AVIS, ENTITES, LIENS_CT, Etat
from pharmaflux.lecture.medicament import DISPONIBILITE, SPECIALITES, situer
from pharmaflux.lecture.modeles import (
    CodeAvertissement,
    ReponseChangements,
    ReponseHistorique,
    TypeChangement,
)
from pharmaflux.silver.expressions import dans, est_nul, et, inferieur_ou_egal, ou, superieur
from pharmaflux.silver.schema import litteral, texte_instant

LISIBILITE = frozenset(regle.value for regle in REGLES_DE_LISIBILITE)
GRAINS = {"jour": 10, "mois": 7, "tout": 0}  # grain → caractères gardés d'une date ISO
CARACTERES_DES_COMPTES = 40_000  # au plus, quand le client ne fixe pas de taille
TAILLE_D_UN_COMPTE = 90  # caractères d'une ligne des comptes, à peu près
SECONDE = timedelta(seconds=1)
COLONNES_EVENEMENT = (
    "id_ouverture",
    "id_fermeture",
    "debut_validite",
    "fin_validite",
    "etat_initial",
)
TYPES = {rang: type_.value for type_, rang in ORDRE_TYPES.items()}
RANGS = {nom: rang for rang, nom in TYPES.items()}
Version = dict[str, Any]


def periode(depuis: datetime, jusqu_a: datetime) -> BooleanExpression:
    """Les versions ouvertes ou fermées dans ``]depuis, jusqu_a]``."""
    a, b = litteral(depuis), litteral(jusqu_a)
    return ou(
        et(superieur("debut_validite", a), inferieur_ou_egal("debut_validite", b)),
        et(superieur("fin_validite", a), inferieur_ou_egal("fin_validite", b)),
    )


def valides_entre(depuis: datetime, jusqu_a: datetime) -> BooleanExpression:
    """Les versions valides à un moment de ``[depuis, jusqu_a]``."""
    return et(
        inferieur_ou_egal("debut_validite", litteral(jusqu_a)),
        ou(est_nul("fin_validite"), superieur("fin_validite", litteral(depuis))),
    )


def lire(
    etat: Etat,
    depuis: str,
    jusqu_a: str | None,
    cis: Sequence[str],
    entites: Sequence[str],
    types: Sequence[TypeChangement],
    limite: int | None,
    suite: str | None,
    caracteres_max: int | None,
) -> ReponseChangements:
    lues = [e for e in ENTITES if not entites or e in entites]
    voulus = sorted({RANGS[t.value] for t in types} or TYPES)
    parametres = {
        "depuis": depuis,
        "jusqu_a": jusqu_a,
        "cis": sorted(cis),
        "entites": lues,
        "types": voulus,
    }
    repere = curseur.lire(suite, "changements", parametres) if suite else None
    fenetre = etat.fenetre(lues)
    bas = etat.instant(depuis, fenetre, fenetre.debut)
    haut = etat.instant(repere.instant if repere else jusqu_a, fenetre, fenetre.fin)
    if haut < bas:
        raise LectureRefusee(
            Code.PARAMETRE_ILLISIBLE, "La période est à l'envers : « jusqu_a » précède « depuis »."
        )
    rang = repere.rang if repere else 0
    avertissements = [
        *rd.sur_la_fenetre(etat, lues),
        *rd.sur_la_periode(etat, lues, bas, haut),
    ]
    filtres = _filtres_par_cis(etat, lues, cis, bas, haut)
    table = _evenements(etat, filtres, voulus, bas, haut)
    if rang and rang >= table.num_rows:
        raise LectureRefusee(Code.SUITE_REFUSEE, "La suite demandée est illisible.")
    nombre = min(rd.limite(limite), table.num_rows - rang)
    details = _detailler(etat, table.slice(rang, nombre).to_pylist(), cis, bas)
    noms = denominations(etat, _cis_cites(details), haut)
    if any(d["entite"] == DISPONIBILITE and d["type"] == "supprimee" for d in details):
        avertissements.append(rd.FIN_DE_PUBLICATION)
    comptes = None
    if not rang:
        place = CARACTERES_DES_COMPTES if caracteres_max is None else caracteres_max // 4
        comptes = _comptes(table, place // TAILLE_D_UN_COMPTE)
        comptes["lignes_du_premier_releve"] = _lignes_initiales(etat, filtres)
        if cis and (inconnus := sorted(set(cis) - etat.observations(cis).keys())):
            avertissements.append(
                rd.avertir(
                    CodeAvertissement.MEDICAMENTS_INCONNUS,
                    f"Jamais vus dans aucun fichier : {', '.join(inconnus)}.",
                )
            )

    def construire(rendus: int, sources: rd.Sources) -> tuple[rd.Brut, str | None]:
        gardes = details[:rendus]
        fin = rang + rendus
        donnees = {
            "depuis": texte_instant(bas),
            "jusqu_a": texte_instant(haut),
            "comptes": comptes,
            "changements": [_rendre(d, sources) for d in gardes],
            "medicaments": [
                noms[c] | {"source": sources.facultatif(noms[c]["source"])}
                for c in _cis_cites(gardes)
                if c in noms
            ],
        }
        repere_suivant = curseur.Curseur(texte_instant(haut), fin)
        return donnees, (
            curseur.ecrire("changements", parametres, repere_suivant)
            if fin < table.num_rows
            else None
        )

    return rd.rendre(
        ReponseChangements,
        rd.Page(construire, nombre, haut, fenetre, avertissements),
        caracteres_max,
    )


def _filtres_par_cis(
    etat: Etat, entites: Sequence[str], cis: Sequence[str], bas: datetime, haut: datetime
) -> dict[str, BooleanExpression | None]:
    """Le filtre de chaque entité pour ces médicaments ; None : toutes ses lignes.

    ``bdpm.liens_ct`` ne porte pas de CIS : ses lignes se trouvent par les dossiers des avis que
    ces médicaments ont eus pendant la période (addendum 1, question 1).
    """
    if not cis:
        return dict.fromkeys(entites)
    filtres: dict[str, BooleanExpression | None] = {
        entite: dans("code_cis", cis) for entite in entites if entite != LIENS_CT
    }
    if LIENS_CT in entites:
        filtres[LIENS_CT] = dans("code_dossier_has", dossiers(etat, cis, bas, haut) or [""])
    return filtres


def dossiers(etat: Etat, cis: Sequence[str], bas: datetime, haut: datetime) -> list[str]:
    """Les dossiers de la HAS que citent les avis de ces médicaments entre deux instants."""
    trouves: set[str] = set()
    for entite in AVIS:
        if entite in etat.tables:
            lues = etat.lire(
                entite, et(dans("code_cis", cis), valides_entre(bas, haut)), ("code_dossier_has",)
            )
            trouves |= {str(d) for d in lues["code_dossier_has"].to_pylist() if d}
    return sorted(trouves)


def _evenements(
    etat: Etat,
    filtres: Mapping[str, BooleanExpression | None],
    voulus: Sequence[int],
    bas: datetime,
    haut: datetime,
) -> pa.Table:
    """Un événement par ligne (instant, entité, type, identifiant), triés, en Arrow.

    Un filtre par médicament choisit les événements dont l'avant **ou** l'après porte un des CIS.
    La clé d'une présentation est son CIP13 : quand elle change de médicament, le filtre ne lit
    qu'une des deux versions, et la modification passerait pour une suppression. Les événements
    trouvés se relisent donc par leur identifiant, des deux côtés (contrôle du palier 1).
    """
    morceaux = []
    dans_la_periode = periode(bas, haut)
    for entite, filtre in filtres.items():
        cle = "code_dossier_has" if entite == LIENS_CT else "code_cis"
        colonnes = (*COLONNES_EVENEMENT, cle)
        versions = etat.lire(
            entite, dans_la_periode if filtre is None else et(dans_la_periode, filtre), colonnes
        )
        choisis = None
        if filtre is not None and cle not in etat.contrats[entite].cle.colonnes:
            choisis = _identifiants(versions, bas, haut)
            versions = etat.lire(
                entite, ou(dans("id_ouverture", choisis), dans("id_fermeture", choisis)), colonnes
            )
        if not versions.num_rows:
            continue
        ouvertes = versions.filter(
            _et(
                _entre(versions["debut_validite"], bas, haut),
                pc.invert(cast(pa.BooleanArray, versions["etat_initial"])),
            )
        )
        fermees = versions.filter(_entre(versions["fin_validite"], bas, haut))
        modifiees = pc.is_in(
            ouvertes["id_ouverture"], value_set=fermees["id_fermeture"].combine_chunks()
        )
        refermees = pc.is_in(
            fermees["id_fermeture"], value_set=ouvertes["id_ouverture"].combine_chunks()
        )
        disparues = fermees.filter(pc.invert(refermees))
        lignes = pa.concat_tables(
            [
                _lignes(entite, ouvertes, "debut_validite", "id_ouverture", cle, modifiees),
                _lignes(entite, disparues, "fin_validite", "id_fermeture", cle, None),
            ]
        )
        if choisis is not None:
            lignes = lignes.filter(pc.is_in(lignes["id"], value_set=pa.array(choisis, pa.string())))
        morceaux.append(lignes)
    if not morceaux:
        return pa.table({nom: pa.array([], type_) for nom, type_ in _SCHEMA.items()})
    table = pa.concat_tables(morceaux)
    if len(voulus) < len(TYPES):
        table = table.filter(pc.is_in(table["rang"], value_set=pa.array(voulus, pa.int8())))
    return table.sort_by([(nom, "ascending") for nom in ("instant", "entite", "cle", "rang", "id")])


def _identifiants(versions: pa.Table, bas: datetime, haut: datetime) -> list[str]:
    """Les événements de la période que ces versions portent, à leur ouverture ou à leur fin."""
    trouves: set[str] = set()
    for instant, identifiant in (
        ("debut_validite", "id_ouverture"),
        ("fin_validite", "id_fermeture"),
    ):
        dedans = versions.filter(_entre(versions[instant], bas, haut))
        trouves |= {str(i) for i in dedans[identifiant].to_pylist()}
    return sorted(trouves)


_SCHEMA: dict[str, pa.DataType] = {
    "instant": pa.timestamp("us", tz="UTC"),
    "entite": pa.string(),
    "cle": pa.string(),
    "rang": pa.int8(),
    "id": pa.string(),
}


def _lignes(
    entite: str, versions: pa.Table, instant: str, identifiant: str, cle: str, modifiees: Any
) -> pa.Table:
    nombre = versions.num_rows
    creee, modifiee = RANGS["creee"], RANGS["modifiee"]
    rangs = (
        pa.array([RANGS["supprimee"]] * nombre, pa.int8())
        if modifiees is None
        else pc.if_else(modifiees, pa.scalar(modifiee, pa.int8()), pa.scalar(creee, pa.int8()))
    )
    return pa.table(
        {
            "instant": versions[instant].cast(_SCHEMA["instant"]),
            "entite": pa.array([entite] * nombre, pa.string()),
            "cle": versions[cle].cast(pa.string()),
            "rang": rangs,
            "id": versions[identifiant].cast(pa.string()),
        }
    )


def _entre(colonne: Any, bas: datetime, haut: datetime) -> pa.BooleanArray:
    a, b = (pa.scalar(i, _SCHEMA["instant"]) for i in (bas, haut))
    masque = _et(pc.greater(colonne, a), pc.less_equal(colonne, b))
    return cast(pa.BooleanArray, pc.fill_null(masque, pa.scalar(False)))


def _et(gauche: Any, droite: Any) -> pa.BooleanArray:
    return cast(pa.BooleanArray, pc.and_(gauche, droite))


# --- les comptes -------------------------------------------------------------------------------


def _comptes(table: pa.Table, lignes_max: int) -> rd.Brut:
    """Les comptes par jour, entité et type ; par mois, puis en tout, si cela prend trop de
    place."""
    jours = pc.strftime(table["instant"], format="%Y-%m-%d") if table.num_rows else pa.array([])
    groupes = pa.table(
        {"jour": jours.cast(pa.string()), "entite": table["entite"], "rang": table["rang"]}
    )
    comptes = (
        groupes.group_by(["jour", "entite", "rang"]).aggregate([([], "count_all")]).to_pylist()
    )
    grain = next((g for g in GRAINS if len(_cumuler(comptes, g)) <= lignes_max), "tout")
    return {
        "total": table.num_rows,
        "grain": grain,
        "par_periode": [
            {"periode": p, "entite": e} | {TYPES[rang]: n for rang, n in enumerate(nombres)}
            for (p, e), nombres in sorted(_cumuler(comptes, grain).items())
        ],
    }


def _cumuler(comptes: Sequence[rd.Brut], grain: str) -> dict[tuple[str, str], list[int]]:
    cumuls: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0] * len(TYPES))
    for compte in comptes:
        cle = (compte["jour"][: GRAINS[grain]] or "tout", compte["entite"])
        cumuls[cle][compte["rang"]] += compte["count_all"]
    return cumuls


def _lignes_initiales(etat: Etat, filtres: Mapping[str, BooleanExpression | None]) -> int:
    """Les lignes de l'état initial, hors de tout changement."""
    total = 0
    for entite, filtre in filtres.items():
        if filtre is None:
            total += etat.ouvertes_au_premier.get(entite, 0)
        else:
            initiaux = etat.lire(entite, filtre, ("etat_initial",))["etat_initial"]
            total += pc.sum(initiaux.cast(pa.int64())).as_py() or 0
    return total


# --- le détail d'une page ----------------------------------------------------------------------


def _detailler(
    etat: Etat, evenements: Sequence[rd.Brut], cis: Sequence[str], bas: datetime
) -> list[rd.Brut]:
    """Les événements d'une page, avec leurs valeurs, leurs sources et ce qui les éclaire."""
    par_entite: dict[str, list[rd.Brut]] = defaultdict(list)
    for evenement in evenements:
        par_entite[evenement["entite"]].append(evenement)
    details: dict[str, rd.Brut] = {}
    for entite, lignes in par_entite.items():
        ids = [e["id"] for e in lignes]
        versions = etat.lire(
            entite, ou(dans("id_ouverture", ids), dans("id_fermeture", ids))
        ).to_pylist()
        ouvertes = {v["id_ouverture"]: v for v in versions}
        fermees = {v["id_fermeture"]: v for v in versions if v["id_fermeture"]}
        for evenement in lignes:
            type_ = TYPES[evenement["rang"]]
            details[evenement["id"]] = _detail(
                etat,
                evenement,
                type_,
                None if type_ == "creee" else fermees[evenement["id"]],
                None if type_ == "supprimee" else ouvertes[evenement["id"]],
            )
        if not etat.contrats[entite].cle.unique:
            _rapprocher(etat, entite, [details[i] for i in ids])
        if entite == DISPONIBILITE:
            _dire_s_il_reste_signale(etat, [details[i] for i in ids])
        if entite == LIENS_CT:
            _lier_aux_medicaments(etat, [details[i] for i in ids], cis, bas)
    return [details[e["id"]] for e in evenements]


def _detail(
    etat: Etat, evenement: rd.Brut, type_: str, avant: Version | None, apres: Version | None
) -> rd.Brut:
    entite = evenement["entite"]
    contrat = etat.contrats[entite]
    version = apres or avant
    assert version is not None
    modifies = [c for c in contrat.noms_colonnes if avant[c] != apres[c]] if avant and apres else []
    return {
        "id": evenement["id"],
        "instant": evenement["instant"],
        "entite": entite,
        "type": type_,
        "code_cis": version.get("code_cis"),
        "codes_cis_lies": None,
        "cle": {c: version[c] for c in contrat.cle.colonnes},
        "avant": valeurs(etat, entite, avant),
        "apres": valeurs(etat, entite, apres),
        "champs_modifies": modifies,
        "rapprochement": None,
        "medicament_encore_signale": None,
        "illisibles": sorted({*illisibles(avant), *illisibles(apres)}),
        "source_avant": _origine(etat, entite, avant),
        "source_apres": _origine(etat, entite, apres),
    }


def _origine(etat: Etat, entite: str, version: Version | None) -> rd.Provenance | None:
    if version is None:
        return None
    return rd.provenance(etat, entite, version["date_source"], version["debut_validite"])


def _rendre(detail: rd.Brut, sources: rd.Sources) -> rd.Brut:
    return detail | {
        "instant": texte_instant(detail["instant"]),
        "source_avant": sources.facultatif(detail["source_avant"]),
        "source_apres": sources.facultatif(detail["source_apres"]),
    }


def valeurs(etat: Etat, entite: str, version: Version | None) -> rd.Brut | None:
    """Les colonnes du contrat, telles que le silver les garde : des chaînes (ADR 0006)."""
    if version is None:
        return None
    return {c: version[c] for c in etat.contrats[entite].noms_colonnes}


def illisibles(version: Version | None) -> list[str]:
    if version is None:
        return []
    return sorted(
        {
            a["colonne"]
            for a in version["anomalies"] or ()
            if a["colonne"] and a["regle"] in LISIBILITE
        }
    )


def _rapprocher(etat: Etat, entite: str, details: Sequence[rd.Brut]) -> None:
    """Une ligne retirée et une ligne ajoutée au même instant, de même clé : rapprochées.

    Les partenaires se cherchent hors de la page aussi.
    """
    colonnes, cle = etat.contrats[entite].noms_colonnes, etat.contrats[entite].cle.colonnes
    instants = [d["instant"] for d in details]
    versions = etat.lire(
        entite,
        et(
            dans("code_cis", sorted({d["code_cis"] for d in details})),
            periode(min(instants) - SECONDE, max(instants)),
        ),
    ).to_pylist()
    groupes: dict[tuple[object, ...], tuple[list[Version], list[Version]]] = defaultdict(
        lambda: ([], [])
    )
    for version in versions:
        valeur = tuple(version[c] for c in cle)
        if version["fin_validite"] is not None:
            groupes[(version["fin_validite"], *valeur)][0].append(version)
        if not version["etat_initial"]:
            groupes[(version["debut_validite"], *valeur)][1].append(version)
    rapprochements: dict[str, rd.Brut] = {}
    for retirees, ajoutees in groupes.values():
        for retiree, ajoutee, champs in paires(retirees, ajoutees, colonnes):
            avant, apres = retiree["id_fermeture"], ajoutee["id_ouverture"]
            rapprochements[avant] = {"id": apres, "champs_differents": champs}
            rapprochements[apres] = {"id": avant, "champs_differents": champs}
    for detail in details:
        detail["rapprochement"] = rapprochements.get(detail["id"])


def paires(
    retirees: Sequence[Version], ajoutees: Sequence[Version], colonnes: Sequence[str]
) -> list[tuple[Version, Version, list[str]]]:
    """Les lignes de même clé qui se répondent sans ambiguïté, et les colonnes qui diffèrent.

    Une contre une, elles se répondent. À plusieurs, seulement celles qui ne diffèrent que d'une
    colonne, et dont aucune autre ligne n'est aussi proche : au-delà, ce serait deviner.
    """

    def differences(a: Version, b: Version) -> list[str]:
        return [c for c in colonnes if a[c] != b[c]]

    if len(retirees) == len(ajoutees) == 1:
        return [(retirees[0], ajoutees[0], differences(retirees[0], ajoutees[0]))]
    proches = [
        (r, a, ecart) for r in retirees for a in ajoutees if len(ecart := differences(r, a)) == 1
    ]
    return [
        (r, a, ecart)
        for r, a, ecart in proches
        if sum(r is autre for autre, _, _ in proches) == 1
        and sum(a is autre for _, autre, _ in proches) == 1
    ]


def _dire_s_il_reste_signale(etat: Etat, details: Sequence[rd.Brut]) -> None:
    """Une ligne de disponibilité retirée : le médicament en garde-t-il une autre à cet instant ?
    L'unité est le médicament (ADR 0003, révision de la mission 11)."""
    retires = [d for d in details if d["type"] == "supprimee"]
    if not retires:
        return
    restantes: dict[str, list[tuple[datetime, datetime | None]]] = defaultdict(list)
    for version in etat.lire(
        DISPONIBILITE,
        dans("code_cis", sorted({d["code_cis"] for d in retires})),
        ("code_cis", "debut_validite", "fin_validite"),
    ).to_pylist():
        restantes[version["code_cis"]].append((version["debut_validite"], version["fin_validite"]))
    for detail in retires:
        instant = detail["instant"]
        detail["medicament_encore_signale"] = any(
            debut <= instant and (fin is None or fin > instant)
            for debut, fin in restantes[detail["code_cis"]]
        )


def _lier_aux_medicaments(
    etat: Etat, details: Sequence[rd.Brut], cis: Sequence[str], bas: datetime
) -> None:
    """Les médicaments dont un avis porte le dossier de ces liens ; ceux du filtre s'il y en a."""
    haut = max(d["instant"] for d in details)
    lies: dict[str, set[str]] = defaultdict(set)
    for entite in AVIS:
        if entite not in etat.tables:
            continue
        filtre = et(
            dans("code_dossier_has", sorted({d["cle"]["code_dossier_has"] for d in details})),
            valides_entre(bas, haut),
        )
        lues = etat.lire(entite, filtre, ("code_cis", "code_dossier_has"))
        for code, dossier in zip(
            lues["code_cis"].to_pylist(), lues["code_dossier_has"].to_pylist(), strict=True
        ):
            if code and dossier and (not cis or code in cis):
                lies[dossier].add(code)
    for detail in details:
        detail["codes_cis_lies"] = sorted(lies[detail["cle"]["code_dossier_has"]])


def _cis_cites(details: Iterable[rd.Brut]) -> list[str]:
    """Les médicaments qu'une page cite : avant, après, et par les dossiers des liens."""
    cites: set[str] = set()
    for detail in details:
        cites.update(detail["codes_cis_lies"] or ())
        for etat in (detail["avant"], detail["apres"]):
            if etat and etat.get("code_cis"):
                cites.add(etat["code_cis"])
    return sorted(cites)


def denominations(etat: Etat, cis: Sequence[str], a: datetime) -> dict[str, rd.Brut]:
    """Le nom de chaque médicament à ``a``, ou son dernier nom connu s'il a quitté le fichier."""
    noms: dict[str, rd.Brut] = {
        c: {"code_cis": c, "denomination": None, "present": False, "source": None} for c in cis
    }
    if not cis or SPECIALITES not in etat.tables:
        return noms
    versions = etat.lire(
        SPECIALITES,
        et(dans("code_cis", cis), inferieur_ou_egal("debut_validite", litteral(a))),
        ("code_cis", "denomination", "debut_validite", "fin_validite", "date_source"),
    ).to_pylist()
    for version in sorted(versions, key=lambda v: cast(datetime, v["debut_validite"])):
        fin = version["fin_validite"]
        noms[version["code_cis"]] = {
            "code_cis": version["code_cis"],
            "denomination": version["denomination"] or None,
            "present": fin is None or fin > a,
            "source": _origine(etat, SPECIALITES, version),
        }
    return noms


# --- l'historique d'un médicament --------------------------------------------------------------


def historique(
    etat: Etat,
    cis: str,
    depuis: str | None,
    jusqu_a: str | None,
    entites: Sequence[str],
    limite: int | None,
    suite: str | None,
    caracteres_max: int | None,
) -> ReponseHistorique:
    lues = [e for e in ENTITES if not entites or e in entites]
    parametres = {"cis": cis, "depuis": depuis, "jusqu_a": jusqu_a, "entites": lues}
    repere = curseur.lire(suite, "historique", parametres) if suite else None
    fenetre = etat.fenetre(lues)
    # L'instant figé par la suite est celui où les dates de fin sont connues, pas ``jusqu_a``.
    connu = etat.instant(repere.instant if repere else None, fenetre, fenetre.fin)
    bas = etat.instant(depuis, fenetre, fenetre.debut)
    haut = etat.instant(jusqu_a, fenetre, connu)
    if haut < bas:
        raise LectureRefusee(
            Code.PARAMETRE_ILLISIBLE, "La période est à l'envers : « jusqu_a » précède « depuis »."
        )
    rang = repere.rang if repere else 0
    vue = etat.observations([cis]).get(cis)
    if vue is None:
        situer(etat, cis, connu)  # lève le refus « inconnu »
        raise AssertionError("un médicament jamais vu est refusé")
    versions = _versions(etat, cis, lues, bas, haut)
    if rang and rang >= len(versions):
        raise LectureRefusee(Code.SUITE_REFUSEE, "La suite demandée est illisible.")
    nombre = min(rd.limite(limite), len(versions) - rang)
    page = versions[rang : rang + nombre]
    nom = denominations(etat, [cis], connu)[cis]
    avertissements = [
        *rd.sur_la_fenetre(etat, lues),
        *rd.sur_la_periode(etat, lues, bas, haut),
    ]
    if any(e == DISPONIBILITE and _fin(v, connu) for e, v in page):
        avertissements.append(rd.FIN_DE_PUBLICATION)

    def construire(rendus: int, sources: rd.Sources) -> tuple[rd.Brut, str | None]:
        fin = rang + rendus
        donnees = {
            "code_cis": cis,
            "denomination": nom["denomination"],
            "depuis": texte_instant(bas),
            "jusqu_a": texte_instant(haut),
            "observation": {
                "premiere": texte_instant(vue[0]),
                "derniere": None if vue[1] is None else texte_instant(vue[1]),
            },
            "total": len(versions),
            "versions": [
                {
                    "entite": entite,
                    "cle": {c: v[c] for c in etat.contrats[entite].cle.colonnes},
                    "debut": texte_instant(v["debut_validite"]),
                    "fin": None if (f := _fin(v, connu)) is None else texte_instant(f),
                    "valeurs": valeurs(etat, entite, v),
                    "illisibles": illisibles(v),
                    "source": sources.facultatif(_origine(etat, entite, v)),
                }
                for entite, v in page[:rendus]
            ],
        }
        repere_suivant = curseur.Curseur(texte_instant(connu), fin)
        return donnees, (
            curseur.ecrire("historique", parametres, repere_suivant)
            if fin < len(versions)
            else None
        )

    return rd.rendre(
        ReponseHistorique,
        rd.Page(construire, nombre, connu, fenetre, avertissements),
        caracteres_max,
    )


def _fin(version: Version, connu: datetime) -> datetime | None:
    """La fin d'une version, si elle est connue à cet instant : rien d'appris après ne sort."""
    fin = cast("datetime | None", version["fin_validite"])
    return None if fin is None or fin > connu else fin


def _versions(
    etat: Etat, cis: str, entites: Sequence[str], bas: datetime, haut: datetime
) -> list[tuple[str, Version]]:
    versions = []
    for entite in entites:
        filtre = (
            dans("code_dossier_has", dossiers(etat, [cis], bas, haut) or [""])
            if entite == LIENS_CT
            else dans("code_cis", [cis])
        )
        cle = etat.contrats[entite].cle.colonnes
        lues = etat.lire(entite, et(filtre, valides_entre(bas, haut))).to_pylist()
        lues.sort(
            key=lambda v, c=cle: (  # type: ignore[misc]
                [v[nom] or "" for nom in c],
                v["debut_validite"],
                v["identite"],
            )
        )
        versions += [(entite, version) for version in lues]
    return versions
