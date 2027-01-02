"""Mission 12, palier 1 : les six lectures, sur le silver du jeu de démo (``demo_silver``).

Ce que la couche promet, lecture par lecture : les valeurs du gold, les événements de la chaîne,
une source datée sur chaque ligne, un instant et une fenêtre sur chaque réponse, des refus clairs,
des réponses bornées, et aucune écriture. Aucun réseau, aucun service.
"""

from __future__ import annotations

import hashlib
import json
import random
import shutil
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pyarrow.compute as pc
import pytest

from pharmaflux.contrats.chargeur import charger_tous
from pharmaflux.demo.jeu import JEU_PAR_DEFAUT
from pharmaflux.evenements import rejeu
from pharmaflux.gold import vues
from pharmaflux.gold.rendu import en_json
from pharmaflux.gold.typage import etat_type
from pharmaflux.lecture import LIMITE_MAX, Code, LectureRefusee, curseur
from pharmaflux.lecture import rendu as rd
from pharmaflux.lecture.changements import paires
from pharmaflux.lecture.etat import ENTITES, Emplacements
from pharmaflux.lecture.lecteur import Lecteur
from pharmaflux.lecture.medicament import CHAMPS_DISPONIBILITE, LIGNES
from pharmaflux.lecture.modeles import CodeAvertissement, Enveloppe, Section
from pharmaflux.silver.entrepot import Entrepot
from pharmaflux.silver.etat import lire_instant

LARIAM = "65999556"
KALYDECO = "67851912"  # une page d'avis de la HAS dans le jeu
DEBUT, FIN = "2026-10-24T19:42:06Z", "2026-10-27T15:17:31Z"
# Choisis en plus du hasard (addendum 1, palier 1).
SIGNALE, HORS_REFERENTIEL = LARIAM, "sans_specialite"
SANS_PRESENTATION, GROS_GROUPE = "sans_presentation", "gros_groupe"


@pytest.fixture(scope="module")
def emplacements(demo_silver: tuple[Path, Path]) -> Emplacements:
    sortie, lakehouse = demo_silver
    return Emplacements(JEU_PAR_DEFAUT, sortie, lakehouse)


@pytest.fixture(scope="module")
def lecteur(emplacements: Emplacements) -> Lecteur:
    return Lecteur(emplacements, sonde_index=lambda: None)


@pytest.fixture(scope="module")
def gold(emplacements: Emplacements) -> tuple[vues.Vues, dict[str, Any]]:
    """Le gold entier au même instant : la référence des fiches et des alternatives."""
    entrepot, contrats = Entrepot.ouvrir(emplacements.entrepot), charger_tous()
    instant = lire_instant(FIN)
    etats = {e: etat_type(entrepot, contrats[e], instant) for e in ENTITES}
    return vues.vues(entrepot, contrats, etats, instant), etats


@pytest.fixture(scope="module")
def choisis(gold: tuple[vues.Vues, dict[str, Any]]) -> dict[str, str]:
    """Les cas que le hasard pourrait manquer."""
    entieres, etats = gold
    fiches = entieres.fiche.select(["code_cis", "dans_referentiel", "presentations"]).to_pylist()
    membres = (
        etats["bdpm.generiques"]
        .table.group_by("identifiant_groupe")
        .aggregate([("code_cis", "count")])
    )
    gros = membres.sort_by([("code_cis_count", "descending")])["identifiant_groupe"][0]
    groupe = etats["bdpm.generiques"].table.filter(
        pc.equal(etats["bdpm.generiques"].table["identifiant_groupe"], gros)
    )
    return {
        SIGNALE: LARIAM,
        HORS_REFERENTIEL: next(f["code_cis"] for f in fiches if not f["dans_referentiel"]),
        SANS_PRESENTATION: next(
            f["code_cis"] for f in fiches if f["dans_referentiel"] and not f["presentations"]
        ),
        GROS_GROUPE: groupe["code_cis"][0].as_py(),
    }


def _sans(ligne: dict[str, Any], *noms: str) -> dict[str, Any]:
    return {c: v for c, v in ligne.items() if c not in noms}


