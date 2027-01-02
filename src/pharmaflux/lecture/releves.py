"""Ce que la collecte a relevé, ce que la chaîne en a fait, et l'instant que l'on peut servir.

L'unité est le **passage de collecte** : onze fichiers relevés en vingt secondes, chacun à son
instant. Servir un instant pris au milieu montrerait les spécialités d'après et les avis d'avant.
Un relevé vaut donc pour tout son passage, et l'on sert la fin d'un passage entier.

**Un passage est complet** quand chacune de ses archives a un verdict (son bilan, écrit par
``evenements``) et que chaque événement des archives retenues est dans sa table. Cela se vérifie
par un **compte** : les versions que l'archive a ouvertes et fermées dans le silver, contre ce que
son bilan annonce. Une date ne suffirait pas : les lots d'un même fichier portent le même instant,
et la table paraît à jour dès le premier. L'instant servi s'arrête avant le premier passage
incomplet (addendum 1, question 6).

**Une exception : l'archive confirmée après coup.** Le garde-fou de volume la met en attente, puis
la confirme une heure plus tard, et ses événements portent son ancien instant. Le passage était déjà
servi pour les autres fichiers. Tant que le silver ne les a pas tous, elle arrête donc la fenêtre de
son fichier, comme quand elle attendait, et jamais l'instant des autres : un instant servi pour un
fichier ne recule pas.

**La fenêtre d'une entité** va de sa première archive retenue au dernier relevé de son dernier
contenu **retenu** (question 2). Derrière un fichier vide, écarté par le garde-fou de volume, un
relevé « inchangé » ne prouve rien de la valeur gardée.

**Un recul** : tant que la date affichée d'un fichier est antérieure à la plus récente déjà vue
pour lui, la source sert une version plus ancienne (question 1).

Ce module ne lit que le manifeste, les bilans et des comptes : pas de PyArrow ici.
"""

from __future__ import annotations

import json
from array import array
from bisect import bisect_right
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from pharmaflux.collecte.manifeste import Enregistrement, Statut
from pharmaflux.evenements.rejeu import DOSSIER_BILANS, DOSSIER_EVENEMENTS
from pharmaflux.evenements.volume import Decision

RETENUES = frozenset({Decision.RETENU.value, Decision.CONFIRME.value})
_BLOC = 1 << 20

# Archive → (versions ouvertes, versions fermées) : annoncées par un bilan, ou lues du silver.
type Comptes = tuple[int, int]


@dataclass(frozen=True, slots=True)
class Bilan:
    """Le verdict d'une archive, et ce que ses événements doivent avoir écrit dans le silver."""

    entite: str
    archive: str
    instant: datetime
    decision: str
    attendus: Comptes | None  # None : le fichier d'événements annoncé manque


@dataclass(slots=True)
class Contenu:
    """Un contenu servi par la source : une archive, son verdict, et les relevés qui l'ont revu."""

    archive: str
    instant: datetime
    empreinte: str | None
    passage: int
    bilan: Bilan | None = None
    retenu: bool = False  # sa valeur se sert : fixé par ``Releves.juger``
    releves: array[int] = field(default_factory=lambda: array("l"))  # les passages, croissants
    dates: list[tuple[datetime, str]] = field(default_factory=list)  # date affichée, à ses bascules


@dataclass(frozen=True, slots=True)
class Passage:
    identifiant: str
    debut: datetime
    fin: datetime
    entites: int  # entités suivies qui y ont une ligne


@dataclass(frozen=True, slots=True)
class Recul:
    """Une période où la source a servi une version plus ancienne que celle déjà vue."""

    entite: str
    du: datetime
    au: datetime | None  # None : toujours en cours au dernier relevé
    date_source: str
    date_precedente: str

    def touche(self, apres: datetime, jusqu_a: datetime) -> bool:
        """Commence ou court encore dans ``]apres, jusqu_a]``."""
        return self.du <= jusqu_a and (self.au is None or self.au > apres)


@dataclass(frozen=True, slots=True)
class Ecart:
    """À un instant, le fichier servi a été écarté (vide), attend une confirmation, ou vient d'être
    confirmé sans être encore entièrement appliqué."""

    entite: str
    depuis: datetime
    decision: str  # ``Decision`` : écarté, en attente ou confirmé
    valeur_du: datetime  # l'archive retenue dont la valeur est gardée


@dataclass(frozen=True, slots=True)
class Retard:
    """Le premier passage incomplet : pourquoi l'instant servi s'arrête avant lui."""

    passage: str
    debut: datetime
    motifs: tuple[tuple[str, str], ...]  # (entité, raison)


@dataclass(frozen=True, slots=True)
class Intervalle:
    """Une fenêtre : les deux bornes y sont."""

    debut: datetime
    fin: datetime


