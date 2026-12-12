"""``infra/planification/rapatrier.sh`` : un seul écrivain par famille, et le retard affiché.

Mission 10, question 24 de l'addendum 1. Le VPS écrit la BDPM, le Mac écrit les avis de la
HAS : rapatrier l'archive ne doit jamais ramener du VPS un manifeste HAS plus ancien. Sans
réseau : un faux ``ssh``, en tête du ``PATH``, ignore l'hôte et lance la commande distante
sur place. ``rsync`` est le vrai, celui de la machine.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path("infra/planification/rapatrier.sh").resolve()
HOTE = "vps.invalid"  # nom réservé : si le vrai ssh partait, il ne trouverait personne

FAUX_SSH = """#!/bin/sh
# ssh [options] <hote> <commande> : la commande est lancée ici, par un shell, comme là-bas.
while :; do
    case "$1" in
        -l | -p | -o) shift 2 ;;
        -*) shift ;;
        *) break ;;
    esac
done
echo "$1" >>"$APPELS_SSH"
shift
# VPS_MUET : la lecture de la date échoue, comme une connexion refusée ; rsync passe.
case "${VPS_MUET:-}$1" in
    oui"tail "*) exit 255 ;;
esac
exec sh -c "$*"
"""

pytestmark = pytest.mark.skipif(shutil.which("rsync") is None, reason="rsync absent")


def ecrire(racine: Path, chemin: str, contenu: str, date: int) -> Path:
    fichier = racine / chemin
    fichier.parent.mkdir(parents=True, exist_ok=True)
    fichier.write_text(contenu, encoding="utf-8")
    os.utime(fichier, (date, date))
    return fichier


def ligne(passage: str) -> str:
    return json.dumps({"passage_id": passage, "fichier": "CIS_bdpm.txt", "fin": "x"}) + "\n"


def contenus(racine: Path) -> dict[str, bytes]:
    return {
        str(f.relative_to(racine)): f.read_bytes() for f in sorted(racine.rglob("*")) if f.is_file()
    }


ARCHIVE = "bronze/bdpm/cis/20261211T201700Z.gz"
PAGE = "bronze/has/pages/p_1.html"
MANIFESTE_HAS = "manifeste/has-pages.jsonl"
COLLECTE = "manifeste/collecte.jsonl"
ANCIEN, RECENT = 1_790_000_000, 1_795_000_000


@pytest.fixture
def vps(tmp_path: Path) -> Path:
    """L'archive du VPS : une BDPM en avance, des avis de la HAS en retard."""
    racine = tmp_path / "vps"
    ecrire(racine, ARCHIVE, "archive neuve", RECENT)
    ecrire(racine, COLLECTE, ligne("20261204T201700Z") + ligne("20261211T201702Z"), RECENT)
    ecrire(racine, PAGE, "page ancienne", ANCIEN)
    ecrire(racine, "bronze/has/pages/p_2.html", "page que ce poste n'a pas", ANCIEN)
    ecrire(racine, MANIFESTE_HAS, "manifeste ancien\n", ANCIEN)
    return racine


@pytest.fixture
def copie(tmp_path: Path) -> Path:
    """La copie de ce poste : une BDPM en retard, des avis de la HAS en avance."""
    racine = tmp_path / "copie"
    ecrire(racine, COLLECTE, ligne("20261204T201700Z"), ANCIEN)
    ecrire(racine, PAGE, "page recollectée ici", RECENT)
    ecrire(racine, MANIFESTE_HAS, "manifeste ancien\nligne de la nouvelle collecte\n", RECENT)
    return racine