# --- les valeurs : celles du gold, celles des événements ---------------------------------------


def test_les_fiches_sont_celles_du_gold_entier(
    lecteur: Lecteur, gold: tuple[vues.Vues, dict[str, Any]], choisis: dict[str, str]
) -> None:
    """Trente CIS au hasard et les cas choisis : chaque champ de chaque section."""
    entieres, _ = gold
    connus = entieres.fiche["code_cis"].to_pylist()
    for cis in [*choisis.values(), KALYDECO, *random.Random(12).sample(connus, 30)]:
        reference = en_json(
            entieres.fiche.filter(pc.equal(entieres.fiche["code_cis"], cis)).to_pylist()[0]
        )
        assert isinstance(reference, dict)
        fiche = lecteur.medicament(cis).donnees.model_dump(mode="json")
        assert fiche["present"] and fiche["dans_referentiel"] == reference["dans_referentiel"]
        assert (fiche["mitm"] is not None) == reference["mitm"]
        if fiche["mitm"]:
            for champ in ("code_atc", "date_publication_mitm"):
                assert fiche["mitm"][champ] == reference[champ]
        if reference["dans_referentiel"]:
            for champ in vues.COLONNES_SPECIALITE:
                assert fiche["identite"][champ] == reference[champ], (cis, champ)
        else:
            assert fiche["identite"] is None
        for section, (_, champs) in LIGNES.items():
            if section is Section.IDENTITE:
                continue
            attendues = reference[section.value] or []
            if section is Section.CONDITIONS_PRESCRIPTION:
                attendues = [{"condition": c} for c in attendues]
            rendues = fiche[section.value]
            assert [[r[c] for c in champs] for r in rendues] == [
                [a[c] for c in champs] for a in attendues
            ], (cis, section)
            if section in (Section.AVIS_SMR, Section.AVIS_ASMR):
                assert [[lien["url"] for lien in r["liens"]] for r in rendues] == [
                    a["liens_avis"] or [] for a in attendues
                ]
                assert [r["occurrences"] for r in rendues] == [a["occurrences"] for a in attendues]
        vue = entieres.disponibilite
        attendues = en_json(vue.filter(pc.equal(vue["code_cis"], cis)).to_pylist())
        assert isinstance(attendues, list)
        assert [_sans(r, "illisibles", "source") for r in fiche["disponibilite"]] == [
            {c: a[c] for c in CHAMPS_DISPONIBILITE} for a in attendues
        ]


def test_les_alternatives_sont_celles_du_gold_entier(
    lecteur: Lecteur, gold: tuple[vues.Vues, dict[str, Any]], choisis: dict[str, str]
) -> None:
    entieres, etats = gold
    avec_groupe = etats["bdpm.generiques"].table["code_cis"].to_pylist()
    for cis in [choisis[GROS_GROUPE], *random.Random(12).sample(avec_groupe, 6)]:
        premiere = lecteur.alternatives(cis, limite=LIMITE_MAX)
        lignes = list(premiere.donnees.alternatives)
        suite = premiere.suite
        while suite:
            page = lecteur.alternatives(cis, limite=LIMITE_MAX, suite=suite)
            lignes += page.donnees.alternatives
            suite = page.suite
        vue = entieres.alternatives
        attendues = en_json(
            [x for x in vue.to_pylist() if x["identifiant_groupe"] in premiere.donnees.groupes]
        )
        rendues = [
            _sans(a.model_dump(mode="json"), "sources", "medicament_demande") for a in lignes
        ]
        assert rendues == attendues, cis
        assert premiere.donnees.total == len(lignes)
        assert {a.code_cis for a in lignes if a.medicament_demande} == {cis}
        assert CodeAvertissement.PAS_UNE_RECOMMANDATION in {a.code for a in premiere.avertissements}


