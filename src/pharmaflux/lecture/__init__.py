"""La couche de lecture : ce que l'API et le serveur MCP rendent, écrit une seule fois (mission 12).

Elle lit le silver (ADR 0009) avec le code du gold (ADR 0010), le manifeste de la collecte et les
bilans des événements. Elle n'écrit rien, n'appelle aucun LLM, et ne connaît ni HTTP ni MCP : elle
rend des modèles, ou lève ``LectureRefusee``. Les règles communes vivent ici : la source et la date
de chaque valeur, l'instant des données, la fenêtre connue, la prudence de l'ADR 0003, la taille
des réponses.

Ce module-ci ne tient que des constantes et l'exception. PyArrow et PyIceberg s'importent dans les
sous-modules, pour qu'un client MCP qui n'appelle rien ne les charge pas.
"""

from __future__ import annotations

from collections.abc import Mapping
from enum import StrEnum

import pharmaflux.silver  # noqa: F401  (l'allocateur d'Arrow, posé avant tout import de PyArrow)

LIMITE_PAR_DEFAUT = 50  # lignes d'une page
LIMITE_MAX = 200
CIS_MAX = 100  # médicaments d'un filtre
RECHERCHE_MAX = 200  # caractères d'une recherche
TEXTE_MAX = 4_000  # caractères d'une valeur ; le plus long libellé du 24/12/2026 en a 2 019
ATTENTE_MAX_S = 10.0  # attente de son tour : une lecture à la fois

MENTION = (
    "Ceci n'est pas un dispositif médical, et aucune réponse n'est un conseil médical. Les données"
    " viennent de la base de données publique des médicaments et de la Haute Autorité de santé,"
    " telles qu'elles ont été publiées et observées. Pour une décision de soin, s'adresser à un"
    " médecin ou à un pharmacien."
)


class Code(StrEnum):
    """Les refus, sous un nom stable : l'API et le MCP rendent le même."""

    PARAMETRE_ILLISIBLE = "parametre_illisible"
    INSTANT_ILLISIBLE = "instant_illisible"
    HORS_DE_LA_FENETRE = "hors_de_la_fenetre"
    SUITE_REFUSEE = "suite_refusee"
    MEDICAMENT_INCONNU = "medicament_inconnu"
    DONNEES_ABSENTES = "donnees_absentes"
    DONNEES_ILLISIBLES = "donnees_illisibles"
    LECTURE_OCCUPEE = "lecture_occupee"


class LectureRefusee(Exception):  # noqa: N818 (nom français voulu)
    """Un refus dit en clair : un code stable, une phrase, et des détails lisibles par un
    programme. Ni chemin du poste, ni trace : ``__cause__`` garde l'erreur d'origine pour le
    journal."""

    def __init__(self, code: Code, message: str, details: Mapping[str, object] | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.details: dict[str, object] = dict(details or {})
