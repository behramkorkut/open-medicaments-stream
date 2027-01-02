"""Les réponses de la couche de lecture : le contrat que l'API et le MCP partagent.

Une même **enveloppe** partout : les données, l'instant qu'elles décrivent, la fenêtre connue, la
table des sources, les avertissements et la suite. Chaque ligne renvoie par un numéro à la table
``sources`` de sa réponse : le fichier, la date qu'il affichait, et depuis quand la valeur est
observée. Un texte venu d'une source ne sort jamais ailleurs que dans ``donnees`` ; nos phrases sont
dans ``avertissements``.

Les instants sont en UTC à la seconde (``…Z``), les dates en ``AAAA-MM-JJ``, les identifiants et les
prix en chaînes. Une valeur nulle est vide dans la source, ou illisible : ``illisibles`` les nomme.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


class Modele(BaseModel):
    """Aucun champ inattendu : un écart entre le code et le contrat casse, il ne passe pas."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class CodeAvertissement(StrEnum):
    """Les avertissements, sous un nom stable."""

    DONNEES_EN_RETARD = "donnees_en_retard"
    FENETRE_ARRETEE = "fenetre_arretee"
    VALEUR_GARDEE = "valeur_gardee"
    RECUL_DE_LA_SOURCE = "recul_de_la_source"
    RELEVE_COUPE = "releve_coupe"
    AUCUN_SIGNALEMENT = "aucun_signalement"
    FIN_DE_PUBLICATION = "fin_de_publication"
    PAS_UNE_RECOMMANDATION = "pas_une_recommandation"
    RECHERCHE_SANS_RESULTAT = "recherche_sans_resultat"
    MEDICAMENTS_INCONNUS = "medicaments_inconnus"
    PAGE_HAS_POSTERIEURE = "page_has_posterieure"
    PAGES_HAS_ILLISIBLES = "pages_has_illisibles"
    VALEURS_TRONQUEES = "valeurs_tronquees"
    CARACTERES_INVISIBLES = "caracteres_invisibles"


NumeroDeSource = Annotated[int, Field(description="Le numéro d'une ligne de « sources ».")]
Instant = Annotated[str, Field(description="Un instant UTC à la seconde : 2026-12-25T01:17:28Z.")]
Illisibles = Annotated[
    list[str],
    Field(description="Les colonnes que la source a remplies de façon illisible, laissées vides."),
]


class Source(Modele):
    numero: int
    entite: str = Field(description="L'entité du projet : bdpm.presentations, has.avis…")
    fichier: str = Field(description="Le fichier publié par la source.")
    date_source: str | None = Field(
        description="La date que la source affichait pour ce fichier, quand elle en affiche une."
    )
    observee_depuis: str | None = Field(
        description="Le début de la dernière observation continue de la valeur : une valeur"
        " disparue puis revenue repart de son retour. Nul quand le constat porte sur une absence."
    )
    des_le_premier_releve: bool = Field(
        description="Vrai : la valeur était là au premier relevé. Elle peut être plus ancienne."
    )


class Fenetre(Modele):
    """Ce que la plateforme connaît, bornes comprises, pour les fichiers que la réponse a lus."""

    debut: Instant
    fin: Instant


class Avertissement(Modele):
    code: CodeAvertissement
    texte: str
    entites: list[str] = Field(description="Les entités concernées ; vide si toutes.")


class Troncature(Modele):
    chemin: str = Field(description="Où, dans « donnees ».")
    taille_d_origine: int = Field(description="En caractères.")


class Enveloppe(Modele):
    """Ce que toute réponse porte, autour de ses données."""

    instant_des_donnees: Instant = Field(
        description="L'instant que les données décrivent. Pour les changements, c'est la borne"
        " haute : la rendre comme « depuis » reprend la lecture sans trou ni doublon."
    )
    fenetre: Fenetre
    sources: list[Source]
    avertissements: list[Avertissement]
    troncatures: list[Troncature]
    suite: str | None = Field(
        description="À rendre avec les mêmes paramètres pour lire la suite ; nul à la fin."
    )


class Medicament(Modele):
    code_cis: str
    denomination: str | None = Field(
        description="Nulle si le médicament est absent du référentiel des spécialités."
    )
    present: bool = Field(description="Faux : il a quitté le référentiel ; c'est son dernier nom.")
    source: NumeroDeSource | None


class Observation(Modele):
    """Quand un médicament a été vu, tous fichiers confondus."""

    premiere: Instant
    derniere: str | None = Field(description="Nul : il est encore cité.")