def test_les_changements_sont_ceux_des_fichiers_d_evenements(
    lecteur: Lecteur, emplacements: Emplacements
) -> None:
    """Mêmes identifiants, mêmes types, mêmes valeurs, mêmes champs ; l'état initial à part."""
    evenements = {
        e.id: e for entite in ENTITES for e in rejeu.lire_evenements(emplacements.sortie, entite)
    }
    changes = {i: e for i, e in evenements.items() if not e.etat_initial}
    lu = lecteur.changements(DEBUT, limite=LIMITE_MAX)
    assert lu.suite is None
    rendus = {c.id: c for c in lu.donnees.changements}
    assert rendus.keys() == changes.keys()
    for identifiant, rendu in rendus.items():
        evenement = changes[identifiant]
        assert (rendu.type.value, rendu.entite) == (evenement.type.value, evenement.entite)
        assert rendu.instant == evenement.date_observation
        assert (rendu.avant, rendu.apres) == (evenement.avant, evenement.apres)
        assert rendu.champs_modifies == list(evenement.champs_modifies)
        assert rendu.cle == evenement.cle
    comptes = lu.donnees.comptes
    assert comptes is not None
    assert comptes.total == len(changes) == 10
    assert sum(c.creee + c.modifiee + c.supprimee for c in comptes.par_periode) == 10
    assert comptes.lignes_du_premier_releve == len(evenements) - len(changes) == 164_096


# --- l'enveloppe -------------------------------------------------------------------------------


def _lectures(lecteur: Lecteur) -> Iterator[tuple[str, Callable[..., Enveloppe]]]:
    yield "fiche", lambda **k: lecteur.medicament(LARIAM, **k)
    yield "fiche_has", lambda **k: lecteur.medicament(KALYDECO, **k)
    yield "historique", lambda **k: lecteur.historique(KALYDECO, **k)
    yield "changements", lambda **k: lecteur.changements(DEBUT, **k)
    yield "alternatives", lambda **k: lecteur.alternatives("60044784", **k)
    yield "recherche", lambda **k: lecteur.rechercher("amoxicilline", **k)


def _sources_citees(valeur: Any, cle: str = "") -> Iterator[int]:
    """Les numéros de source que les données citent, où qu'ils soient."""
    if isinstance(valeur, dict):
        for nom, v in valeur.items():
            yield from _sources_citees(v, cle if cle == "sources" else nom)
    elif isinstance(valeur, list):
        for v in valeur:
            yield from _sources_citees(v, cle)
    elif isinstance(valeur, int) and (cle.startswith("source")):
        yield valeur


def test_chaque_reponse_porte_son_instant_sa_fenetre_et_ses_sources(lecteur: Lecteur) -> None:
    for nom, lire in _lectures(lecteur):
        brut = lire().model_dump(mode="json")
        assert brut["fenetre"]["fin"] == brut["instant_des_donnees"] == FIN, nom
        assert DEBUT[:13] == brut["fenetre"]["debut"][:13]
        numeros = {s["numero"] for s in brut["sources"]}
        assert set(_sources_citees(brut["donnees"])) == numeros != set(), nom
        for source in brut["sources"]:
            assert source["fichier"], nom
            if (
                source["entite"].startswith("bdpm.")
                and source["entite"] != "bdpm.infos_importantes"
            ):
                assert source["date_source"], nom


def test_chaque_ligne_d_une_fiche_porte_la_source_de_son_fichier(lecteur: Lecteur) -> None:
    """La date de la source et l'observation viennent de la ligne, pas du fichier entier."""
    lu = lecteur.medicament(KALYDECO)
    sources = {s.numero: s for s in lu.sources}
    fiche = lu.donnees
    assert fiche.identite is not None and fiche.presentations and fiche.avis_smr
    assert sources[fiche.identite.source].fichier == "CIS_bdpm.txt"
    assert sources[fiche.presentations[0].source].fichier == "CIS_CIP_bdpm.txt"
    assert sources[fiche.avis_smr[0].source].fichier == "CIS_HAS_SMR_bdpm.txt"
    source = sources[fiche.presentations[0].source]
    assert source.date_source == "2026-10-23"
    assert source.observee_depuis == "2026-10-24T19:41:46Z"
    assert source.des_le_premier_releve is True


