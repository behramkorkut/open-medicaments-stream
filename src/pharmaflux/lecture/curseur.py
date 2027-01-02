"""La suite d'une réponse : un curseur que le client rend tel quel, et que l'on ne croit pas.

Il fige l'instant lu à la première page et l'empreinte des paramètres ; il ne garde rien côté
serveur. Une suite demandée après une nouvelle collecte ne saute ni ne répète rien, parce que
l'historique jusqu'à un instant complet ne change plus. Le curseur vient du client : chaque champ se
valide comme un paramètre (addendum 1, C). Il n'est pas signé : un curseur forgé ne donne rien de
plus que les mêmes paramètres écrits à la main.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from pharmaflux.lecture import Code, LectureRefusee

VERSION = 1
LONGUEUR_MAX = 300
RANG_MAX = 10_000_000
_FORME = re.compile(r"[A-Za-z0-9_-]+")
_CHAMPS = {"v": int, "l": str, "p": str, "a": str, "r": int}
_INSTANT = "%Y-%m-%dT%H:%M:%SZ"


@dataclass(frozen=True, slots=True)
class Curseur:
    instant: str  # l'instant des données de la première page, « …Z »
    rang: int  # les éléments déjà rendus


def empreinte(parametres: Mapping[str, object]) -> str:
    """L'empreinte des paramètres d'une requête, sans son curseur ni sa taille de page."""
    canonique = json.dumps(parametres, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonique.encode("utf-8")).hexdigest()[:16]


def ecrire(lecture: str, parametres: Mapping[str, object], curseur: Curseur) -> str:
    brut = json.dumps(
        {
            "v": VERSION,
            "l": lecture,
            "p": empreinte(parametres),
            "a": curseur.instant,
            "r": curseur.rang,
        },
        separators=(",", ":"),
    )
    return base64.urlsafe_b64encode(brut.encode("ascii")).decode("ascii").rstrip("=")


def lire(texte: str, lecture: str, parametres: Mapping[str, object]) -> Curseur:
    """Le curseur de cette requête ; ``LectureRefusee`` s'il est illisible ou vient d'une autre."""
    valeurs = _decoder(texte)
    if valeurs["v"] != VERSION:
        raise _refus("vient d'une autre version de cette lecture")
    if valeurs["l"] != lecture or valeurs["p"] != empreinte(parametres):
        raise _refus("vient d'une autre requête : rends-la avec les mêmes paramètres")
    try:
        instant = datetime.strptime(valeurs["a"], _INSTANT)
    except ValueError as exc:
        raise _refus("est illisible") from exc
    if instant.strftime(_INSTANT) != valeurs["a"] or not 1 <= valeurs["r"] <= RANG_MAX:
        raise _refus("est illisible")
    return Curseur(valeurs["a"], valeurs["r"])


def _decoder(texte: str) -> dict[str, Any]:
    if len(texte) > LONGUEUR_MAX or not _FORME.fullmatch(texte):
        raise _refus("est illisible")
    try:
        brut = base64.b64decode(texte + "=" * (-len(texte) % 4), altchars=b"-_", validate=True)
        valeurs = json.loads(brut.decode("ascii"))
    except (binascii.Error, UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise _refus("est illisible") from exc
    if not isinstance(valeurs, dict) or valeurs.keys() != _CHAMPS.keys():
        raise _refus("est illisible")
    for nom, genre in _CHAMPS.items():
        if type(valeurs[nom]) is not genre:  # un booléen n'est pas un entier ici
            raise _refus("est illisible")
    return valeurs


def _refus(motif: str) -> LectureRefusee:
    return LectureRefusee(Code.SUITE_REFUSEE, f"La suite demandée {motif}.")