# --- la fiche ----------------------------------------------------------------------------------


class Identite(Modele):
    denomination: str | None
    forme_pharmaceutique: str | None
    voies_administration: list[str] | None
    statut_amm: str | None
    type_procedure_amm: str | None
    etat_commercialisation: str | None
    date_amm: str | None
    statut_bdm: str | None
    numero_autorisation_europeenne: str | None
    titulaires: list[str] | None
    surveillance_renforcee: bool | None
    illisibles: Illisibles
    source: NumeroDeSource


class Mitm(Modele):
    """Le médicament est d'intérêt thérapeutique majeur, d'après la liste de l'ANSM."""

    code_atc: str | None
    date_publication_mitm: str | None
    illisibles: Illisibles
    source: NumeroDeSource


class Presentation(Modele):
    code_cip13: str | None
    code_cip7: str | None
    libelle_presentation: str | None
    statut_administratif: str | None
    etat_commercialisation: str | None
    date_declaration_commercialisation: str | None
    agrement_collectivites: str | None
    taux_remboursement: list[str] | None
    prix_medicament: str | None = Field(description="En euros, hors honoraires de dispensation.")
    prix_public: str | None = Field(description="En euros, honoraires de dispensation compris.")
    honoraires_dispensation: str | None
    indications_remboursement: str | None
    illisibles: Illisibles
    source: NumeroDeSource


class Composant(Modele):
    designation_element: str | None
    code_substance: str | None
    denomination_substance: str | None
    dosage: str | None
    reference_dosage: str | None
    nature_composant: str | None
    numero_liaison: int | None
    illisibles: Illisibles
    source: NumeroDeSource


class GroupeGenerique(Modele):
    identifiant_groupe: str | None
    libelle_groupe: str | None
    type_generique: str | None
    numero_tri: int | None
    illisibles: Illisibles
    source: NumeroDeSource


class Condition(Modele):
    condition: str | None
    illisibles: Illisibles
    source: NumeroDeSource


class PageHas(Modele):
    """La page d'un avis sur le site de la HAS, telle que nous l'avons collectée : son titre et
    ses dates, pas son texte."""

    titre: str
    date_avis: str
    mise_en_ligne: str
    mise_a_jour: str | None
    collectee_le: Instant
    source: NumeroDeSource


class LienAvis(Modele):
    url: str
    page: PageHas | None = Field(description="Nulle si la page n'est pas dans nos archives.")
    source: NumeroDeSource


class _Avis(Modele):
    code_dossier_has: str | None
    motif_evaluation: str | None
    date_avis: str | None
    liens: list[LienAvis]
    occurrences: int = Field(description="Combien de fois le fichier répète cette ligne.")
    illisibles: Illisibles
    source: NumeroDeSource


class AvisSmr(_Avis):
    """Un avis sur le service médical rendu."""

    valeur_smr: str | None
    libelle_smr: str | None


class AvisAsmr(_Avis):
    """Un avis sur l'amélioration du service médical rendu."""

    valeur_asmr: str | None
    libelle_asmr: str | None


EtatSignalement = Annotated[
    Literal["declare", "fin_de_publication", "aucun_signalement"],
    Field(
        description="declare : l'ANSM publie un signalement. fin_de_publication : elle en publiait"
        " un et l'a retiré, ce n'est pas une remise à disposition. aucun_signalement : le fichier"
        " n'en porte aucun, ce n'est pas « disponible »."
    ),
]


class Disponibilite(Modele):
    """Une présentation et un signalement de l'ANSM (ou son absence)."""

    code_cip13: str | None
    libelle_presentation: str | None
    etat_signalement: EtatSignalement
    code_statut: str | None
    libelle_statut: str | None
    date_debut: str | None
    date_mise_a_jour: str | None
    date_remise_a_disposition: str | None
    lien_ansm: str | None
    portee: Literal["presentation", "specialite"] | None = Field(
        description="Ce que le signalement vise : cette présentation, ou toute la spécialité."
    )
    debut_a_venir: bool | None = Field(description="Vrai : annoncé, pas encore commencé.")
    fin_publication: str | None = Field(
        description="L'instant où le signalement a quitté le fichier."
    )
    presentation_connue: bool | None
    occurrences: int | None
    illisibles: Illisibles
    source: NumeroDeSource