def test_une_page_de_la_has_garde_son_lien_et_ses_dates(lecteur: Lecteur) -> None:
    lu = lecteur.medicament(KALYDECO, sections=["avis_smr", "avis_asmr"])
    liens = [
        lien
        for avis in [*(lu.donnees.avis_smr or ()), *(lu.donnees.avis_asmr or ())]
        for lien in avis.liens
    ]
    pages = [lien.page for lien in liens if lien.page is not None]
    assert pages
    for lien in liens:
        assert lien.url.startswith("https://www.has-sante.fr/")
    for page in pages:
        assert page.titre and page.date_avis <= page.mise_en_ligne
        assert page.collectee_le > lu.instant_des_donnees
        source = next(s for s in lu.sources if s.numero == page.source)
        assert (source.entite, source.date_source) == (rd.ENTITE_HAS, page.date_avis)
    assert CodeAvertissement.PAGE_HAS_POSTERIEURE in {a.code for a in lu.avertissements}


# --- la prudence -------------------------------------------------------------------------------


def test_aucun_signalement_n_est_jamais_disponible(
    lecteur: Lecteur, gold: tuple[vues.Vues, dict[str, Any]]
) -> None:
    vue = gold[0].disponibilite
    cis = vue.filter(pc.equal(vue["etat_signalement"], "aucun_signalement"))["code_cis"][0].as_py()
    lu = lecteur.medicament(cis, sections=["disponibilite"])
    assert lu.donnees.disponibilite
    ligne = lu.donnees.disponibilite[0]
    assert (ligne.etat_signalement, ligne.code_statut) == ("aucun_signalement", None)
    source = next(s for s in lu.sources if s.numero == ligne.source)
    assert (source.fichier, source.observee_depuis) == ("CIS_CIP_Dispo_Spec.txt", None)
    assert source.date_source == "2026-10-21"
    (mise_en_garde,) = [a.texte for a in lu.avertissements]
    assert "Ce n'est pas « disponible »" in mise_en_garde


def test_une_valeur_illisible_est_dite_illisible(
    lecteur: Lecteur, gold: tuple[vues.Vues, dict[str, Any]]
) -> None:
    fiches = gold[0].fiche
    illisibles = fiches.filter(pc.greater(pc.list_value_length(fiches["colonnes_illisibles"]), 0))
    fiche = illisibles.to_pylist()[0]
    table, _, colonne = fiche["colonnes_illisibles"][0].partition(".")
    section = next(s for s, (e, _) in LIGNES.items() if e == f"bdpm.{table}")
    lignes = lecteur.medicament(fiche["code_cis"]).donnees.model_dump()[section.value]
    lignes = [lignes] if isinstance(lignes, dict) else lignes
    nommees = [ligne for ligne in lignes if colonne in ligne["illisibles"]]
    assert nommees and all(ligne[colonne] is None for ligne in nommees)


def test_les_lignes_de_meme_cle_se_rapprochent_sans_deviner() -> None:
    """Une contre une, ou la seule qui ne diffère que d'une colonne ; sinon rien."""
    colonnes = ("dossier", "valeur", "libelle")

    def ligne(valeur: str, libelle: str) -> dict[str, Any]:
        return {"dossier": "CT-1", "valeur": valeur, "libelle": libelle}

    a, b = ligne("Important", "texte ;"), ligne("Faible", "autre ;")
    a2, b2 = ligne("Important", "texte"), ligne("Faible", "autre")
    assert paires([a], [b2], colonnes) == [(a, b2, ["valeur", "libelle"])]
    assert paires([a, b], [b2, a2], colonnes) == [(a, a2, ["libelle"]), (b, b2, ["libelle"])]
    proche = ligne("Important", "texte !")
    assert paires([a], [a2, proche], colonnes) == []
    assert paires([a, b], [ligne("Modéré", "neuf")], colonnes) == []


