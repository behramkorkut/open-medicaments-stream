"""La porte de la couche de lecture : six lectures, une à la fois, sur un état cohérent.

``Lecteur`` garde les tables ouvertes et les relevés jugés ; il les rouvre dès que la collecte ou la
chaîne a écrit. Une seule lecture tourne à la fois : quatre en même temps prenaient 402 Mio contre
227 pour une, sans aller plus vite (§0 A). L'attente est bornée : au-delà, ``lecture_occupee``.

Les paramètres se valident ici, une fois pour l'API et le MCP.
"""

from __future__ import annotations

import json
import re
import threading
from collections.abc import Iterable, Iterator, Sequence
from contextlib import contextmanager

from pyarrow import ArrowException
from pyiceberg.exceptions import NoSuchTableError, ValidationError
from sqlalchemy.exc import SQLAlchemyError

from pharmaflux.bronze import NomArchiveInvalide
from pharmaflux.collecte.manifeste import ManifesteCorrompu
from pharmaflux.lecture import (
    ATTENTE_MAX_S,
    CIS_MAX,
    Code,
    LectureRefusee,
    alternatives,
    changements,
    fraicheur,
    medicament,
    recherche,
)
from pharmaflux.lecture.etat import ENTITES, REMEDE, Emplacements, Etat
from pharmaflux.lecture.modeles import (
    ReponseAlternatives,
    ReponseChangements,
    ReponseFiche,
    ReponseFraicheur,
    ReponseHistorique,
    ReponseRecherche,
    Section,
    TypeChangement,
)
from pharmaflux.silver import SilverRefuse

CARACTERES_MIN = 4_000
_CIS = re.compile(r"[0-9]{8}")
# Ce que lève une lecture quand les données manquent ou changent sous elle (un silver rebâti, un
# disque illisible) : un refus clair, jamais une trace.
_PANNES = (
    OSError,
    ArrowException,
    ManifesteCorrompu,
    NomArchiveInvalide,
    NoSuchTableError,
    SilverRefuse,
    SQLAlchemyError,
    ValidationError,
    json.JSONDecodeError,
)