class InfoImportante(Modele):
    """Une information de l'ANSM en cours à l'instant lu. Le texte garde son balisage HTML."""

    date_debut: str | None
    date_fin: str | None
    texte_et_lien: str | None
    illisibles: Illisibles
    source: NumeroDeSource


class Section(StrEnum):
    """Les sections d'une fiche, dans l'ordre où elles se rendent."""

    IDENTITE = "identite"
    MITM = "mitm"
    DISPONIBILITE = "disponibilite"
    PRESENTATIONS = "presentations"
    COMPOSITION = "composition"
    GROUPES_GENERIQUES = "groupes_generiques"
    CONDITIONS_PRESCRIPTION = "conditions_prescription"
    AVIS_SMR = "avis_smr"
    AVIS_ASMR = "avis_asmr"
    INFOS_IMPORTANTES = "infos_importantes"


class Fiche(Modele):
    """Ce que l'on savait d'un médicament à un instant. Une section nulle n'est pas rendue ici
    (pas demandée, ou dans une autre page) ; une liste vide n'a rien dans la source."""

    code_cis: str
    denomination: str | None
    present: bool = Field(
        description="Faux : aucun fichier ne citait ce médicament à cet instant ; « observation »"
        " dit quand il l'a été."
    )
    dans_referentiel: bool = Field(
        description="Le médicament est dans le fichier des spécialités à cet instant."
    )
    observation: Observation | None = Field(description="Donnée quand « present » est faux.")
    identite: Identite | None
    mitm: Mitm | None = Field(description="Nul aussi quand le médicament n'est pas sur la liste.")
    disponibilite: list[Disponibilite] | None
    presentations: list[Presentation] | None
    composition: list[Composant] | None
    groupes_generiques: list[GroupeGenerique] | None
    conditions_prescription: list[Condition] | None
    avis_smr: list[AvisSmr] | None
    avis_asmr: list[AvisAsmr] | None
    infos_importantes: list[InfoImportante] | None
    sections_restantes: list[Section] = Field(
        description="Les sections demandées qui ne sont pas entières ici : lire « suite »."
    )


class ReponseFiche(Enveloppe):
    donnees: Fiche


# --- les changements et l'historique -----------------------------------------------------------

type Valeurs = dict[str, str | None]


class TypeChangement(StrEnum):
    CREEE = "creee"
    MODIFIEE = "modifiee"
    SUPPRIMEE = "supprimee"


class Rapprochement(Modele):
    """Une ligne retirée et une ligne ajoutée au même instant, de même clé, qui se répondent sans
    ambiguïté : sans doute une réécriture. Le type de chaque changement reste celui du fichier."""

    id: str
    champs_differents: list[str]


class Changement(Modele):
    """Une ligne apparue, modifiée ou disparue. Les valeurs sont celles du fichier, en chaînes."""

    id: str = Field(description="L'identifiant de l'événement, stable d'une lecture à l'autre.")
    instant: Instant
    entite: str
    type: TypeChangement
    code_cis: str | None = Field(
        description="Après le changement, ou avant si la ligne a disparu. Nul pour bdpm.liens_ct,"
        " qui n'en porte pas."
    )
    codes_cis_lies: list[str] | None = Field(
        description="Pour bdpm.liens_ct : les médicaments dont un avis porte ce dossier."
    )
    cle: Valeurs
    avant: Valeurs | None
    apres: Valeurs | None
    champs_modifies: list[str]
    rapprochement: Rapprochement | None
    medicament_encore_signale: bool | None = Field(
        description="Pour une ligne retirée de bdpm.disponibilite : le même médicament garde-t-il"
        " un autre signalement ? Faux ne veut pas dire « remis à disposition »."
    )
    illisibles: Illisibles
    source_avant: NumeroDeSource | None
    source_apres: NumeroDeSource | None


class CompteDePeriode(Modele):
    periode: str = Field(description="Un jour AAAA-MM-JJ, un mois AAAA-MM, ou « tout ».")
    entite: str
    creee: int
    modifiee: int
    supprimee: int


class Comptes(Modele):
    """Toute la période demandée, pas seulement cette page."""

    total: int
    grain: Literal["jour", "mois", "tout"]
    par_periode: list[CompteDePeriode]
    lignes_du_premier_releve: int = Field(
        description="Les lignes déjà là au premier relevé. Ce ne sont pas des changements : elles"
        " ne sont ni comptées dans le total, ni listées."
    )