def _plancher(iso: str) -> datetime:
    """L'instant du manifeste, en UTC, à la seconde inférieure : la précision du silver."""
    instant = datetime.fromisoformat(iso)
    if instant.tzinfo is None:
        instant = instant.replace(tzinfo=UTC)
    return instant.astimezone(UTC).replace(microsecond=0)


@dataclass(slots=True)
class _PassageLu:
    identifiant: str
    debut: datetime
    fin: datetime
    entites: set[str] = field(default_factory=set)


@dataclass(slots=True)
class Releves:
    """Le manifeste replié : les passages, et pour chaque entité la suite de ses contenus."""

    entites: tuple[str, ...]
    passages: list[Passage]
    contenus: dict[str, list[Contenu]]
    servis: int = 0  # les passages[:servis] sont complets, et finis avant le premier incomplet
    retard: Retard | None = None
    en_cours: str | None = None  # le dernier passage, tant que la collecte y tourne
    reculs: dict[str, list[Recul]] = field(default_factory=dict)

    # --- construire -----------------------------------------------------------------------------

    @classmethod
    def replier(cls, lignes: Iterable[Enregistrement], entites: Sequence[str]) -> Releves:
        """Le manifeste lu une fois, en flux : on garde les archives et les passages."""
        suivies = frozenset(entites)
        passages: list[_PassageLu] = []
        rangs: dict[str, int] = {}
        contenus: dict[str, list[Contenu]] = {entite: [] for entite in entites}
        for ligne in lignes:
            entite = ligne.identifiant
            if entite is None or entite not in suivies:
                continue
            debut, fin = _plancher(ligne.debut), _plancher(ligne.fin)
            rang = rangs.get(ligne.passage_id)
            if rang is None:
                rang = rangs[ligne.passage_id] = len(passages)
                passages.append(_PassageLu(ligne.passage_id, debut, fin))
            passage = passages[rang]
            passage.debut, passage.fin = min(passage.debut, debut), max(passage.fin, fin)
            passage.entites.add(entite)
            suite = contenus[entite]
            if ligne.chemin_archive:
                suite.append(
                    Contenu(ligne.chemin_archive, debut, ligne.empreinte_comparaison, rang)
                )
            elif not suite or not _revoit(ligne, suite[-1]):
                continue  # erreur de téléchargement, ou contenu reçu mais pas archivé
            contenu = suite[-1]
            contenu.releves.append(rang)
            date = ligne.date_source_affichee
            if date and (not contenu.dates or contenu.dates[-1][1] != date):
                contenu.dates.append((debut, date))
        return cls(
            entites=tuple(entites),
            passages=[Passage(p.identifiant, p.debut, p.fin, len(p.entites)) for p in passages],
            contenus=contenus,
        )

    def juger(self, bilans: Mapping[str, Bilan], lus: Mapping[str, Comptes]) -> None:
        """Rapproche chaque archive de son bilan et du silver ; fixe l'instant servi et les reculs.

        ``lus`` : pour chaque archive, les versions qu'elle a ouvertes et fermées dans le silver.
        Les tables ont été ouvertes **avant** que les bilans et le manifeste soient lus : ce qui
        s'est écrit entre-temps se voit comme un retard, jamais comme des données complètes.
        """
        motifs: dict[int, list[tuple[str, str]]] = {}
        au_manifeste: set[str] = set()
        arrets: dict[str, datetime] = {}  # entité → sa première archive confirmée pas appliquée

        def arreter(bilan: Bilan | None) -> bool:
            """Une confirmation pas encore appliquée n'arrête que son fichier."""
            if bilan is None or bilan.decision != Decision.CONFIRME.value:
                return False
            arrets[bilan.entite] = min(arrets.get(bilan.entite, bilan.instant), bilan.instant)
            return True

        for entite, suite in self.contenus.items():
            for contenu in suite:
                contenu.bilan = bilans.get(contenu.archive)
                au_manifeste.add(contenu.archive)
                manque = _manque(contenu.bilan, lus.get(contenu.archive, (0, 0)))
                if manque is not None and not arreter(contenu.bilan):
                    motifs.setdefault(contenu.passage, []).append((entite, manque))
        retards = [
            Retard(self.passages[i].identifiant, self.passages[i].debut, tuple(sorted(raisons)))
            for i, raisons in motifs.items()
        ]
        # Une archive que le manifeste ne connaît pas (la collecte coupée juste après l'avoir
        # écrite) : ses événements comptent aussi, à son propre instant.
        for archive, bilan in bilans.items():
            if archive in au_manifeste:
                continue
            manque = _manque(bilan, lus.get(archive, (0, 0)))
            if manque is not None and not arreter(bilan):
                raison = ((bilan.entite, manque),)
                retards.append(Retard("hors manifeste", bilan.instant, raison))
        self.retard = min(retards, key=lambda r: r.debut, default=None)
        borne = self.retard.debut if self.retard else None
        if self.passages and self._collecte_en_cours():
            dernier = self.passages[-1]
            self.en_cours = dernier.identifiant
            borne = dernier.debut if borne is None else min(borne, dernier.debut)
        self.servis = 0
        for passage in self.passages:
            if borne is not None and passage.fin >= borne:
                break
            self.servis += 1
        for entite, suite in self.contenus.items():
            arret = arrets.get(entite)
            for contenu in suite:  # après l'arrêt, rien ne se sert par-dessus le trou
                contenu.retenu = (
                    contenu.bilan is not None
                    and contenu.bilan.decision in RETENUES
                    and (arret is None or contenu.instant < arret)
                )
        self.reculs = {entite: _reculs(entite, suite) for entite, suite in self.contenus.items()}

    def _collecte_en_cours(self) -> bool:
        """Le dernier passage n'a pas relevé toutes les entités, et rien n'en a été traité : la
        collecte tourne encore, ou a été coupée. Le servir ferait reculer l'instant servi quand un
        fichier suivant change. Une archive déjà jugée dit que le passage est fini : la chaîne part
        après lui (un passage partiel, lancé à la main sur quelques fichiers)."""
        dernier = len(self.passages) - 1
        return self.passages[dernier].entites < len(self.entites) and not any(
            contenu.passage == dernier and contenu.bilan is not None
            for suite in self.contenus.values()
            for contenu in suite[-1:]
        )

    # --- interroger -----------------------------------------------------------------------------

    def fenetre(self, entites: Iterable[str]) -> Intervalle | None:
        """La fenêtre commune à ``entites`` ; None si l'une d'elles n'a rien de retenu et servi."""
        debuts, fins = [], []
        for entite in entites:
            retenus = [
                c for c in self.contenus.get(entite, []) if c.retenu and c.passage < self.servis
            ]
            if not retenus:
                return None
            dernier = retenus[-1].releves
            vus = bisect_right(dernier, self.servis - 1)
            debuts.append(retenus[0].instant)
            fins.append(self.passages[dernier[vus - 1]].fin)
        if not debuts or max(debuts) > min(fins):
            return None
        return Intervalle(max(debuts), min(fins))

    def ecarts(self, entites: Iterable[str], a: datetime) -> list[Ecart]:
        """Les entités dont le fichier servi à ``a`` n'est pas celui dont la valeur est gardée."""
        trouves = []
        for entite in entites:
            suite = [c for c in self.contenus.get(entite, []) if c.instant <= a]
            if not suite or suite[-1].retenu:
                continue
            retenus = [c for c in suite if c.retenu]
            if not retenus:
                continue
            apres = suite[suite.index(retenus[-1]) + 1 :]
            decisions = [c.bilan.decision for c in apres if c.bilan is not None]
            decision = (
                Decision.CONFIRME.value  # retenue sans être servie : sa confirmation s'applique
                if RETENUES.intersection(decisions)
                else decisions[-1]
            )
            trouves.append(Ecart(entite, apres[0].instant, decision, retenus[-1].instant))
        return trouves

    def bloques(self, entites: Iterable[str]) -> list[Ecart]:
        """Les entités dont le dernier contenu servi n'est pas retenu : leur fenêtre s'est
        arrêtée, et avec elle celle d'une lecture qui les compte."""
        if not self.servis:
            return []
        return self.ecarts(entites, self.passages[self.servis - 1].fin)

    def reculs_actifs(self, entites: Iterable[str], a: datetime) -> list[Recul]:
        return [
            r
            for e in entites
            for r in self.reculs.get(e, [])
            if r.du <= a and (r.au is None or r.au > a)
        ]

    def reculs_entre(
        self, entites: Iterable[str], apres: datetime, jusqu_a: datetime
    ) -> list[Recul]:
        return [r for e in entites for r in self.reculs.get(e, []) if r.touche(apres, jusqu_a)]

    def debut_du_passage(self, instant: datetime) -> datetime:
        """Le départ du passage qui contient ``instant`` : ses fichiers se disent ensemble."""
        rang = bisect_right(self.passages, instant, key=lambda p: p.debut) - 1
        return self.passages[max(rang, 0)].debut

    def passage_coupe(self, entites: Iterable[str], a: datetime) -> Passage | None:
        """Le passage que ``a`` coupe en deux : un fichier y a encore changé après ``a``."""
        rang = bisect_right(self.passages, a, key=lambda p: p.debut) - 1
        if rang < 0 or a >= self.passages[rang].fin:
            return None
        for entite in entites:
            for contenu in self.contenus.get(entite, []):
                if contenu.passage == rang and contenu.retenu and contenu.instant > a:
                    return self.passages[rang]
        return None

    def date_affichee(self, entite: str, a: datetime) -> str | None:
        """La date que la source affichait pour le contenu retenu de ``entite`` à ``a``."""
        retenus = [c for c in self.contenus.get(entite, []) if c.retenu and c.instant <= a]
        if not retenus:
            return None
        dates = [date for instant, date in retenus[-1].dates if instant <= a]
        return dates[-1] if dates else None