def rapatrier(vps: Path, destination: Path, *options: str, muet: bool = False) -> str:
    outils = vps.parent / "outils"
    outils.mkdir(exist_ok=True)
    (outils / "ssh").write_text(FAUX_SSH, encoding="utf-8")
    (outils / "ssh").chmod(0o755)
    appels = outils / "appels"
    resultat = subprocess.run(
        ["sh", str(SCRIPT), *options, HOTE, str(destination)],
        env={
            "PATH": f"{outils}:{os.environ['PATH']}",
            "HOME": str(vps.parent),
            "PHARMAFLUX_VPS_DATA": str(vps),
            "APPELS_SSH": str(appels),
            "VPS_MUET": "oui" if muet else "",
        },
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )
    assert resultat.returncode == 0, resultat.stdout + resultat.stderr
    assert set(appels.read_text().split()) == {HOTE}, "tout passe par le faux ssh"
    return resultat.stdout


def test_les_avis_de_ce_poste_restent_a_l_octet_et_la_bdpm_est_copiee(
    vps: Path, copie: Path
) -> None:
    avant = contenus(copie)
    rapatrier(vps, copie)
    apres = contenus(copie)
    assert apres[MANIFESTE_HAS] == avant[MANIFESTE_HAS]
    assert apres[PAGE] == avant[PAGE]
    assert "bronze/has/pages/p_2.html" not in apres, "rien de la HAS ne vient du VPS"
    assert apres[ARCHIVE] == (vps / ARCHIVE).read_bytes()
    assert apres[COLLECTE] == (vps / COLLECTE).read_bytes()


def test_les_exclusions_sont_ancrees_a_la_racine(vps: Path, copie: Path) -> None:
    """Un chemin de même nom, plus bas dans l'archive, est copié comme le reste."""
    homonymes = [f"bronze/autre/{PAGE}", f"bronze/autre/{MANIFESTE_HAS}"]
    for chemin in homonymes:
        ecrire(vps, chemin, "homonyme", RECENT)
    rapatrier(vps, copie)
    assert set(homonymes) <= set(contenus(copie))


def test_le_retard_s_affiche_avant_et_apres(vps: Path, copie: Path) -> None:
    lignes = [x for x in rapatrier(vps, copie).splitlines() if x.startswith("dernier passage")]
    a_jour = "2026-12-11 20:17:02 UTC"
    assert lignes == [
        f"dernier passage, avant la copie : copie 2026-12-04 20:17:00 UTC ; VPS {a_jour}",
        f"dernier passage, après la copie : copie {a_jour} ; VPS {a_jour}",
    ]


def test_simuler_n_ecrit_rien(vps: Path, copie: Path, tmp_path: Path) -> None:
    avant = contenus(copie)
    sortie = rapatrier(vps, copie, "--simuler")
    assert contenus(copie) == avant
    assert "copie 2026-12-04 20:17:00 UTC ; VPS 2026-12-11 20:17:02 UTC" in sortie
    assert ARCHIVE in sortie, "la BDPM est annoncée"
    assert "bronze/has" not in sortie and "has-pages" not in sortie, "pas la HAS"
    absente = tmp_path / "jamais" / "creee"
    rapatrier(vps, absente, "--simuler")
    assert not absente.parent.exists(), "pas même le dossier de la copie"


def test_une_date_absente_se_dit_sans_echouer(vps: Path, tmp_path: Path) -> None:
    (vps / COLLECTE).write_text('{"passage_id": "2026', encoding="utf-8")  # ligne coupée
    sortie = rapatrier(vps, tmp_path / "neuve")
    assert "avant la copie : copie introuvable ; VPS introuvable" in sortie
    assert (tmp_path / "neuve" / ARCHIVE).is_file(), "la copie se fait quand même"


def test_un_vps_muet_se_dit_sans_echouer(vps: Path, copie: Path) -> None:
    """``ssh`` échoue à la lecture de la date (code 255, rien en sortie) : la copie se fait."""
    sortie = rapatrier(vps, copie, muet=True)
    assert "avant la copie : copie 2026-12-04 20:17:00 UTC ; VPS introuvable" in sortie
    assert "après la copie : copie 2026-12-11 20:17:02 UTC ; VPS introuvable" in sortie
    assert (copie / ARCHIVE).is_file()