class Lecteur:
    """Les lectures, sur les données de ``emplacements``."""

    def __init__(
        self,
        emplacements: Emplacements,
        *,
        attente_s: float = ATTENTE_MAX_S,
        sonde_index: fraicheur.SondeIndex = fraicheur.sonder_qdrant,
    ) -> None:
        self.emplacements = emplacements
        self.attente_s = attente_s
        self._sonde_index = sonde_index
        self._tour = threading.Lock()
        self._etat: Etat | None = None
        self._signature: object = None

    @contextmanager
    def _lecture(self) -> Iterator[Etat]:
        """Son tour, puis l'état à jour ; les pannes de données deviennent des refus."""
        if not self._tour.acquire(timeout=self.attente_s):
            raise LectureRefusee(
                Code.LECTURE_OCCUPEE,
                f"Une autre lecture est en cours depuis plus de {self.attente_s:g} s : réessayer"
                " dans quelques secondes.",
                {"reessayer_dans_s": max(1, round(self.attente_s))},
            )
        try:
            yield self._a_jour()
        except _PANNES as exc:
            self._etat = None  # tout se rouvre à la lecture suivante
            raise LectureRefusee(
                Code.DONNEES_ILLISIBLES,
                "Les données sont illisibles, ou ont été rebâties pendant la lecture : réessayer."
                f" Si cela dure : {REMEDE}",
            ) from exc
        finally:
            self._tour.release()

    def _a_jour(self) -> Etat:
        # La signature se lit avant d'ouvrir : une écriture entre les deux fait rouvrir ensuite.
        signature = self.emplacements.signature()
        if self._etat is None or signature != self._signature:
            self._etat = None  # l'ancien état se libère avant que le nouveau ne se charge
            self._etat = Etat.ouvrir(self.emplacements)
            self._signature = signature
        return self._etat

    # --- les lectures ---------------------------------------------------------------------------

    def changements(
        self,
        depuis: str,
        jusqu_a: str | None = None,
        *,
        cis: Sequence[str] = (),
        entites: Sequence[str] = (),
        types: Sequence[str] = (),
        limite: int | None = None,
        suite: str | None = None,
        caracteres_max: int | None = None,
    ) -> ReponseChangements:
        """Ce qui a changé dans ``]depuis, jusqu_a]``, du plus ancien au plus récent."""
        codes = [_cis(code) for code in dict.fromkeys(cis)]
        if len(codes) > CIS_MAX:
            raise LectureRefusee(
                Code.PARAMETRE_ILLISIBLE, f"Un filtre porte au plus {CIS_MAX} médicaments."
            )
        choisies = _entites(entites)
        genres = [
            TypeChangement(_parmi(t, [g.value for g in TypeChangement], "type")) for t in types
        ]
        taille = _taille(caracteres_max)
        with self._lecture() as etat:
            return changements.lire(
                etat, depuis, jusqu_a, codes, choisies, genres, limite, suite, taille
            )

    def medicament(
        self,
        cis: str,
        a: str | None = None,
        *,
        sections: Sequence[str] = (),
        limite: int | None = None,
        suite: str | None = None,
        caracteres_max: int | None = None,
    ) -> ReponseFiche:
        """La fiche d'un médicament : son dernier état connu, ou ce que l'on savait à ``a``."""
        code = _cis(cis)
        voulues = [Section(_parmi(s, [v.value for v in Section], "section")) for s in sections]
        taille = _taille(caracteres_max)
        with self._lecture() as etat:
            return medicament.lire(etat, code, a, voulues, limite, suite, taille)

    def historique(
        self,
        cis: str,
        depuis: str | None = None,
        jusqu_a: str | None = None,
        *,
        entites: Sequence[str] = (),
        limite: int | None = None,
        suite: str | None = None,
        caracteres_max: int | None = None,
    ) -> ReponseHistorique:
        """Les versions successives des lignes d'un médicament, avec leurs dates de validité."""
        code, choisies, taille = _cis(cis), _entites(entites), _taille(caracteres_max)
        with self._lecture() as etat:
            return changements.historique(
                etat, code, depuis, jusqu_a, choisies, limite, suite, taille
            )

    def alternatives(
        self,
        cis: str,
        a: str | None = None,
        *,
        limite: int | None = None,
        suite: str | None = None,
        caracteres_max: int | None = None,
    ) -> ReponseAlternatives:
        """Les spécialités du même groupe générique ; aucune n'est recommandée."""
        code, taille = _cis(cis), _taille(caracteres_max)
        with self._lecture() as etat:
            return alternatives.lire(etat, code, a, limite, suite, taille)

    def rechercher(
        self,
        texte: str,
        *,
        limite: int | None = None,
        suite: str | None = None,
        caracteres_max: int | None = None,
    ) -> ReponseRecherche:
        """Les médicaments qui répondent à un nom, un code CIS ou un code CIP13."""
        taille = _taille(caracteres_max)
        with self._lecture() as etat:
            return recherche.lire(etat, texte, limite, suite, taille)

    def fraicheur(self) -> ReponseFraicheur:
        """L'âge et l'état de chaque fichier, et l'instant que servent les autres lectures."""
        with self._lecture() as etat:
            return fraicheur.lire(etat, self._sonde_index)


# --- les paramètres ----------------------------------------------------------------------------


def _cis(texte: str) -> str:
    if not _CIS.fullmatch(texte):
        raise LectureRefusee(Code.PARAMETRE_ILLISIBLE, "Un code CIS a huit chiffres.")
    return texte


def _parmi(texte: str, permis: Iterable[str], nom: str) -> str:
    valeurs = list(permis)
    if texte not in valeurs:
        raise LectureRefusee(
            Code.PARAMETRE_ILLISIBLE, f"Le paramètre « {nom} » est parmi : {', '.join(valeurs)}."
        )
    return texte


def _entites(textes: Sequence[str]) -> list[str]:
    return [_parmi(t, ENTITES, "entite") for t in textes]


def _taille(caracteres_max: int | None) -> int | None:
    if caracteres_max is not None and caracteres_max < CARACTERES_MIN:
        raise LectureRefusee(
            Code.PARAMETRE_ILLISIBLE, f"Une réponse prend au moins {CARACTERES_MIN} caractères."
        )
    return caracteres_max
