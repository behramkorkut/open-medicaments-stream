"""La fiche d'un médicament, aujourd'hui ou à un instant passé : une seule lecture.

Les sections viennent des vues du gold (ADR 0010), calculées sur les seules lignes du médicament.
Cette couche y ajoute ce que le gold ne garde pas : la source de **chaque ligne**, et ses colonnes
illisibles. Un test compare les fiches à celles du gold entier.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from pharmaflux.gold import COLONNES_ILLISIBLES, vues
from pharmaflux.gold.rendu import en_json
from pharmaflux.gold.typage import EntiteTypee
from pharmaflux.index import pages_has
from pharmaflux.lecture import LIMITE_MAX, Code, LectureRefusee, curseur
from pharmaflux.lecture import rendu as rd
from pharmaflux.lecture.etat import LIENS_CT, Etat
from pharmaflux.lecture.modeles import CodeAvertissement, ReponseFiche, Section
from pharmaflux.silver.expressions import dans, et, inferieur_ou_egal
from pharmaflux.silver.schema import litteral, texte_instant

SPECIALITES, DISPONIBILITE = "bdpm.specialites", "bdpm.disponibilite"
PRESENTATIONS = "bdpm.presentations"
# Section de la fiche → (entité, champs de sa ligne dans la vue du gold).
LIGNES: dict[Section, tuple[str, tuple[str, ...]]] = {
    Section.IDENTITE: (SPECIALITES, vues.COLONNES_SPECIALITE),
    Section.PRESENTATIONS: (PRESENTATIONS, vues.CHAMPS_PRESENTATION),
    Section.COMPOSITION: ("bdpm.compositions", vues.CHAMPS_COMPOSITION),
    Section.GROUPES_GENERIQUES: ("bdpm.generiques", vues.CHAMPS_GROUPE),
    Section.CONDITIONS_PRESCRIPTION: ("bdpm.conditions_prescription", ("condition",)),
    Section.AVIS_SMR: ("bdpm.smr", (*vues.CHAMPS_AVIS, "valeur_smr", "libelle_smr")),
    Section.AVIS_ASMR: ("bdpm.asmr", (*vues.CHAMPS_AVIS, "valeur_asmr", "libelle_asmr")),
    Section.INFOS_IMPORTANTES: ("bdpm.infos_importantes", vues.CHAMPS_INFO),
}
SECTIONS_D_UNE_LIGNE = frozenset({Section.IDENTITE, Section.MITM})
CHAMPS_DISPONIBILITE = (
    "code_cip13",
    "libelle_presentation",
    "etat_signalement",
    "code_statut",
    "libelle_statut",
    "date_debut",
    "date_mise_a_jour",
    "date_remise_a_disposition",
    "lien_ansm",
    "portee",
    "debut_a_venir",
    "fin_publication",
    "presentation_connue",
    "occurrences",
)

type Element = tuple[Section, rd.Brut, rd.Provenance]


def entites_lues(sections: Sequence[Section]) -> list[str]:
    """Les entités que demandent ces sections ; les spécialités toujours (nom, référentiel)."""
    lues = {SPECIALITES}
    for section in sections:
        if section is Section.DISPONIBILITE:
            lues |= {DISPONIBILITE, PRESENTATIONS}
        elif section is Section.MITM:
            lues.add("bdpm.mitm")
        else:
            lues.add(LIGNES[section][0])
            if section in (Section.AVIS_SMR, Section.AVIS_ASMR):
                lues.add(LIENS_CT)
    return sorted(lues)


def lire(
    etat: Etat,
    cis: str,
    a: str | None,
    sections: Sequence[Section],
    limite: int | None,
    suite: str | None,
    caracteres_max: int | None,
) -> ReponseFiche:
    demandees = [s for s in Section if not sections or s in sections]
    parametres = {"cis": cis, "a": a, "sections": [s.value for s in demandees]}
    repere = curseur.lire(suite, "medicament", parametres) if suite else None
    entites = entites_lues(demandees)
    fenetre = etat.fenetre(entites)
    instant = etat.instant(repere.instant if repere else a, fenetre, fenetre.fin)
    rang = repere.rang if repere else 0
    avertissements = [
        *rd.sur_la_fenetre(etat, entites),
        *rd.a_un_instant(etat, entites, instant),
    ]
    etats = etat.etats([cis], instant, entites)
    if not any(etats[e].table.num_rows for e in vues.ENTITES_FICHE):
        present, observation = situer(etat, cis, instant)
        fiche = _vide(cis, present, observation, demandees if present else ())
        return rd.rendre(
            ReponseFiche,
            rd.Page(lambda _n, _s: (fiche, None), 0, instant, fenetre, avertissements),
            caracteres_max,
        )

    ligne = vues.fiche(etats, instant).to_pylist()[0]
    elements = _elements(etat, etats, ligne, cis, instant, demandees, avertissements)
    if rang and rang >= len(elements):
        raise LectureRefusee(Code.SUITE_REFUSEE, "La suite demandée est illisible.")
    nombre = min(rd.limite(limite, LIMITE_MAX), len(elements) - rang)
    fiche = _vide(cis, True, None, ()) | {
        "denomination": ligne["denomination"],
        "dans_referentiel": bool(ligne["dans_referentiel"]),
    }

    def construire(rendus: int, sources: rd.Sources) -> tuple[rd.Brut, str | None]:
        donnees = dict(fiche)
        fin = rang + rendus
        if not rang:  # les sections sans ligne se disent vides une fois, à la première page
            pleines = {section for section, _, _ in elements}
            for section in demandees:
                if section not in pleines and section not in SECTIONS_D_UNE_LIGNE:
                    donnees[section.value] = []
        for section, contenu, provenance in elements[rang:fin]:
            rendue = _numeroter(contenu, sources) | {"source": sources.numero(provenance)}
            if section in SECTIONS_D_UNE_LIGNE:
                donnees[section.value] = rendue
            else:
                donnees[section.value] = [*(donnees[section.value] or []), rendue]
        restantes = {section for section, _, _ in elements[fin:]}
        donnees["sections_restantes"] = [s.value for s in demandees if s in restantes]
        reste = fin < len(elements)
        repere_suivant = curseur.Curseur(texte_instant(instant), fin)
        return donnees, (
            curseur.ecrire("medicament", parametres, repere_suivant) if reste else None
        )

    return rd.rendre(
        ReponseFiche,
        rd.Page(construire, nombre, instant, fenetre, avertissements),
        caracteres_max,
    )


def situer(etat: Etat, cis: str, a: datetime) -> tuple[bool, rd.Brut | None]:
    """Un CIS sans ligne dans ce qui a été lu : cité ailleurs, absent à ``a``, ou jamais vu."""
    vue = etat.observations([cis]).get(cis)
    if vue is None:
        debut = min((d for e in etat.tables if (d := etat.premier_instant(e))), default=a)
        raise LectureRefusee(
            Code.MEDICAMENT_INCONNU,
            f"Le code CIS {cis} n'a été vu dans aucun fichier depuis le {texte_instant(debut)}.",
            {"code_cis": cis},
        )
    premiere, derniere, periodes = vue
    if any(debut <= a and (fin is None or fin > a) for debut, fin in periodes):
        return True, None
    return False, {
        "premiere": texte_instant(premiere),
        "derniere": None if derniere is None else texte_instant(derniere),
    }


def _vide(
    cis: str, present: bool, observation: rd.Brut | None, demandees: Sequence[Section]
) -> rd.Brut:
    """Une fiche sans ligne ; les sections demandées y sont vides, les autres nulles."""
    return {
        "code_cis": cis,
        "denomination": None,
        "present": present,
        "dans_referentiel": False,
        "observation": observation,
        **{
            s.value: [] if s in demandees and s not in SECTIONS_D_UNE_LIGNE else None
            for s in Section
        },
        "sections_restantes": [],
    }


def _numeroter(contenu: rd.Brut, sources: rd.Sources) -> rd.Brut:
    """Une ligne dont les liens portent leur propre provenance, numérotée."""
    if "liens" not in contenu:
        return contenu
    liens = []
    for lien in contenu["liens"]:
        page = lien["page"]
        liens.append(
            {
                "url": lien["url"],
                "page": None
                if page is None
                else page["contenu"] | {"source": sources.numero(page["provenance"])},
                "source": sources.numero(lien["provenance"]),
            }
        )
    return contenu | {"liens": liens}


# --- les lignes et leur source -----------------------------------------------------------------


def _cle(valeur: object) -> object:
    return tuple(valeur) if isinstance(valeur, list) else valeur


def reperer(
    etat: Etat, typee: EntiteTypee, champs: Sequence[str]
) -> dict[tuple[object, ...], tuple[rd.Provenance, list[str]]]:
    """Pour chaque valeur des ``champs``, la provenance et les colonnes illisibles de sa ligne.

    Plusieurs lignes du fichier peuvent porter les mêmes champs : la provenance est la plus
    récente, comme dans les vues du gold, et les colonnes illisibles s'additionnent.
    """
    trouves: dict[tuple[object, ...], tuple[str, datetime, set[str]]] = {}
    for ligne in typee.table.to_pylist():
        cle = tuple(_cle(ligne[c]) for c in champs)
        date, debut = ligne["date_source"] or "", ligne["debut_validite"]
        illisibles = set(ligne[COLONNES_ILLISIBLES] or ()) & set(champs)
        if cle in trouves:
            ancienne = trouves[cle]
            trouves[cle] = (
                max(date, ancienne[0]),
                max(debut, ancienne[1]),
                illisibles | ancienne[2],
            )
        else:
            trouves[cle] = (date, debut, illisibles)
    return {
        cle: (rd.provenance(etat, typee.entite, date, debut), sorted(illisibles))
        for cle, (date, debut, illisibles) in trouves.items()
    }


def _elements(
    etat: Etat,
    etats: Mapping[str, EntiteTypee],
    fiche: Mapping[str, Any],
    cis: str,
    instant: datetime,
    demandees: Sequence[Section],
    avertissements: list[rd.Brut],
) -> list[Element]:
    """Les lignes de la fiche, section par section, chacune avec sa provenance."""
    pages = None
    if Section.AVIS_SMR in demandees or Section.AVIS_ASMR in demandees:
        pages = _Pages.lire(etat, etats, instant, avertissements)
    elements: list[Element] = []
    for section in demandees:
        if section is Section.DISPONIBILITE:
            elements += _disponibilite(etat, etats, cis, instant, avertissements)
            continue
        if section is Section.MITM:
            if fiche["mitm"]:
                ((origine, illisibles),) = reperer(
                    etat, etats["bdpm.mitm"], ("code_cis", "code_atc", "date_publication")
                ).values()
                elements.append(
                    (
                        section,
                        {
                            "code_atc": fiche["code_atc"],
                            "date_publication_mitm": en_json(fiche["date_publication_mitm"]),
                            "illisibles": illisibles,
                        },
                        origine,
                    )
                )
            continue
        entite, champs = LIGNES[section]
        origines = reperer(etat, etats[entite], champs)
        if section is Section.IDENTITE:
            lignes = [fiche] if fiche["dans_referentiel"] else []
        elif section is Section.CONDITIONS_PRESCRIPTION:
            lignes = [{"condition": c} for c in fiche[section.value] or ()]
        else:
            lignes = fiche[section.value] or []
        for ligne in lignes:
            origine, illisibles = origines[tuple(_cle(ligne[c]) for c in champs)]
            contenu: rd.Brut = {c: en_json(ligne[c]) for c in champs}
            contenu["illisibles"] = illisibles
            if pages is not None and section in (Section.AVIS_SMR, Section.AVIS_ASMR):
                contenu["occurrences"] = ligne["occurrences"]
                contenu["liens"] = pages.liens(ligne["code_dossier_has"], ligne["liens_avis"])
            elements.append((section, contenu, origine))
    return elements


def _disponibilite(
    etat: Etat,
    etats: Mapping[str, EntiteTypee],
    cis: str,
    instant: datetime,
    avertissements: list[rd.Brut],
) -> list[Element]:
    vue = disponibilite(etat, etats, [cis], instant)
    avertissements += prudence(vue)
    return [
        (
            Section.DISPONIBILITE,
            {c: en_json(ligne[c]) for c in CHAMPS_DISPONIBILITE}
            | {"illisibles": ligne[COLONNES_ILLISIBLES] or []},
            origine_disponibilite(etat, ligne, instant),
        )
        for ligne in vue
    ]


def disponibilite(
    etat: Etat, etats: Mapping[str, EntiteTypee], cis: Sequence[str], instant: datetime
) -> list[rd.Brut]:
    """La disponibilité courante de ces médicaments, par la vue du gold (sa priorité, ses mots)."""
    brutes = etat.lire(
        DISPONIBILITE,
        et(inferieur_ou_egal("fin_validite", litteral(instant)), dans("code_cis", cis)),
    )
    fins = [fin for fin in brutes["fin_validite"].to_pylist() if fin is not None]
    fermees = vues.Fermees(etat.types(DISPONIBILITE, brutes).table, fins)
    lignes: list[rd.Brut] = vues.disponibilite(etats, fermees, instant).to_pylist()
    return lignes


def prudence(lignes: Sequence[Mapping[str, Any]]) -> list[rd.Brut]:
    """Les mises en garde qu'appellent ces états : une seule fois chacune."""
    presents = {ligne["etat_signalement"] for ligne in lignes}
    return [
        *([rd.AUCUN_SIGNALEMENT] if vues.AUCUN in presents else []),
        *([rd.FIN_DE_PUBLICATION] if vues.FIN_DE_PUBLICATION in presents else []),
    ]


