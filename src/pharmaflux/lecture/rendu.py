"""L'enveloppe d'une réponse : la table des sources, les bornes, les textes des avertissements.

Une réponse se construit en données simples, puis se valide contre son modèle. Ce module numérote
les sources des seules lignes rendues, coupe une valeur trop longue en le disant, signale les
caractères invisibles sans y toucher, et réduit une page jusqu'à ce qu'elle tienne dans la taille
demandée.
"""

from __future__ import annotations

import json
import unicodedata
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from pharmaflux.evenements.volume import Decision
from pharmaflux.lecture import LIMITE_MAX, LIMITE_PAR_DEFAUT, TEXTE_MAX, Code, LectureRefusee
from pharmaflux.lecture import releves as rl
from pharmaflux.lecture.etat import Etat
from pharmaflux.lecture.modeles import CodeAvertissement, Enveloppe
from pharmaflux.silver.schema import texte_instant

ENTITE_HAS = "has.avis"
FICHIER_HAS = "page d'avis de la Haute Autorité de santé"
CHEMINS_CITES = 10  # chemins nommés dans un avertissement
REDUCTIONS_DE_TEXTE = (TEXTE_MAX, 1_000, 200)  # quand une seule ligne dépasse la taille demandée

Brut = dict[str, Any]


@dataclass(frozen=True, slots=True)
class Provenance:
    """D'où vient une ligne : ce que la table des sources en dira."""

    entite: str
    fichier: str
    date_source: str | None
    observee_depuis: datetime | str | None
    premier: bool = False


@dataclass(slots=True)
class Sources:
    """La table des sources d'une réponse : une provenance, un numéro."""

    numeros: dict[Provenance, int] = field(default_factory=dict)

    def numero(self, provenance: Provenance) -> int:
        return self.numeros.setdefault(provenance, len(self.numeros) + 1)

    def facultatif(self, provenance: Provenance | None) -> int | None:
        return None if provenance is None else self.numero(provenance)

    def rendre(self) -> list[Brut]:
        return [
            {
                "numero": numero,
                "entite": p.entite,
                "fichier": p.fichier,
                "date_source": p.date_source,
                "observee_depuis": (
                    texte_instant(p.observee_depuis)
                    if isinstance(p.observee_depuis, datetime)
                    else p.observee_depuis
                ),
                "des_le_premier_releve": p.premier,
            }
            for p, numero in self.numeros.items()
        ]


def provenance(
    etat: Etat, entite: str, date_source: str | None, observee_depuis: datetime
) -> Provenance:
    return Provenance(
        entite,
        etat.contrats[entite].fichier,
        date_source or None,
        observee_depuis,
        observee_depuis == etat.premier_instant(entite),
    )


def absence(etat: Etat, entite: str, a: datetime) -> Provenance:
    """La source d'un constat d'absence : le fichier tel qu'il était à ``a``."""
    return Provenance(
        entite, etat.contrats[entite].fichier, etat.releves.date_affichee(entite, a), None
    )


# --- la taille ---------------------------------------------------------------------------------


def limite(demandee: int | None, defaut: int = LIMITE_PAR_DEFAUT) -> int:
    if demandee is None:
        return defaut
    if not 1 <= demandee <= LIMITE_MAX:
        raise LectureRefusee(Code.PARAMETRE_ILLISIBLE, f"La limite va de 1 à {LIMITE_MAX} lignes.")
    return demandee


@dataclass(slots=True)
class Page:
    """Ce qu'une lecture a préparé : ``construire(nombre, sources)`` rend ses données et la suite
    pour les ``nombre`` premiers éléments de la page."""

    construire: Callable[[int, Sources], tuple[Brut, str | None]]
    nombre: int
    instant: datetime
    fenetre: rl.Intervalle
    avertissements: list[Brut] = field(default_factory=list)


def rendre[E: Enveloppe](modele: type[E], page: Page, caracteres_max: int | None) -> E:
    """La réponse validée, avec autant d'éléments que la taille le permet (un au moins)."""

    def essai(nombre: int, texte_max: int) -> tuple[Brut, int]:
        brut = _assembler(page, nombre, texte_max)
        return brut, len(json.dumps(brut, ensure_ascii=False, separators=(",", ":")))

    brut, taille = essai(page.nombre, TEXTE_MAX)
    if caracteres_max is not None and taille > caracteres_max:
        bas, haut = 1, max(page.nombre, 1)  # la réponse à ``haut`` éléments ne tient pas
        brut, taille = essai(min(bas, page.nombre), TEXTE_MAX)
        if taille <= caracteres_max:
            while haut - bas > 1:
                milieu = (bas + haut) // 2
                candidat, taille = essai(milieu, TEXTE_MAX)
                if taille <= caracteres_max:
                    bas, brut = milieu, candidat
                else:
                    haut = milieu
        else:
            for texte_max in REDUCTIONS_DE_TEXTE[1:]:
                brut, taille = essai(min(bas, page.nombre), texte_max)
                if taille <= caracteres_max:
                    break
    return modele.model_validate(brut)


