"""Rejouer les deux appels à l'encodeur du 09/12 à 00:17 UTC, dans des processus neufs.

Mission 11, palier 2 (B ; addendum 1). Le 09/12, l'étape ``index`` du VPS est montée à 499 Mio
pour 159 textes encodés en deux appels (85, puis 74), alors que les autres mises à jour
culminaient à 351-355 Mo (``docs/rapports/mission-10/pic-index-09-12.md``). Ce script mesure le
maximum résident d'un processus neuf, juste après le chargement du modèle puis après chaque
appel, sur les mêmes formes de lot.

**Les textes.** Seules leurs longueurs en jetons sont dans git
(``pic-0912-longueurs.json`` : les appels du 09/12, et ceux du 04/12 comme témoin). Les textes
sont taillés à ces longueurs dans les fichiers du jeu de démo (``demo/archive``, la BDPM reprise
à l'octet), dans le même ordre : les formes de lot sont celles du VPS, le contenu ne l'est pas.

**Les réglages.** ``--fils 0`` laisse ONNX Runtime choisir (le VPS), ``--fils 1`` le fixe à un.
Le changement n'est fait qu'ici, dans le processus de mesure : le code de l'index n'en sait rien.

Sur le runner de la CI, sous ``systemd-run`` avec les limites de l'unité du VPS (le workflow
``rejeu-pic.yml``, lancé à la demande par beko). Une ligne JSON par processus, puis le résumé.
``--modele test`` le fait tourner en quelques secondes, sans modèle (une vérification du script).
"""

from __future__ import annotations

import argparse
import json
import resource
import subprocess
import sys
from pathlib import Path
from typing import Any

ICI = Path(__file__).resolve().parent
LONGUEURS = ICI / "pic-0912-longueurs.json"
JEU = ICI.parent.parent / "demo" / "archive"
# Des fichiers de texte en français du jeu, lus dans cet ordre pour fournir les mots.
SOURCES = ("CIS_InfoImportantes.txt", "CIS_COMPO_bdpm.txt", "CIS_bdpm.txt")
OCTETS = 1 if sys.platform == "darwin" else 1024  # ru_maxrss : octets sur macOS, Kio sous Linux


def maximum_mio() -> int:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * OCTETS // (1 << 20)


def mots_du_jeu(jeu: Path) -> list[str]:
    from pharmaflux import bronze

    mots: list[str] = []
    for fichier in SOURCES:
        archive = bronze.derniere(jeu, "bdpm", fichier)
        assert archive is not None, f"{fichier} absent du jeu {jeu}"
        mots += archive.lire().decode("cp1252", errors="replace").split()
    return mots


def tailler(longueurs: list[int], mots: list[str], compter: Any) -> tuple[list[str], int]:
    """Un texte par longueur, pris mot à mot dans le jeu, au plus près de la longueur visée sans
    la dépasser ; et combien de textes ont exactement la longueur visée."""
    textes, exacts, curseur = [], 0, 0
    for visee in longueurs:
        texte = ""
        while True:
            mot = mots[curseur % len(mots)]
            essai = f"{texte} {mot}".strip()
            if compter(essai) > visee:
                for i in range(1, len(mot)):  # au caractère près, pour toucher la longueur
                    if compter(f"{texte} {mot[:i]}".strip()) > visee:
                        break
                    essai_court = f"{texte} {mot[:i]}".strip()
                    if compter(essai_court) == visee:
                        texte = essai_court
                        break
                break
            texte, curseur = essai, curseur + 1
            if compter(texte) == visee:
                break
        exacts += compter(texte) == visee
        textes.append(texte)
    return textes, exacts


