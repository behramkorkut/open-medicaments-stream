"""Mission 11, palier 2 (D) : un changement injecté traverse toute la chaîne, jusqu'à l'index.

Marqué ``chaine`` : il tourne dans la CI, juste après les passages horaires du jeu de démo, sur
le bus, l'entrepôt et l'index que ``chaine remplir`` vient de bâtir (``PHARMAFLUX_CHAINE_DERIVE``).
Sans cette variable, il est sauté et le dit ; avec ``PHARMAFLUX_INTEGRATION_EXIGEE``, le saut
est un échec.

1. **L'injection passe par la vraie collecte** : une copie de ``demo/archive``, et
   ``executer_passage`` avec un transport simulé qui sert le fichier de disponibilité du jeu, où
   une seule ligne a changé. L'archive et le manifeste sont écrits par le code de production.
2. **Le changement** : LARIAM 250 mg (CIS 65999556) passe de « Rupture de stock » à « Remise à
   disposition ». Il est fabriqué, et ne vit que dans ce test : jamais dans ``demo/`` (PRD §7.3).
3. **Un passage** de ``chaine passer``, avec l'encodeur de test.
4. **Les vérifications** : l'événement, le silver, l'index (et ``index verifier``), ce que
   l'assistant fournirait au LLM (``preparer``, sans aucun appel), ce que rend la couche de
   lecture (mission 12), et le délai, **affiché** mais jamais comparé à un seuil : un runner ne
   dit rien du VPS.

Aucun réseau : la collecte passe par ``httpx.MockTransport``, les services sont locaux.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import pytest

from pharmaflux import bronze
from pharmaflux.chaine.chemins import Chemins, resoudre
from pharmaflux.collecte.passage import executer_passage
from pharmaflux.collecte.telechargement import Telechargeur
from pharmaflux.demo.jeu import JEU_PAR_DEFAUT
from pharmaflux.evenements import schema
from tests.conftest import VARIABLE_EXIGEE, en_tetes_fixture, entree

VARIABLE_DERIVE = "PHARMAFLUX_CHAINE_DERIVE"
CIS = "65999556"  # LARIAM 250 mg, comprimé sécable : « Rupture de stock » dans le jeu
AVANT = b"65999556\t\t1\tRupture de stock\t25/06/2026\t08/10/2026\t\t"
QUESTION = "LARIAM 250 mg est-il en rupture de stock ?"
FRAGMENT_PERIME = "le fragment de disponibilité fourni est périmé"


@pytest.fixture
def derive() -> Path:
    """Le dérivé que la CI vient de bâtir sur le jeu (``chaine remplir``, puis ``passer``)."""
    valeur = os.environ.get(VARIABLE_DERIVE)
    if not valeur or not (Path(valeur) / "chaine" / "passages.jsonl").is_file():
        motif = f"{VARIABLE_DERIVE} ne désigne pas un dérivé bâti par la chaîne ({valeur!r})"
        if os.environ.get(VARIABLE_EXIGEE):
            pytest.fail(f"{VARIABLE_EXIGEE} est posée, le saut est un échec : {motif}")
        pytest.skip(motif)
    return Path(valeur)


def _modifier(contenu: bytes, jour: str) -> bytes:
    """La ligne de LARIAM passe au statut 4, daté du jour ; le reste du fichier, à l'octet."""
    lignes = contenu.split(b"\r\n")
    (rang,) = [i for i, ligne in enumerate(lignes) if ligne.startswith(AVANT)]
    lien = lignes[rang].split(b"\t")[-1]
    date = jour.encode("ascii")
    lignes[rang] = b"\t".join(
        [CIS.encode(), b"", b"4", "Remise à disposition".encode("cp1252"), date, date, date, lien]
    )
    return b"\r\n".join(lignes)


def _injecter(racine: Path) -> tuple[str, str]:
    """La copie du jeu reçoit, par la vraie collecte, le fichier modifié ; rend son archive et
    l'identifiant du passage de collecte."""
    dispo = entree("bdpm.disponibilite")
    derniere = bronze.derniere(racine, dispo.source, dispo.fichier)
    assert derniere is not None
    contenu = _modifier(derniere.lire(), datetime.now(UTC).strftime("%d/%m/%Y"))

    def servir(requete: httpx.Request) -> httpx.Response:
        assert str(requete.url) == dispo.url, requete.url
        return httpx.Response(200, content=contenu, headers=en_tetes_fixture(dispo))

    transport = httpx.MockTransport(servir)
    with Telechargeur(transport=transport, attente_base=0, dormir=lambda _: None) as telechargeur:
        bilan = executer_passage(racine, [dispo], telechargeur, dormir=lambda _: None, pause=0)
    apres = bronze.derniere(racine, dispo.source, dispo.fichier)
    assert apres is not None and apres.chemin != derniere.chemin, bilan
    return apres.relatif(racine), bilan.passage_id


