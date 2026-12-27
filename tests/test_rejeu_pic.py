"""Mission 11, palier 2 (B) : le script qui rejoue le pic du 09/12 (``infra/index/rejouer_pic.py``).

Le vrai rejeu tourne dans la CI, à la demande (``rejeu-pic.yml``). Ici, sans modèle : les
longueurs déposées sont celles du 09/12, les textes sont taillés au jeton près dans le jeu de
démo, et le script entier tourne en quelques secondes avec l'encodeur de test.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from types import ModuleType

SCRIPT = Path(__file__).resolve().parent.parent / "infra" / "index" / "rejouer_pic.py"


def _module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("rejouer_pic", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_les_longueurs_deposees_sont_les_deux_appels_du_09_12_et_le_temoin() -> None:
    longueurs = json.loads(_module().LONGUEURS.read_text(encoding="utf-8"))
    assert [len(appel) for appel in longueurs["0912"]] == [85, 74]
    assert [len(appel) for appel in longueurs["0412"]] == [54, 49, 58, 67, 58, 8]
    assert max(max(a) for a in longueurs["0912"]) == 312, "le plus long texte du 09/12"
    assert all(isinstance(n, int) and 0 < n <= 512 for a in longueurs["0912"] for n in a)


def test_les_textes_sont_tailles_a_la_longueur_visee() -> None:
    rejeu = _module()

    def compter(texte: str) -> int:
        return len(texte.split())

    mots = rejeu.mots_du_jeu(rejeu.JEU)
    textes, exacts = rejeu.tailler([3, 40, 1, 200], mots, compter)
    assert [compter(t) for t in textes] == [3, 40, 1, 200] and exacts == 4
    assert textes[0] != textes[1][: len(textes[0])], "les mots avancent d'un texte à l'autre"


def test_le_script_tourne_avec_l_encodeur_de_test(tmp_path: Path) -> None:
    sortie = tmp_path / "rejeu.jsonl"
    fini = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), "--modele", "test", "--repetitions", "1",
         "--fils", "0", "--jeux", "0912", "--sortie", str(sortie)],
        capture_output=True, text=True, check=False, timeout=120,
    )  # fmt: skip
    assert fini.returncode == 0, fini.stderr
    (ligne,) = [json.loads(x) for x in sortie.read_text(encoding="utf-8").splitlines()]
    assert ligne["jeu"] == "0912" and ligne["textes"] == 159
    assert len(ligne["apres_chaque_appel"]) == 2 and ligne["maximum"] > 0
    assert "0912 fils=défaut : 1 mesures" in fini.stdout