def _assembler(page: Page, nombre: int, texte_max: int) -> Brut:
    sources = Sources()
    donnees, suite = page.construire(nombre, sources)
    examen = _Examen(texte_max)
    donnees = examen.passer(donnees, "")
    avertissements = list(page.avertissements)
    if examen.troncatures:
        avertissements.append(
            avertir(
                CodeAvertissement.VALEURS_TRONQUEES,
                f"{len(examen.troncatures)} valeur(s) trop longue(s) sont coupées ; « troncatures »"
                " donne leur taille d'origine.",
            )
        )
    if examen.invisibles:
        cites = ", ".join(examen.invisibles[:CHEMINS_CITES])
        avertissements.append(
            avertir(
                CodeAvertissement.CARACTERES_INVISIBLES,
                f"{len(examen.invisibles)} valeur(s) de la source contiennent des caractères"
                f" invisibles, laissés tels quels : {cites}"
                + ("…" if len(examen.invisibles) > CHEMINS_CITES else "."),
            )
        )
    return {
        "donnees": donnees,
        "instant_des_donnees": texte_instant(page.instant),
        "fenetre": {
            "debut": texte_instant(page.fenetre.debut),
            "fin": texte_instant(page.fenetre.fin),
        },
        "sources": sources.rendre(),
        "avertissements": avertissements,
        "troncatures": examen.troncatures,
        "suite": suite,
    }


@dataclass(slots=True)
class _Examen:
    """Parcourt les données rendues : coupe les textes trop longs, repère les invisibles."""

    texte_max: int
    troncatures: list[Brut] = field(default_factory=list)
    invisibles: list[str] = field(default_factory=list)

    def passer(self, valeur: Any, chemin: str) -> Any:
        if isinstance(valeur, Mapping):
            return {
                cle: self.passer(v, f"{chemin}.{cle}" if chemin else cle)
                for cle, v in valeur.items()
            }
        if isinstance(valeur, list):
            return [self.passer(v, f"{chemin}[{i}]") for i, v in enumerate(valeur)]
        if not isinstance(valeur, str):
            return valeur
        if not valeur.isprintable() and any(map(_invisible, valeur)):
            self.invisibles.append(chemin)
        if len(valeur) <= self.texte_max:
            return valeur
        self.troncatures.append({"chemin": chemin, "taille_d_origine": len(valeur)})
        return valeur[: self.texte_max]


def _invisible(caractere: str) -> bool:
    return caractere not in "\n\t" and unicodedata.category(caractere) in ("Cf", "Cc", "Co")


# --- les avertissements ------------------------------------------------------------------------


def avertir(code: CodeAvertissement, texte: str, entites: Iterable[str] = ()) -> Brut:
    return {"code": code.value, "texte": texte, "entites": list(entites)}


def sur_la_fenetre(etat: Etat, entites: Sequence[str]) -> list[Brut]:
    """Pourquoi la fenêtre s'arrête avant le dernier relevé : la chaîne en retard, ou un fichier
    que le garde-fou de volume a écarté ou mis en attente."""
    avertissements = []
    retard = etat.releves.retard
    if retard is not None:
        motifs = " ; ".join(f"{entite} : {motif}" for entite, motif in retard.motifs)
        avertissements.append(
            avertir(
                CodeAvertissement.DONNEES_EN_RETARD,
                f"Les données s'arrêtent au {texte_instant(etat.servi)} : le relevé du"
                f" {texte_instant(retard.debut)} n'est pas encore entièrement appliqué ({motifs}).",
                [entite for entite, _ in retard.motifs],
            )
        )
    avertissements += [
        avertir(
            CodeAvertissement.FENETRE_ARRETEE,
            f"Depuis le {texte_instant(ecart.depuis)}, le fichier servi pour {ecart.entite}"
            f" {_decision(ecart)}. La valeur gardée est celle du"
            f" {texte_instant(ecart.valeur_du)}, et la fenêtre s'arrête au dernier relevé qui la"
            " confirme.",
            [ecart.entite],
        )
        for ecart in etat.releves.bloques(entites)
    ]
    return avertissements


