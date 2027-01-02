"""L'état que les lectures partagent : les tables ouvertes, les relevés jugés, et leurs refus.

**L'ordre de l'ouverture compte** : les tables d'abord, puis les bilans, puis le manifeste. Une
table ouverte garde son instantané : ce que la chaîne écrit ensuite se voit alors comme un retard
(un bilan dont les événements manquent), jamais comme une réponse à moitié à jour. Aucun verrou
n'est pris, rien n'est écrit : la chaîne sort sans rien faire quand son verrou est tenu, et une
lecture lui ferait sauter une heure.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.compute as pc
from pyiceberg.expressions import BooleanExpression
from pyiceberg.table import Table

from pharmaflux.collecte import manifeste
from pharmaflux.contrats.chargeur import charger_tous
from pharmaflux.contrats.modele import Contrat
from pharmaflux.evenements.rejeu import NOM_ETAT
from pharmaflux.gold.typage import EntiteTypee, typer_etat
from pharmaflux.gold.vues import ENTITES_FICHE
from pharmaflux.lecture import Code, LectureRefusee
from pharmaflux.lecture import releves as rl
from pharmaflux.silver import SilverRefuse
from pharmaflux.silver.entrepot import (
    NOM_CATALOGUE,
    Entrepot,
    allocateur_systeme,
    verifier_contrat,
)
from pharmaflux.silver.etat import filtre_validite, lire_instant
from pharmaflux.silver.expressions import dans, et, inferieur_ou_egal
from pharmaflux.silver.schema import litteral, schema_du_contrat, texte_instant

LIENS_CT = "bdpm.liens_ct"
AVIS = ("bdpm.smr", "bdpm.asmr")
ENTITES = (*ENTITES_FICHE, LIENS_CT)
LONGUEUR_INSTANT = 40
REMEDE = (
    "Lance « pharmaflux evenements » puis « pharmaflux silver construire »,"
    " ou « make rebatir » pour le jeu de démo."
)


@dataclass(frozen=True, slots=True)
class Emplacements:
    """Ce que la couche lit : l'archive, la sortie d'« evenements », l'entrepôt du silver."""

    racine: Path
    sortie: Path
    entrepot: Path

    def signature(self) -> tuple[tuple[int, int, int] | None, ...]:
        """Ce qui change quand la collecte ou la chaîne a écrit : le catalogue du silver, l'état
        des événements (réécrit après chaque bilan), le manifeste."""
        return tuple(
            _trace(chemin)
            for chemin in (
                self.entrepot / NOM_CATALOGUE,
                self.sortie / NOM_ETAT,
                manifeste.chemin_manifeste(self.racine),
            )
        )


def _trace(chemin: Path) -> tuple[int, int, int] | None:
    try:
        statut = chemin.stat()
    except OSError:
        return None
    return statut.st_mtime_ns, statut.st_size, statut.st_ino