def _pharmaflux(*arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "pharmaflux", *arguments],
        capture_output=True,
        text=True,
        check=False,
        timeout=600,
    )


def _evenements_de(chemins: Chemins, archive: str) -> list[schema.Evenement]:
    dossier = chemins.evenements / "evenements" / "bdpm.disponibilite"
    return [
        evenement
        for fichier in sorted(dossier.glob("*.jsonl"))
        for ligne in fichier.read_text(encoding="utf-8").splitlines()
        if (evenement := schema.deserialiser(ligne)).archive == archive
    ]


def _verifier_ce_que_l_assistant_fournirait(qdrant: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    """Tout ``chemin.preparer`` (règles, repérage, dédoublonnage, rappel par section, porte
    structurelle, contenu envoyé au LLM), sans aucun appel ; seul le classement est remplacé.

    L'encodeur de test n'a pas de sens : son classement ramenait un autre médicament, et la porte
    structurelle s'abstenait (CI du palier 2). Le classement rend donc ici, de façon fixe, un
    fragment d'un autre médicament puis ceux de LARIAM **sauf** sa disponibilité. Le fragment de
    disponibilité ne peut alors venir que de l'assistant lui-même, par son rappel par section, lu
    dans l'index à l'instant de la question : c'est lui que la vérification juge.
    """
    from pharmaflux.assistant import chemin
    from pharmaflux.index import construction
    from pharmaflux.index.encodeur import EncodeurTest
    from pharmaflux.index.qdrant import filtre_egal

    autre = next(
        p["payload"]
        for p in qdrant.parcourir(qdrant.alias_fragments, filtre_egal("section", "identite"))
        if p["payload"]["code_cis"] != CIS
    )
    lariam = [
        p["payload"]
        for p in qdrant.parcourir(qdrant.alias_fragments, filtre_egal("code_cis", CIS))
        if p["payload"]["section"] != "disponibilite"
    ]
    assert lariam, "LARIAM a d'autres fragments que sa disponibilité"
    classement = [autre, *lariam]
    vrai_chercher = construction.chercher

    def chercher_sans_classement(
        qdrant_: Any, encodeur: Any, question: str, k: int, *args: Any, **kwargs: Any
    ) -> tuple[dict[str, Any], list[construction.Resultat]]:
        etat, _ = vrai_chercher(qdrant_, encodeur, question, k, *args, **kwargs)
        return etat, [
            construction.Resultat(rang, 0.0, charge)
            for rang, charge in enumerate(classement[:k], start=1)
        ]

    monkeypatch.setattr(construction, "chercher", chercher_sans_classement)
    prepare = chemin.preparer(qdrant, EncodeurTest(), QUESTION)
    assert isinstance(prepare, chemin.Appel), prepare
    assert prepare.trace.get("rappel_section", {}).get("code_cis") == CIS, prepare.trace
    assert prepare.trace["rappel_section"]["section"] == "disponibilite"
    fournis = [
        r.charge["texte"]
        for r in prepare.resultats
        if r.charge["code_cis"] == CIS and r.charge["section"] == "disponibilite"
    ]
    assert fournis, "aucun fragment de disponibilité fourni"
    assert all("Remise à disposition" in t for t in fournis), f"{FRAGMENT_PERIME} : {fournis}"
    assert "Rupture de stock" not in "".join(fournis)
    # Le texte même que le LLM recevrait : le bloc de ce fragment, dans le contenu de l'appel.
    blocs = prepare.contenu.split("<<<FRAGMENTS>>>")[1].split("<<<FIN>>>")[0].split("\n[")
    dispo = [b for b in blocs if f"CIS {CIS} " in b and "section disponibilite" in b]
    assert dispo and all("Remise à disposition" in b for b in dispo), dispo
    assert not any("Rupture de stock" in b for b in dispo), dispo


def _verifier_ce_que_rend_la_lecture(racine: Path, sortie: Path, entrepot: Path) -> None:
    """La couche de lecture (mission 12) rend le changement : la ligne retirée, la ligne ajoutée,
    rapprochées, chacune avec sa source, et l'historique qui en garde les deux.

    Le passage injecté n'a relevé qu'un fichier : la lecture se limite à lui, une lecture de tous
    les fichiers s'arrêtant au dernier relevé commun.
    """
    from pharmaflux.lecture.etat import Emplacements
    from pharmaflux.lecture.lecteur import Lecteur

    lecteur = Lecteur(Emplacements(racine, sortie, entrepot), sonde_index=lambda: None)
    filtre = {"entites": ["bdpm.disponibilite"]}
    depuis = lecteur.historique(CIS, **filtre).fenetre.debut
    lu = lecteur.changements(depuis, cis=[CIS], **filtre)
    retiree, ajoutee = lu.donnees.changements
    assert (retiree.type.value, ajoutee.type.value) == ("supprimee", "creee")
    assert retiree.avant is not None and ajoutee.apres is not None
    assert (retiree.avant["code_statut"], ajoutee.apres["code_statut"]) == ("1", "4")
    assert ajoutee.apres["libelle_statut"] == "Remise à disposition"
    assert retiree.rapprochement is not None and retiree.rapprochement.id == ajoutee.id
    assert retiree.medicament_encore_signale is True
    assert {retiree.source_avant, ajoutee.source_apres} == {s.numero for s in lu.sources} - {
        m.source for m in lu.donnees.medicaments
    }
    assert [m.denomination for m in lu.donnees.medicaments] == ["LARIAM 250 mg, comprimé sécable"]
    assert lu.fenetre.fin >= ajoutee.instant > lecteur.medicament(CIS).fenetre.fin
    versions = lecteur.historique(CIS, **filtre).donnees.versions
    assert sorted((v.valeurs["code_statut"], v.fin) for v in versions) == [
        ("1", ajoutee.instant),
        ("4", None),
    ]


@pytest.mark.chaine
def test_un_changement_injecte_traverse_la_chaine_jusqu_a_l_index(
    derive: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    racine = tmp_path / "archive"
    shutil.copytree(JEU_PAR_DEFAUT, racine)
    chemins = resoudre(racine, derive)
    archive, passage_collecte = _injecter(racine)

    # 3. Un passage de la chaîne, avec l'encodeur de test.
    passe = _pharmaflux(
        "chaine", "passer", "--racine", str(racine), "--derive", str(derive), "--modele", "test"
    )
    assert passe.returncode == 0, passe.stdout[-3000:] + passe.stderr[-3000:]
    dernier = json.loads(chemins.passages.read_text(encoding="utf-8").splitlines()[-1])
    assert dernier["issue"] == "complet" and dernier["code"] == 0, dernier
    assert [a["chemin_archive"] for a in dernier["archives"]] == [archive]
    assert dernier["declencheur"] == {
        "passage_collecte": passage_collecte,
        "lignes": 1,
        "erreurs": 0,
    }

    # 4a. L'événement : la seule ligne changée, statut 1 avant, 4 après.
    evenements = _evenements_de(chemins, archive)
    assert evenements and {e.cle.get("code_cis") for e in evenements} == {CIS}, evenements
    avant = {e.avant["code_statut"] for e in evenements if e.avant is not None}
    apres = {e.apres["code_statut"] for e in evenements if e.apres is not None}
    assert (avant, apres) == ({"1"}, {"4"})

    # 4b. Le silver : l'ancienne version fermée, la nouvelle ouverte, au même instant.
    from pharmaflux.silver import etat as etat_silver
    from pharmaflux.silver.entrepot import Entrepot

    table = Entrepot.ouvrir(chemins.lakehouse).table("bdpm.disponibilite")
    assert table is not None
    observation = datetime.fromisoformat(evenements[0].date_observation.replace("Z", "+00:00"))
    statut_a = {
        quand: etat_silver.etat_a(table, quand, {"code_cis": CIS})["code_statut"].to_pylist()
        for quand in (observation - timedelta(seconds=1), observation)
    }
    assert list(statut_a.values()) == [["1"], ["4"]], statut_a

    # 4c. L'index : le fragment de disponibilité porte le nouveau statut, et seulement lui.
    from pharmaflux.index.qdrant import QDRANT_PAR_DEFAUT, VARIABLE_QDRANT, Qdrant, filtre_egal

    with Qdrant(os.environ.get(VARIABLE_QDRANT) or QDRANT_PAR_DEFAUT) as qdrant:
        etat_index = qdrant.lire_etat()
        assert etat_index is not None and etat_index["vise"] is None
        assert etat_index["instant"] >= evenements[0].date_observation, etat_index
        textes = [
            point["payload"]["texte"]
            for point in qdrant.parcourir(qdrant.alias_fragments, filtre_egal("code_cis", CIS))
            if point["payload"]["section"] == "disponibilite"
        ]
        assert any("Remise à disposition" in t for t in textes), textes
        assert not any("Rupture de stock" in t for t in textes), textes

        # 4d. Ce que l'assistant fournirait au LLM : le nouveau fragment, jamais l'ancien.
        _verifier_ce_que_l_assistant_fournirait(qdrant, monkeypatch)

    verifie = _pharmaflux(
        "index", "verifier", "--entrepot", str(chemins.lakehouse), "--travail",
        str(chemins.index), "--modele", "test", "--archive-has", str(racine),
    )  # fmt: skip
    assert verifie.returncode == 0, verifie.stdout[-3000:] + verifie.stderr[-3000:]

    # 4e. La couche de lecture, sur le silver que le bus a nourri.
    _verifier_ce_que_rend_la_lecture(racine, chemins.evenements, chemins.lakehouse)

    # 4f. Le délai, de l'arrivée de l'archive au manifeste à la fin de l'étape index : affiché.
    etat_json = _pharmaflux(
        "chaine", "etat", "--racine", str(racine), "--derive", str(derive),
        "--modele", "test", "--format", "json",
    )  # fmt: skip
    assert etat_json.returncode == 0, etat_json.stderr
    (mesure,) = [
        a
        for a in json.loads(etat_json.stdout)["fraicheur"]["archives"]
        if a["chemin_archive"] == archive
    ]
    assert mesure["nature"] == "porteuse" and mesure["delai_s"] > 0, mesure
    print(
        f"\nchangement injecté : {archive} indexé en {mesure['delai_s']} s"
        f" (étapes : {mesure['etapes_s']})"
    )


# --- la vérification 4d, sans services : un petit index simulé ---------------------------------


def _index_simule(tmp_path: Path, statut: tuple[str, str]) -> Any:
    """Deux fiches dans un Qdrant simulé : LARIAM, au statut donné, et un autre médicament."""
    from datetime import date

    from tests.qdrant_simule import QdrantSimule
    from tests.test_fragments import fiche, signalement
    from tests.test_index_maj import construire, ecrire

    code, libelle = statut
    lariam = fiche(
        code_cis=CIS,
        denomination="LARIAM 250 mg, comprimé sécable",
        disponibilite=[
            signalement(
                code_statut=code,
                libelle_statut=libelle,
                date_debut=date(2026, 12, 24),
                date_remise_a_disposition=date(2026, 12, 24) if code == "4" else None,
            )
        ],
    )
    simule = QdrantSimule()
    construire(
        simule,
        tmp_path / "travail",
        ecrire(tmp_path, "f", [fiche(), lariam], "2026-12-24T13:17:23Z"),
    )
    return simule


def test_la_verification_4d_juge_ce_que_l_assistant_fournirait(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """La 4d passe sur un index où LARIAM est remis à disposition (le rappel par section de
    l'assistant y va chercher le fragment)…"""
    from tests.test_index_maj import client

    simule = _index_simule(tmp_path, ("4", "Remise à disposition"))
    with client(simule) as qdrant:
        _verifier_ce_que_l_assistant_fournirait(qdrant, monkeypatch)


def test_contre_epreuve_la_verification_4d_refuse_un_index_perime(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """…et échoue sur un index resté à « Rupture de stock » : elle détecte bien un fragment
    périmé fourni au LLM. Le message attendu est celui du contenu du fragment : une autre
    assertion ne ferait pas passer ce test (relecture 1)."""
    from tests.test_index_maj import client

    simule = _index_simule(tmp_path, ("1", "Rupture de stock"))
    with (
        client(simule) as qdrant,
        pytest.raises(AssertionError, match=FRAGMENT_PERIME),
    ):
        _verifier_ce_que_l_assistant_fournirait(qdrant, monkeypatch)