# --- les refus ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("demande", "code"),
    [
        (lambda x: x.medicament(LARIAM, "2026-10-24"), Code.HORS_DE_LA_FENETRE),
        (lambda x: x.medicament(LARIAM, "2026-10-27T15:17:32Z"), Code.HORS_DE_LA_FENETRE),
        (lambda x: x.changements("2026-01-01"), Code.HORS_DE_LA_FENETRE),
        (lambda x: x.changements(DEBUT, "2027-01-01"), Code.HORS_DE_LA_FENETRE),
        (lambda x: x.historique(LARIAM, "2026-10-01"), Code.HORS_DE_LA_FENETRE),
        (lambda x: x.alternatives(LARIAM, "2030-01-01"), Code.HORS_DE_LA_FENETRE),
        (lambda x: x.medicament(LARIAM, "hier"), Code.INSTANT_ILLISIBLE),
        (lambda x: x.medicament(LARIAM, "2026-02-30"), Code.INSTANT_ILLISIBLE),
        (lambda x: x.medicament(LARIAM, "2026-10-26T10:00:00"), Code.INSTANT_ILLISIBLE),
        (lambda x: x.medicament(LARIAM, "9" * 5000), Code.INSTANT_ILLISIBLE),
        (lambda x: x.medicament("99999999"), Code.MEDICAMENT_INCONNU),
        (lambda x: x.historique("99999999"), Code.MEDICAMENT_INCONNU),
        (lambda x: x.medicament("../../etc"), Code.PARAMETRE_ILLISIBLE),
        (lambda x: x.medicament(LARIAM, sections=["prix"]), Code.PARAMETRE_ILLISIBLE),
        (lambda x: x.changements(DEBUT, entites=["bdpm.rien"]), Code.PARAMETRE_ILLISIBLE),
        (lambda x: x.changements(DEBUT, types=["tout"]), Code.PARAMETRE_ILLISIBLE),
        (lambda x: x.changements(DEBUT, limite=0), Code.PARAMETRE_ILLISIBLE),
        (lambda x: x.changements(DEBUT, limite=201), Code.PARAMETRE_ILLISIBLE),
        (lambda x: x.changements(FIN, DEBUT), Code.PARAMETRE_ILLISIBLE),
        (
            lambda x: x.changements(DEBUT, cis=[f"{60000000 + i}" for i in range(101)]),
            Code.PARAMETRE_ILLISIBLE,
        ),
        (lambda x: x.rechercher("  "), Code.PARAMETRE_ILLISIBLE),
        (lambda x: x.rechercher("a" * 201), Code.PARAMETRE_ILLISIBLE),
        (lambda x: x.changements(DEBUT, caracteres_max=10), Code.PARAMETRE_ILLISIBLE),
        (lambda x: x.changements(DEBUT, suite="n'importe quoi"), Code.SUITE_REFUSEE),
        (lambda x: x.changements(DEBUT, suite="A" * 5000), Code.SUITE_REFUSEE),
    ],
)
def test_un_refus_est_clair(
    lecteur: Lecteur, demande: Callable[[Lecteur], object], code: Code
) -> None:
    with pytest.raises(LectureRefusee) as refus:
        demande(lecteur)
    assert refus.value.code is code
    assert refus.value.message.endswith(".") and len(refus.value.message) < 400
    if code is Code.HORS_DE_LA_FENETRE:
        assert refus.value.details["fenetre"]["fin"] == FIN  # type: ignore[index]
        assert DEBUT[:13] in refus.value.message and FIN in refus.value.message