@dataclass(slots=True)
class Etat:
    """Un état cohérent : valable tant que la signature des emplacements ne change pas."""

    emplacements: Emplacements
    contrats: dict[str, Contrat]
    tables: dict[str, Table]
    releves: rl.Releves
    ouvertes_au_premier: dict[str, int]  # lignes de l'état initial, par entité
    noms: Any = None  # l'index des dénominations (recherche), bâti à la première demande

    @classmethod
    def ouvrir(cls, emplacements: Emplacements) -> Etat:
        allocateur_systeme()
        contrats = {e: c for e, c in charger_tous().items() if e in ENTITES}
        for present, quoi in (
            (emplacements.racine.is_dir(), "L'archive de la collecte"),
            (emplacements.sortie.is_dir(), "La sortie des événements"),
            ((emplacements.entrepot / NOM_CATALOGUE).is_file(), "L'entrepôt du silver"),
        ):
            if not present:
                raise LectureRefusee(Code.DONNEES_ABSENTES, f"{quoi} est introuvable. {REMEDE}")
        entrepot = Entrepot.ouvrir(emplacements.entrepot)
        tables = {e: t for e in ENTITES if (t := entrepot.table(e)) is not None}
        for entite, table in tables.items():
            try:
                verifier_contrat(table, contrats[entite])
            except SilverRefuse as exc:
                raise LectureRefusee(
                    Code.DONNEES_ILLISIBLES,
                    f"Le silver de {entite} a été bâti avec une autre version de son contrat."
                    f" {REMEDE}",
                ) from exc
        lus = _compter_versions(tables)
        bilans = rl.lire_bilans(emplacements.sortie, tables)
        releves = rl.Releves.replier(manifeste.parcourir(emplacements.racine), list(tables))
        releves.juger(bilans, lus)
        premiers = {
            e: lus.get(retenus[0].archive, (0, 0))[0]
            for e, suite in releves.contenus.items()
            if (retenus := [c for c in suite if c.retenu])
        }
        return cls(emplacements, contrats, tables, releves, premiers)

    # --- la fenêtre et les instants -------------------------------------------------------------

    @property
    def servi(self) -> datetime:
        """La fin du dernier passage complet : rien de plus récent ne sort, nulle part."""
        if not self.releves.servis:
            raise LectureRefusee(
                Code.DONNEES_ABSENTES, f"Aucun relevé n'est encore entièrement appliqué. {REMEDE}"
            )
        return self.releves.passages[self.releves.servis - 1].fin

    def fenetre(self, entites: Iterable[str]) -> rl.Intervalle:
        lues = list(entites)
        absentes = [e for e in lues if e not in self.tables]
        if absentes:
            raise LectureRefusee(
                Code.DONNEES_ABSENTES,
                f"Le silver n'a pas de table pour {', '.join(absentes)}. {REMEDE}",
                {"entites": absentes},
            )
        _ = self.servi  # refuse d'abord si aucun relevé n'est complet
        fenetre = self.releves.fenetre(lues)
        if fenetre is None:
            raise LectureRefusee(
                Code.DONNEES_ABSENTES,
                f"Aucun relevé complet ne couvre {', '.join(lues)}. {REMEDE}",
                {"entites": lues},
            )
        return fenetre

    def instant(self, texte: str | None, fenetre: rl.Intervalle, defaut: datetime) -> datetime:
        """L'instant demandé, ou ``defaut`` ; refusé s'il est illisible ou hors de la fenêtre."""
        if texte is None:
            return defaut
        if len(texte) > LONGUEUR_INSTANT:
            raise LectureRefusee(Code.INSTANT_ILLISIBLE, "Instant illisible : texte trop long.")
        try:
            instant = lire_instant(texte)
        except SilverRefuse as exc:
            raise LectureRefusee(Code.INSTANT_ILLISIBLE, _phrase(str(exc))) from exc
        if not fenetre.debut <= instant <= fenetre.fin:
            debut, fin = texte_instant(fenetre.debut), texte_instant(fenetre.fin)
            raise LectureRefusee(
                Code.HORS_DE_LA_FENETRE,
                f"L'instant {texte_instant(instant)} est hors de la fenêtre connue pour ces"
                f" fichiers : du {debut} au {fin}.",
                {"fenetre": {"debut": debut, "fin": fin}},
            )
        return instant

    def premier_instant(self, entite: str) -> datetime | None:
        """Le début de validité que porte tout l'état initial de ``entite``."""
        return next((c.instant for c in self.releves.contenus[entite] if c.retenu), None)

    # --- lire -----------------------------------------------------------------------------------

    def lire(
        self, entite: str, filtre: BooleanExpression, colonnes: Sequence[str] | None = None
    ) -> pa.Table:
        table = self.tables[entite]
        if colonnes is None:
            return table.scan(row_filter=filtre).to_arrow()
        return table.scan(row_filter=filtre, selected_fields=tuple(colonnes)).to_arrow()

    def types(self, entite: str, brut: pa.Table) -> EntiteTypee:
        return typer_etat(entite, self.contrats[entite], brut)

    def etats(
        self, cis: Sequence[str], a: datetime, entites: Iterable[str]
    ) -> dict[str, EntiteTypee]:
        """Les onze entités typées à ``a``, réduites aux médicaments demandés (§0 A).

        Les vues du gold sont des fonctions de ces lignes : sur un seul CIS, elles rendent la
        même fiche que sur tous. Une entité qui n'est pas dans ``entites`` reste vide, sans être
        lue. Les liens vers les avis ne portent pas de CIS : ils se lisent par leurs dossiers.
        """
        lues = set(entites)
        etats = {}
        for entite in ENTITES_FICHE:
            etats[entite] = self.types(
                entite,
                self.lire(entite, et(filtre_validite(a), dans("code_cis", cis)))
                if entite in lues
                else self._vide(entite),
            )
        dossiers = sorted(
            {
                str(d)
                for e in AVIS
                for d in etats[e].table["code_dossier_has"].to_pylist()
                if d is not None
            }
        )
        etats[LIENS_CT] = self.types(
            LIENS_CT,
            self.lire(LIENS_CT, et(filtre_validite(a), dans("code_dossier_has", dossiers)))
            if dossiers
            else self._vide(LIENS_CT),
        )
        return etats

    def _vide(self, entite: str) -> pa.Table:
        return schema_du_contrat(self.contrats[entite]).empty_table()

    def observations(
        self, cis: Sequence[str]
    ) -> dict[str, tuple[datetime, datetime | None, list[tuple[datetime, datetime | None]]]]:
        """Chaque CIS déjà vu : première observation, fin de la dernière (None : encore cité),
        et toutes ses périodes, tous fichiers confondus, jusqu'à l'instant servi."""
        servi = self.servi
        periodes: dict[str, list[tuple[datetime, datetime | None]]] = {}
        for entite in ENTITES_FICHE:
            if entite not in self.tables:
                continue
            lues = self.lire(
                entite,
                et(dans("code_cis", cis), inferieur_ou_egal("debut_validite", litteral(servi))),
                ("code_cis", "debut_validite", "fin_validite"),
            )
            for code, debut, fin in zip(
                *(lues[c].to_pylist() for c in ("code_cis", "debut_validite", "fin_validite")),
                strict=True,
            ):
                fin = None if fin is None or fin > servi else fin
                periodes.setdefault(str(code), []).append((debut, fin))
        return {
            code: (
                min(debut for debut, _ in vues),
                None if any(fin is None for _, fin in vues) else max(f for _, f in vues if f),
                vues,
            )
            for code, vues in periodes.items()
        }


def _compter_versions(tables: dict[str, Table]) -> dict[str, rl.Comptes]:
    """Par archive, les versions ouvertes et fermées que le silver porte (deux colonnes lues)."""
    ouvertes: Counter[str] = Counter()
    fermees: Counter[str] = Counter()
    for table in tables.values():
        lues = table.scan(selected_fields=("archive_ouverture", "archive_fermeture")).to_arrow()
        for colonne, comptes in (("archive_ouverture", ouvertes), ("archive_fermeture", fermees)):
            valeurs, nombres = pc.value_counts(lues[colonne]).flatten()
            for archive, nombre in zip(valeurs.to_pylist(), nombres.to_pylist(), strict=True):
                if archive is not None and nombre is not None:
                    comptes[archive] += nombre
    return {a: (ouvertes[a], fermees[a]) for a in ouvertes.keys() | fermees.keys()}


def _phrase(message: str) -> str:
    return message[:1].upper() + message[1:] + ("" if message.endswith(".") else ".")