class Changements(Modele):
    depuis: Instant = Field(description="Exclu.")
    jusqu_a: Instant = Field(description="Inclus.")
    comptes: Comptes | None = Field(description="Sur la première page seulement.")
    changements: list[Changement] = Field(description="Du plus ancien au plus récent.")
    medicaments: list[Medicament] = Field(description="Les médicaments que cette page cite.")


class ReponseChangements(Enveloppe):
    donnees: Changements


class VersionDeLigne(Modele):
    """Une ligne d'un fichier, pendant le temps où elle a été observée."""

    entite: str
    cle: Valeurs
    debut: Instant
    fin: str | None = Field(
        description="Exclue. Nulle : la ligne est toujours là. Sinon elle a changé, a quitté le"
        " fichier, ou porte désormais un autre médicament : les changements disent lequel."
    )
    valeurs: Valeurs
    illisibles: Illisibles
    source: NumeroDeSource


class Historique(Modele):
    code_cis: str
    denomination: str | None
    depuis: Instant
    jusqu_a: Instant
    observation: Observation
    total: int
    versions: list[VersionDeLigne] = Field(
        description="Les versions valides à un moment de la période, par entité, clé, puis début."
    )


class ReponseHistorique(Enveloppe):
    donnees: Historique


# --- les alternatives, la recherche, la fraîcheur ----------------------------------------------


class SourcesAlternative(Modele):
    groupe: NumeroDeSource
    specialite: NumeroDeSource | None
    presentation: NumeroDeSource | None
    disponibilite: NumeroDeSource | None


class Alternative(Modele):
    """Une présentation d'une spécialité du même groupe générique, et son signalement."""

    identifiant_groupe: str | None
    libelle_groupe: str | None
    code_cis: str
    medicament_demande: bool
    denomination: str | None
    type_generique: str | None
    numero_tri: int | None
    code_cip13: str | None
    libelle_presentation: str | None
    etat_commercialisation: str | None
    statut_administratif: str | None
    etat_signalement: EtatSignalement | None = Field(
        description="Nul pour une spécialité sans présentation."
    )
    code_statut: str | None
    libelle_statut: str | None
    date_debut: str | None
    date_remise_a_disposition: str | None
    lien_ansm: str | None
    portee: Literal["presentation", "specialite"] | None
    debut_a_venir: bool | None
    fin_publication: str | None
    sources: SourcesAlternative


class Alternatives(Modele):
    code_cis: str
    denomination: str | None
    present: bool
    observation: Observation | None = Field(description="Donnée quand « present » est faux.")
    groupes: list[str] = Field(description="Vide : le médicament n'est dans aucun groupe.")
    total: int
    alternatives: list[Alternative] = Field(
        description="Dans l'ordre de la BDPM, qui ne classe ni ne recommande rien."
    )


class ReponseAlternatives(Enveloppe):
    donnees: Alternatives


class Recherche(Modele):
    recherche: str
    par: Literal["nom", "cis", "cip13"]
    total: int
    medicaments: list[Medicament]


class ReponseRecherche(Enveloppe):
    donnees: Recherche


class EtatDuFichier(StrEnum):
    A_JOUR = "a_jour"
    ECARTE = "ecarte"
    EN_ATTENTE = "en_attente"


class FraicheurEntite(Modele):
    entite: str
    fichier: str
    premier_releve: Instant
    derniere_version: Instant = Field(description="Quand le contenu servi a été archivé.")
    date_source: str | None
    dernier_releve: Instant = Field(description="Le dernier relevé qui a confirmé ce contenu.")
    etat: EtatDuFichier = Field(
        description="ecarte : le fichier servi depuis est vide ou inexploitable. en_attente : il"
        " est très réduit, et sa confirmation manque ou s'applique. Dans les deux cas, la valeur"
        " d'avant est gardée."
    )
    en_recul: bool = Field(description="La source sert une version plus ancienne que la dernière.")
    lignes_du_premier_releve: int


class FraicheurIndex(Modele):
    """L'index de la recherche. Aucune réponse de cette couche ne le lit."""

    etat: Literal["lu", "inconnu"]
    instant: str | None
    pages_has_collectees_jusqu_au: str | None


class Fraicheur(Modele):
    dernier_passage_de_collecte: Instant
    collecte_en_cours: bool
    entites: list[FraicheurEntite]
    index: FraicheurIndex


class ReponseFraicheur(Enveloppe):
    donnees: Fraicheur


type Reponse = (
    ReponseFiche
    | ReponseChangements
    | ReponseHistorique
    | ReponseAlternatives
    | ReponseRecherche
    | ReponseFraicheur
)