def test_ce_qui_manque_se_dit_sans_chemin_du_poste(
    emplacements: Emplacements, tmp_path: Path
) -> None:
    """Chaque dossier absent, et un silver rebâti sous la lecture : un code, un remède."""
    vide = tmp_path / "absent"
    for champ in ("racine", "sortie", "entrepot"):
        chemins = {c: getattr(emplacements, c) for c in ("racine", "sortie", "entrepot")}
        absent = Lecteur(Emplacements(**(chemins | {champ: vide})), sonde_index=lambda: None)
        with pytest.raises(LectureRefusee) as refus:
            absent.medicament(LARIAM)
        assert refus.value.code is Code.DONNEES_ABSENTES
        assert "pharmaflux silver construire" in refus.value.message
        _sans_chemin(refus.value, tmp_path)
    abime = tmp_path / "sortie"
    shutil.copytree(emplacements.sortie / "bilans", abime / "bilans")
    next((abime / "bilans" / "bdpm.smr").glob("*.json")).write_text("{", encoding="utf-8")
    casse = Lecteur(
        Emplacements(emplacements.racine, abime, emplacements.entrepot), sonde_index=lambda: None
    )
    with pytest.raises(LectureRefusee) as refus:
        casse.medicament(LARIAM)
    assert refus.value.code is Code.DONNEES_ILLISIBLES
    assert refus.value.__cause__ is not None  # pour le journal, jamais pour le client
    _sans_chemin(refus.value, tmp_path)
    illisible = tmp_path / "lakehouse"
    illisible.mkdir()
    (illisible / "catalogue.sqlite").write_bytes(b"pas une base" * 100)
    casse = Lecteur(
        Emplacements(emplacements.racine, emplacements.sortie, illisible), sonde_index=lambda: None
    )
    with pytest.raises(LectureRefusee) as refus:
        casse.medicament(LARIAM)
    assert refus.value.code is Code.DONNEES_ILLISIBLES
    _sans_chemin(refus.value, tmp_path)


def _sans_chemin(refus: LectureRefusee, *dossiers: Path) -> None:
    dit = refus.message + json.dumps(refus.details, ensure_ascii=False)
    for interdit in (*map(str, dossiers), str(Path.home()), str(JEU_PAR_DEFAUT), "Traceback"):
        assert interdit not in dit


def test_une_lecture_a_la_fois_et_une_attente_bornee(emplacements: Emplacements) -> None:
    presse = Lecteur(emplacements, attente_s=0.05, sonde_index=lambda: None)
    with presse._lecture(), pytest.raises(LectureRefusee) as refus:
        presse.medicament(LARIAM)
    assert refus.value.code is Code.LECTURE_OCCUPEE
    assert refus.value.details["reessayer_dans_s"] == 1
    assert presse.medicament(LARIAM).donnees.present  # le tour est rendu, même après un refus
    with pytest.raises(LectureRefusee):
        presse.medicament("99999999")
    assert presse.medicament(LARIAM).donnees.present


# --- les bornes et la suite --------------------------------------------------------------------


def _paginer(lire: Callable[..., Any], **parametres: Any) -> list[Any]:
    pages = [lire(**parametres)]
    while pages[-1].suite:
        pages.append(lire(suite=pages[-1].suite, **parametres))
        assert len(pages) < 200
    return pages


def test_les_pages_mises_bout_a_bout_font_la_reponse_entiere(lecteur: Lecteur) -> None:
    def changes(**k: Any) -> Any:
        return lecteur.changements(DEBUT, **k)

    entiere = changes(limite=LIMITE_MAX).donnees
    pages = _paginer(changes, limite=3)
    assert [len(p.donnees.changements) for p in pages] == [3, 3, 3, 1]
    assert [c for p in pages for c in _ids(p.donnees.changements)] == _ids(entiere.changements)
    assert [p.donnees.comptes is None for p in pages] == [False, True, True, True]
    historiques = _paginer(lambda **k: lecteur.historique(KALYDECO, **k), limite=7)
    versions = [v for p in historiques for v in p.donnees.versions]
    assert len(versions) == historiques[0].donnees.total
    noms = _paginer(lambda **k: lecteur.rechercher("paracetamol", **k), limite=LIMITE_MAX)
    assert sum(len(p.donnees.medicaments) for p in noms) == noms[0].donnees.total


def _ids(changements: Any) -> list[str]:
    return [c.id for c in changements]