def _revoit(ligne: Enregistrement, contenu: Contenu) -> bool:
    """La ligne a revu ``contenu`` : même empreinte reçue, ou « non modifié » (304)."""
    if ligne.statut == Statut.NON_MODIFIE_304:
        return True
    return (
        ligne.vaut_collecte
        and ligne.empreinte_comparaison is not None
        and ligne.empreinte_comparaison == contenu.empreinte
    )


def _manque(bilan: Bilan | None, lus: Comptes) -> str | None:
    """Ce qui manque à une archive pour être complète ; None si rien ne manque."""
    if bilan is None:
        return "son relevé n'est pas encore traité"
    if bilan.decision not in RETENUES:
        return None  # écartée, ou en attente : elle n'a aucun événement
    if bilan.attendus is None:
        return "son fichier d'événements manque"
    if bilan.attendus != lus:
        ouvertures, fermetures = bilan.attendus
        return (
            f"ses changements ne sont pas tous appliqués ({lus[0]} version(s) ouverte(s) sur"
            f" {ouvertures}, {lus[1]} fermée(s) sur {fermetures})"
        )
    return None


def _reculs(entite: str, suite: Sequence[Contenu]) -> list[Recul]:
    """Les périodes où la date affichée est antérieure à la plus récente déjà vue.

    Seuls les contenus retenus comptent : un fichier écarté ne change pas la valeur servie.
    """
    reculs: list[Recul] = []
    plus_recente: str | None = None
    ouvert: Recul | None = None
    for instant, date in (d for contenu in suite if contenu.retenu for d in contenu.dates):
        if ouvert is not None:
            reculs.append(
                Recul(entite, ouvert.du, instant, ouvert.date_source, ouvert.date_precedente)
            )
            ouvert = None
        if plus_recente is not None and date < plus_recente:
            ouvert = Recul(entite, instant, None, date, plus_recente)
        else:
            plus_recente = date
    if ouvert is not None:
        reculs.append(ouvert)
    return reculs


