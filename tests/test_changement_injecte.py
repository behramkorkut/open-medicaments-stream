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
   l'assistant fournirait au LLM (``preparer``, sans aucun appel), et le délai, **affiché**
   mais jamais comparé à un seuil : un runner ne dit rien du VPS.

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

import httpx
import pytest

from pharmaflux import bronze
from pharmaflux.chaine.chemins import Chemins, resoudre
from pharmaflux.collecte.passage import executer_passage
from pharmaflux.collecte.telechargement import Telechargeur
from pharmaflux.demo.jeu import JEU_PAR_DEFAUT
from pharmaflux.evenements import schema
from tests.conftest import VARIABLE_EXIGEE, en_tetes_fixture, entree

pytestmark = pytest.mark.chaine

VARIABLE_DERIVE = "PHARMAFLUX_CHAINE_DERIVE"
CIS = "65999556"  # LARIAM 250 mg, comprimé sécable : « Rupture de stock » dans le jeu
AVANT = b"65999556\t\t1\tRupture de stock\t25/06/2026\t08/10/2026\t\t"
QUESTION = "LARIAM 250 mg est-il en rupture de stock ?"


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


def test_un_changement_injecte_traverse_la_chaine_jusqu_a_l_index(
    derive: Path, tmp_path: Path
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
        from pharmaflux.assistant import chemin
        from pharmaflux.index.encodeur import EncodeurTest

        prepare = chemin.preparer(qdrant, EncodeurTest(), QUESTION)
        assert isinstance(prepare, chemin.Appel), prepare
        fournis = [
            r.charge["texte"]
            for r in prepare.resultats
            if r.charge["code_cis"] == CIS and r.charge["section"] == "disponibilite"
        ]
        assert fournis and all("Remise à disposition" in t for t in fournis), fournis
        assert "Rupture de stock" not in "".join(fournis)

    verifie = _pharmaflux(
        "index", "verifier", "--entrepot", str(chemins.lakehouse), "--travail",
        str(chemins.index), "--modele", "test", "--archive-has", str(racine),
    )  # fmt: skip
    assert verifie.returncode == 0, verifie.stdout[-3000:] + verifie.stderr[-3000:]

    # 4e. Le délai, de l'arrivée de l'archive au manifeste à la fin de l'étape index : affiché.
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