def test_une_reponse_tient_dans_la_taille_demandee(
    lecteur: Lecteur, gold: tuple[vues.Vues, dict[str, Any]]
) -> None:
    """La fiche aux plus de présentations, en pages de 16 000 caractères : rien ne se perd, et
    chaque page dit quelles sections restent."""
    pres = gold[1]["bdpm.presentations"].table
    comptes = pres.group_by("code_cis").aggregate([("code_cip13", "count")])
    cis = comptes.sort_by([("code_cip13_count", "descending")])["code_cis"][0].as_py()
    entiere = lecteur.medicament(cis).donnees.model_dump()
    pages = _paginer(lambda **k: lecteur.medicament(cis, **k), caracteres_max=16_000)
    assert len(pages) > 1
    for page in pages:
        assert len(page.model_dump_json()) <= 16_000
    assert [bool(p.donnees.sections_restantes) for p in pages] == [True] * (len(pages) - 1) + [
        False
    ]
    for section in (s.value for s in Section):
        morceaux = [m for p in pages if (m := p.donnees.model_dump()[section]) is not None]
        if section in ("identite", "mitm"):
            recolle = morceaux[0] if morceaux else None
            assert _sans(recolle or {}, "source") == _sans(entiere[section] or {}, "source")
        else:
            lignes = [ligne for m in morceaux for ligne in m]
            assert len(lignes) == len(entiere[section]), section
    for nom, lire in _lectures(lecteur):
        for page in _paginer(lire, caracteres_max=16_000):
            assert len(page.model_dump_json()) <= 16_000, nom


def test_une_valeur_trop_longue_est_coupee_et_le_dit(lecteur: Lecteur) -> None:
    fenetre = lecteur.medicament(LARIAM).fenetre
    from pharmaflux.lecture.releves import Intervalle

    intervalle = Intervalle(lire_instant(fenetre.debut), lire_instant(fenetre.fin))
    long = "é" * 5_000 + "­"

    def construire(_nombre: int, _sources: rd.Sources) -> tuple[rd.Brut, None]:
        return {"a": [{"texte": long}], "court": "x"}, None

    page = rd.Page(construire, 1, intervalle.fin, intervalle)
    brut = rd._assembler(page, 1, 4_000)
    assert brut["donnees"]["a"][0]["texte"] == long[:4_000]
    assert brut["troncatures"] == [{"chemin": "a[0].texte", "taille_d_origine": 5_001}]
    assert [a["code"] for a in brut["avertissements"]] == [
        "valeurs_tronquees",
        "caracteres_invisibles",
    ]


def test_une_suite_ne_sert_qu_a_sa_requete(lecteur: Lecteur) -> None:
    suite = lecteur.changements(DEBUT, limite=2).suite
    assert suite is not None
    lecteur.changements(DEBUT, limite=5, suite=suite)  # la taille de page peut changer
    for autre in (
        lambda: lecteur.changements("2026-10-25", limite=2, suite=suite),
        lambda: lecteur.changements(DEBUT, types=["creee"], suite=suite),
        lambda: lecteur.changements(DEBUT, cis=[LARIAM], suite=suite),
        lambda: lecteur.historique(LARIAM, suite=suite),
    ):
        with pytest.raises(LectureRefusee) as refus:
            autre()
        assert refus.value.code is Code.SUITE_REFUSEE


def test_chaque_champ_d_une_suite_se_valide() -> None:
    import base64

    parametres = {"x": 1}
    bon = curseur.ecrire("l", parametres, curseur.Curseur(FIN, 3))
    assert curseur.lire(bon, "l", parametres) == curseur.Curseur(FIN, 3)
    champs = json.loads(base64.urlsafe_b64decode(bon + "=" * (-len(bon) % 4)))
    faux: list[Any] = [
        champs | {"v": 2},
        champs | {"v": True},
        champs | {"l": "autre"},
        champs | {"p": "0" * 16},
        champs | {"a": "2026-10-27"},
        champs | {"a": "2026-02-30T00:00:00Z"},
        champs | {"a": None},
        champs | {"r": 0},
        champs | {"r": -1},
        champs | {"r": 10**9},
        champs | {"r": 1.5},
        champs | {"r": "3"},
        champs | {"en_trop": 1},
        {c: v for c, v in champs.items() if c != "r"},
        [champs],
        "texte",
    ]
    for valeur in faux:
        forge = base64.urlsafe_b64encode(json.dumps(valeur).encode()).decode().rstrip("=")
        with pytest.raises(LectureRefusee) as refus:
            curseur.lire(forge, "l", parametres)
        assert refus.value.code is Code.SUITE_REFUSEE, valeur