def lire_bilans(sortie: Path, entites: Iterable[str]) -> dict[str, Bilan]:
    """Le verdict de chaque archive lue par ``evenements``, et les versions qu'elle annonce.

    Une ``creee`` ouvre une version, une ``supprimee`` en ferme une, une ``modifiee`` fait les
    deux. Le premier instantané d'un fichier n'a pas d'écart dans son bilan : ses événements se
    comptent dans son fichier, une ligne chacun.
    """
    bilans: dict[str, Bilan] = {}
    for entite in entites:
        dossier = sortie / DOSSIER_BILANS / entite
        if not dossier.is_dir():
            continue
        for chemin in sorted(dossier.glob("*.json")):
            if chemin.name.startswith("."):
                continue  # une écriture en cours
            brut = json.loads(chemin.read_text(encoding="utf-8"))
            archive, decision, ecart = str(brut["archive"]), str(brut["decision"]), brut["ecart"]
            attendus: Comptes | None = (0, 0)
            if decision in RETENUES:
                fichier = sortie / DOSSIER_EVENEMENTS / entite / f"{chemin.stem}.jsonl"
                if not fichier.is_file():
                    attendus = None
                elif ecart is None:
                    attendus = (_compter_lignes(fichier), 0)
                else:
                    comptes = ecart["evenements"]
                    modifiees = int(comptes.get("modifiee", 0))
                    attendus = (
                        int(comptes.get("creee", 0)) + modifiees,
                        int(comptes.get("supprimee", 0)) + modifiees,
                    )
            instant = datetime.strptime(chemin.stem.partition("__")[0], "%Y%m%dT%H%M%SZ")
            instant = instant.replace(tzinfo=UTC)
            bilans[archive] = Bilan(entite, archive, instant, decision, attendus)
    return bilans


def _compter_lignes(chemin: Path) -> int:
    """Les lignes d'un fichier, bloc par bloc : le premier instantané pèse jusqu'à 50 Mo."""
    nombre = 0
    with chemin.open("rb") as flux:
        while bloc := flux.read(_BLOC):
            nombre += bloc.count(b"\n")
    return nombre