def origine_disponibilite(etat: Etat, ligne: Mapping[str, Any], instant: datetime) -> rd.Provenance:
    if ligne["etat_signalement"] == vues.AUCUN:
        return rd.absence(etat, DISPONIBILITE, instant)
    return rd.provenance(etat, DISPONIBILITE, ligne["date_source"], ligne["connu_depuis"])


class _Pages:
    """Les pages d'avis que cite la fiche : la dernière archivée, et le lien qui y mène."""

    def __init__(
        self,
        pages: Mapping[str, pages_has.PageIndexee],
        origines: Mapping[tuple[object, ...], tuple[rd.Provenance, list[str]]],
    ) -> None:
        self.pages = pages
        self.origines = origines

    @classmethod
    def lire(
        cls,
        etat: Etat,
        etats: Mapping[str, EntiteTypee],
        instant: datetime,
        avertissements: list[rd.Brut],
    ) -> _Pages:
        table = etats[LIENS_CT].table
        dossiers: dict[str, set[str]] = {}
        for dossier, url in zip(
            table["code_dossier_has"].to_pylist(), table["lien_avis"].to_pylist(), strict=True
        ):
            if dossier is not None and url is not None:
                dossiers.setdefault(url, set()).add(dossier)
        pages: dict[str, pages_has.PageIndexee] = {}
        if dossiers:
            try:
                pages = pages_has.lire(etat.emplacements.racine, dossiers).pages
            except (pages_has.PositionRefusee, OSError, ValueError):
                avertissements.append(
                    rd.avertir(
                        CodeAvertissement.PAGES_HAS_ILLISIBLES,
                        "Les pages d'avis archivées sont illisibles : seuls leurs liens sont"
                        " rendus.",
                        [rd.ENTITE_HAS],
                    )
                )
        lues = {u: p for u, p in pages.items() if p.extrait is not None and p.rejet is None}
        if any(p.collectee_le > texte_instant(instant) for p in lues.values()):
            avertissements.append(
                rd.avertir(
                    CodeAvertissement.PAGE_HAS_POSTERIEURE,
                    "Une page d'avis de la HAS au moins a été collectée après l'instant des"
                    " données : son titre et ses dates sont ceux du jour de sa collecte.",
                    [rd.ENTITE_HAS],
                )
            )
        return cls(lues, reperer(etat, etats[LIENS_CT], ("code_dossier_has", "lien_avis")))

    def liens(self, dossier: str | None, urls: Sequence[str] | None) -> list[rd.Brut]:
        liens = []
        for url in urls or ():
            page = self.pages.get(url)
            rendue = None
            if page is not None and page.extrait is not None:
                extrait = page.extrait
                rendue = {
                    "contenu": {
                        "titre": extrait.titre,
                        "date_avis": extrait.date_avis.isoformat(),
                        "mise_en_ligne": extrait.mis_en_ligne.isoformat(),
                        "mise_a_jour": (
                            None if extrait.mis_a_jour is None else extrait.mis_a_jour.isoformat()
                        ),
                        "collectee_le": page.collectee_le,
                    },
                    "provenance": rd.Provenance(
                        rd.ENTITE_HAS,
                        rd.FICHIER_HAS,
                        extrait.date_avis.isoformat(),
                        page.collectee_le,
                    ),
                }
            liens.append(
                {"url": url, "page": rendue, "provenance": self.origines[(dossier, url)][0]}
            )
        return liens