def a_un_instant(etat: Etat, entites: Sequence[str], a: datetime) -> list[Brut]:
    """Ce qu'il faut dire d'un état à ``a`` : valeur gardée, recul de la source, relevé coupé."""
    bloques = {e.entite for e in etat.releves.bloques(entites)}
    avertissements = [
        avertir(
            CodeAvertissement.VALEUR_GARDEE,
            f"À cet instant, le fichier servi pour {ecart.entite} {_decision(ecart)} depuis le"
            f" {texte_instant(ecart.depuis)}. La valeur rendue est celle du"
            f" {texte_instant(ecart.valeur_du)}.",
            [ecart.entite],
        )
        for ecart in etat.releves.ecarts(entites, a)
        if ecart.entite not in bloques
    ]
    groupes: dict[tuple[datetime, str, str], list[str]] = {}
    for recul in etat.releves.reculs_actifs(entites, a):
        du = etat.releves.debut_du_passage(recul.du)
        cle = (du, recul.date_source, recul.date_precedente)
        groupes.setdefault(cle, []).append(recul.entite)
    avertissements += [
        avertir(
            CodeAvertissement.RECUL_DE_LA_SOURCE,
            f"À cet instant, la source sert une version plus ancienne de {len(reculees)}"
            f" fichier(s), datée du {date_source}, alors qu'elle avait déjà publié celle du"
            f" {precedente}. Leurs valeurs datent d'avant celles des autres fichiers.",
            reculees,
        )
        for (_, date_source, precedente), reculees in groupes.items()
    ]
    coupe = etat.releves.passage_coupe(entites, a)
    if coupe is not None:
        avertissements.append(
            avertir(
                CodeAvertissement.RELEVE_COUPE,
                f"Cet instant tombe pendant un relevé (du {texte_instant(coupe.debut)} au"
                f" {texte_instant(coupe.fin)}) : certains fichiers sont d'avant leur changement,"
                f" d'autres d'après. Le {texte_instant(coupe.fin)} donne l'état complet.",
            )
        )
    return avertissements


def sur_la_periode(
    etat: Etat, entites: Sequence[str], depuis: datetime, jusqu_a: datetime
) -> list[Brut]:
    """Les reculs de la source qui touchent ``]depuis, jusqu_a]``."""
    groupes: dict[tuple[datetime, datetime | None, str, str], list[str]] = {}
    for recul in etat.releves.reculs_entre(entites, depuis, jusqu_a):
        du = etat.releves.debut_du_passage(recul.du)
        au = (
            etat.releves.debut_du_passage(recul.au)
            if recul.au is not None and recul.au <= jusqu_a
            else None
        )
        cle = (du, au, recul.date_source, recul.date_precedente)
        groupes.setdefault(cle, []).append(recul.entite)
    avertissements = []
    for (du, au, date_source, precedente), reculees in groupes.items():
        fin_du_recul = (
            f"Elle en est sortie le {texte_instant(au)}" if au else "Elle y est encore à la fin"
        )
        avertissements.append(
            avertir(
                CodeAvertissement.RECUL_DE_LA_SOURCE,
                f"Le {texte_instant(du)}, la source est revenue à une version datée du"
                f" {date_source} pour {len(reculees)} fichier(s), après avoir publié celle du"
                f" {precedente}. {fin_du_recul}. Les changements de ces fichiers à ces deux"
                f" instants peuvent n'être qu'un aller et un retour.",
                reculees,
            )
        )
    return avertissements


def _decision(ecart: rl.Ecart) -> str:
    if ecart.decision == Decision.EN_ATTENTE.value:
        return "a perdu beaucoup de lignes et attend une confirmation"
    if ecart.decision == Decision.CONFIRME.value:
        return (
            "a perdu beaucoup de lignes ; il a été confirmé depuis, et ses changements ne sont pas"
            " encore tous appliqués"
        )
    return "est vide ou inexploitable, et il a été écarté"


AUCUN_SIGNALEMENT = avertir(
    CodeAvertissement.AUCUN_SIGNALEMENT,
    "« aucun_signalement » dit que le fichier de disponibilité ne porte aucun signalement pour"
    " cette présentation. Ce n'est pas « disponible ».",
    ["bdpm.disponibilite"],
)
FIN_DE_PUBLICATION = avertir(
    CodeAvertissement.FIN_DE_PUBLICATION,
    "Une ligne retirée du fichier de disponibilité dit que l'ANSM ne publie plus ce signalement."
    " Ce n'est pas une remise à disposition, que l'ANSM publie sous son propre statut.",
    ["bdpm.disponibilite"],
)
PAS_UNE_RECOMMANDATION = avertir(
    CodeAvertissement.PAS_UNE_RECOMMANDATION,
    "Ces spécialités partagent un groupe générique de la BDPM. Cela ne dit pas qu'une substitution"
    " convient à une personne : c'est au médecin ou au pharmacien d'en juger.",
    ["bdpm.generiques"],
)
