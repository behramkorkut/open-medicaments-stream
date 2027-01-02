"""Un petit dérivé bâti pas à pas pour les tests de la couche de lecture (mission 12).

La collecte est la vraie (``executer_passage`` sur les fixtures, sans réseau), les événements aussi
(``rejeu.executer``, en reprise), et le silver s'écrit par la même ``appliquer_lot`` que la chaîne.
Seul l'ordre est tenu par le test : il peut s'arrêter entre deux étapes, n'appliquer qu'une partie
d'un fichier d'événements, ou en laisser un de côté, comme le ferait la file des échecs.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from pharmaflux.collecte.catalogue import CATALOGUE, Entree
from pharmaflux.contrats.chargeur import charger_tous
from pharmaflux.evenements import rejeu
from pharmaflux.evenements.schema import Evenement
from pharmaflux.lecture.etat import Emplacements
from pharmaflux.lecture.lecteur import Lecteur
from pharmaflux.silver.application import appliquer_lot
from pharmaflux.silver.entrepot import ORIGINE_FICHIERS, Entrepot
from tests.conftest import Horloge, ServeurSimule, entree

BDPM = [e for e in CATALOGUE if e.source == "bdpm"]
PAGE = next(e for e in BDPM if e.extension == ".html")


@dataclass
class Banc:
    racine: Path
    derive: Path
    serveur: ServeurSimule
    horloge: Horloge
    lancer: Callable[..., object]
    appliques: dict[str, set[str]] = field(default_factory=dict)  # entité → événements appliqués

    @property
    def sortie(self) -> Path:
        return self.derive / "evenements"

    @property
    def lakehouse(self) -> Path:
        return self.derive / "lakehouse"

    def lecteur(self) -> Lecteur:
        return Lecteur(
            Emplacements(self.racine, self.sortie, self.lakehouse), sonde_index=lambda: None
        )

    # --- la source ------------------------------------------------------------------------------

    def contenu(self, identifiant: str) -> bytes:
        return self.serveur._derniere(entree(identifiant).url)[1]

    def servir(self, identifiant: str, contenu: bytes) -> None:
        self.serveur.remplacer_contenu(entree(identifiant).url, contenu)

    def remplacer(self, identifiant: str, avant: bytes, apres: bytes) -> None:
        contenu = self.contenu(identifiant)
        assert contenu.count(avant) == 1, (identifiant, avant, contenu.count(avant))
        self.servir(identifiant, contenu.replace(avant, apres))

    def retirer(self, identifiant: str, *debuts: bytes) -> None:
        """Retire les lignes qui commencent ainsi."""
        gardees = [
            ligne
            for ligne in self.contenu(identifiant).splitlines(keepends=True)
            if not ligne.startswith(debuts)
        ]
        self.servir(identifiant, b"".join(gardees))

    def afficher(self, identifiant: str, date: str) -> None:
        """La date que la page de téléchargement affiche pour ce fichier (JJ/MM/AAAA)."""
        page = self.serveur._derniere(PAGE.url)[1]
        marque = "Date de mise à jour : ".encode()
        lien = page.index(f"/download/file/{entree(identifiant).fichier}".encode())
        debut = page.index(marque, lien) + len(marque)
        self.serveur.remplacer_contenu(
            PAGE.url, page[:debut] + date.encode() + page[debut + len(date) :]
        )

    # --- la chaîne, étape par étape -------------------------------------------------------------

    def collecter(self, entrees: Sequence[Entree] = BDPM, *, minutes: int = 60) -> None:
        self.horloge.avancer(minutes=minutes)
        self.lancer(entrees)

    def evenements(self) -> None:
        contrats = charger_tous()
        rapport = rejeu.executer(self.racine, self.sortie, contrats, list(contrats), reprendre=True)
        assert rapport.code_sortie == 0

    def en_attente_d_application(self, entite: str) -> list[Evenement]:
        faits = self.appliques.setdefault(entite, set())
        return [e for e in rejeu.lire_evenements(self.sortie, entite) if e.id not in faits]

    def silver(
        self,
        entites: Iterable[str] | None = None,
        *,
        au_plus: int | None = None,
        sauf: Iterable[str] = (),
    ) -> None:
        """Applique les événements qui manquent : ceux de ``entites`` seulement, ``au_plus`` par
        entité, sans ceux de ``sauf`` (par identifiant)."""
        contrats, ecartes = charger_tous(), set(sauf)
        entrepot = Entrepot.ouvrir_ou_creer(self.lakehouse)
        for entite in contrats if entites is None else entites:
            a_faire = [e for e in self.en_attente_d_application(entite) if e.id not in ecartes]
            if not a_faire:
                continue
            table = entrepot.table(entite) or entrepot.creer_table(
                contrats[entite], ORIGINE_FICHIERS
            )
            lot = a_faire[:au_plus]
            appliquer_lot(table, lot)
            self.appliques[entite] |= {e.id for e in lot}

    def passer(self) -> None:
        """Une heure de la chaîne : la collecte, les événements, le silver."""
        self.collecter()
        self.evenements()
        self.silver()


def tous_les_changements(banc: Banc) -> dict[str, tuple[str, str]]:
    """Identifiant → (entité, type), d'après les fichiers d'événements, hors état initial."""
    return {
        e.id: (entite, e.type.value)
        for entite in charger_tous()
        for e in rejeu.lire_evenements(banc.sortie, entite)
        if not e.etat_initial
    }