def mesurer(jeu_appels: str, fils: int, modele: str) -> None:
    """Le processus neuf : charge le modèle, encode les appels, écrit une ligne JSON."""
    from pharmaflux.index import encodeur

    appels: list[list[int]] = json.loads(LONGUEURS.read_text(encoding="utf-8"))[jeu_appels]
    e5 = encodeur.charger(modele)
    if fils and isinstance(e5, encodeur.E5Onnx):
        import onnxruntime

        options_de_base = onnxruntime.SessionOptions

        class Options(options_de_base):  # type: ignore[misc,valid-type]
            def __init__(self) -> None:
                super().__init__()
                self.intra_op_num_threads = fils

        onnxruntime.SessionOptions = Options  # le seul changement, dans ce seul processus
    compter = e5.nombre_de_jetons if isinstance(e5, encodeur.E5Onnx) else lambda t: len(t.split())
    mots = mots_du_jeu(JEU)
    textes_par_appel, exacts = [], 0
    for longueurs in appels:
        textes, justes = tailler(longueurs, mots, compter)
        textes_par_appel.append(textes)
        exacts += justes
    avant = maximum_mio()
    preparer = getattr(e5, "preparer", None)
    if preparer is not None:
        preparer()
    apres_chargement = maximum_mio()
    suite = []
    for textes in textes_par_appel:
        e5.passages(textes)
        suite.append(maximum_mio())
    print(
        json.dumps(
            {
                "jeu": jeu_appels,
                "fils": fils or "défaut",
                "textes": sum(map(len, appels)),
                "longueur_exacte": exacts,
                "avant_chargement": avant,
                "apres_chargement": apres_chargement,
                "apres_chaque_appel": suite,
                "maximum": max([apres_chargement, *suite]),
            },
            ensure_ascii=False,
        ),
        flush=True,
    )


def main() -> int:
    analyse = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analyse.add_argument("--repetitions", type=int, default=20)
    analyse.add_argument("--fils", type=int, nargs="+", default=[0, 1])
    analyse.add_argument("--jeux", nargs="+", default=["0912", "0412"])
    analyse.add_argument("--modele", default="e5-small-int8")
    analyse.add_argument("--sortie", type=Path, required=True)
    analyse.add_argument("--enfant", nargs=2, help=argparse.SUPPRESS)
    options = analyse.parse_args()
    if options.enfant:
        mesurer(options.enfant[0], int(options.enfant[1]), options.modele)
        return 0
    resultats: list[dict[str, Any]] = []
    with options.sortie.open("w", encoding="utf-8") as sortie:
        for fils in options.fils:
            for jeu in options.jeux:
                for _ in range(options.repetitions):
                    fini = subprocess.run(
                        [sys.executable, "-I", __file__, "--sortie", str(options.sortie),
                         "--modele", options.modele, "--enfant", jeu, str(fils)],
                        capture_output=True, text=True, check=False,
                    )  # fmt: skip
                    if fini.returncode == 0:
                        ligne = json.loads(fini.stdout.strip().splitlines()[-1])
                    else:  # tué au plafond (-9), ou en erreur : c'est un résultat
                        ligne = {"jeu": jeu, "fils": fils or "défaut", "code": fini.returncode,
                                 "erreur": fini.stderr.strip().splitlines()[-3:]}  # fmt: skip
                    resultats.append(ligne)
                    sortie.write(json.dumps(ligne, ensure_ascii=False) + "\n")
                    sortie.flush()
                    print(json.dumps(ligne, ensure_ascii=False), flush=True)
    print("résumé : maximum par jeu et par réglage (Mio), processus tués ou en erreur")
    for fils in options.fils:
        for jeu in options.jeux:
            lignes = [r for r in resultats if r["jeu"] == jeu and r["fils"] == (fils or "défaut")]
            maxima = sorted(r["maximum"] for r in lignes if "maximum" in r)
            echecs = sum("code" in r for r in lignes)
            bornes = (
                f"min {maxima[0]} médiane {maxima[len(maxima) // 2]} max {maxima[-1]}"
                if maxima
                else "aucune"
            )
            print(
                f"  {jeu} fils={fils or 'défaut'} : {len(maxima)} mesures, {bornes} ;"
                f" {echecs} tué(s) ou en erreur"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