# --- la recherche et la fraîcheur --------------------------------------------------------------


def test_la_recherche_trouve_par_nom_par_cis_et_par_cip13(lecteur: Lecteur) -> None:
    for texte, par in (
        ("lariam", "nom"),
        ("LARIAM 250mg", "nom"),
        (LARIAM, "cis"),
        ("3400933961688", "cip13"),
    ):
        lu = lecteur.rechercher(texte).donnees
        assert lu.par == par
        assert [(m.code_cis, m.present) for m in lu.medicaments] == [(LARIAM, True)], texte
    accents = [lecteur.rechercher(t).donnees.total for t in ("PARACÉTAMOL", "paracetamol")]
    assert accents[0] == accents[1] > 50


def test_une_faute_ne_donne_rien_et_le_dit(lecteur: Lecteur) -> None:
    lu = lecteur.rechercher("dolipran")
    assert (lu.donnees.total, lu.donnees.medicaments) == (0, [])
    assert [a.code for a in lu.avertissements] == [CodeAvertissement.RECHERCHE_SANS_RESULTAT]
    for code in ("99999999", "3400999999999"):
        assert lecteur.rechercher(code).donnees.total == 0


def test_la_fraicheur_dit_l_age_de_chaque_fichier(lecteur: Lecteur) -> None:
    lu = lecteur.fraicheur()
    entites = {e.entite: e for e in lu.donnees.entites}
    assert list(entites) == list(ENTITES)
    assert lu.fenetre.fin == FIN
    presentations = entites["bdpm.presentations"]
    assert presentations.derniere_version == "2026-10-27T00:17:12Z"
    assert (presentations.date_source, presentations.etat.value) == ("2026-10-27", "a_jour")
    assert all(e.dernier_releve == FIN for e in entites.values())  # relevé, même inchangé
    assert lu.donnees.index.etat == "inconnu"


def test_la_fraicheur_lit_l_instant_de_l_index(emplacements: Emplacements) -> None:
    etat = {"instant": "2026-10-27T00:17:12Z", "has": {"collecte": "2026-10-31T12:58:15Z"}}
    index = Lecteur(emplacements, sonde_index=lambda: etat).fraicheur().donnees.index
    assert (index.etat, index.instant) == ("lu", "2026-10-27T00:17:12Z")
    assert index.pages_has_collectees_jusqu_au == "2026-10-31T12:58:15Z"


def test_sans_qdrant_la_fraicheur_repond(monkeypatch: pytest.MonkeyPatch) -> None:
    from pharmaflux.index.qdrant import VARIABLE_QDRANT
    from pharmaflux.lecture.fraicheur import sonder_qdrant

    monkeypatch.setenv(VARIABLE_QDRANT, "http://127.0.0.1:9")  # le port « discard » : personne
    assert sonder_qdrant() is None


# --- aucune écriture ---------------------------------------------------------------------------


def test_aucune_lecture_n_ecrit(emplacements: Emplacements) -> None:
    """Chaque fichier de l'archive, des événements et du silver : même contenu, même date, avant
    et après toutes les lectures, et aucun fichier de plus."""
    dossiers = (emplacements.racine, emplacements.sortie, emplacements.entrepot)

    def etat() -> dict[Path, tuple[int, str]]:
        return {
            chemin: (
                chemin.stat().st_mtime_ns,
                hashlib.blake2b(chemin.read_bytes()).hexdigest(),
            )
            for dossier in dossiers
            for chemin in sorted(dossier.rglob("*"))
            if chemin.is_file()
        }

    avant = etat()
    neuf = Lecteur(emplacements, sonde_index=lambda: None)
    for _, lire in _lectures(neuf):
        lire()
        lire(caracteres_max=8_000)
    neuf.fraicheur()
    neuf.medicament(LARIAM, "2026-10-26")
    for refuse in ("99999999", "x"):
        with pytest.raises(LectureRefusee):
            neuf.medicament(refuse)
    assert etat() == avant
