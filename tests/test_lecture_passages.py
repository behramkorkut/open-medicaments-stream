"""Mission 12, palier 1 : l'instant servi, la fenêtre connue et les avertissements (addendum 1).

Chaque test bâtit un petit dérivé sur les fixtures, avec la vraie collecte, les vrais événements et
la vraie écriture du silver, puis s'arrête où la chaîne pourrait s'arrêter. Les trois cas que la
règle par dates laissait passer sont les premiers.
"""

from __future__ import annotations

import shutil
from collections import Counter
from collections.abc import Callable
from datetime import timedelta
from pathlib import Path

import pytest
from pyiceberg.expressions import AlwaysTrue

from pharmaflux.collecte import manifeste
from pharmaflux.lecture import Code, LectureRefusee
from pharmaflux.lecture.etat import ENTITES
from pharmaflux.lecture.modeles import (
    Changement,
    Enveloppe,
    ReponseChangements,
    TypeChangement,
)
from pharmaflux.lecture.modeles import CodeAvertissement as Av
from pharmaflux.silver.etat import lire_instant
from tests.banc_lecture import BDPM, Banc, tous_les_changements
from tests.conftest import Horloge, ServeurSimule

SPECIALITE = "61266250"  # A 313 200 000 UI POUR CENT, pommade
NOM, NOUVEAU_NOM = b"A 313 200 000 UI POUR CENT, pommade\t", b"A 313 ESSAI, pommade\t"
AVIS = "69172447"  # un avis SMR et un avis ASMR, dossier CT-21973, et son lien vers la HAS
LIBELLE = b"rendu par EFFERALGANODIS 500 mg"
SMR, SPECIALITES, INFOS = "bdpm.smr", "bdpm.specialites", "bdpm.infos_importantes"


@pytest.fixture
def banc(
    tmp_path: Path,
    racine: Path,
    serveur: ServeurSimule,
    horloge: Horloge,
    lancer: Callable[..., object],
) -> Banc:
    """Un premier relevé, entièrement appliqué."""
    banc_ = Banc(racine, tmp_path / "derive", serveur, horloge, lancer)
    banc_.passer()
    return banc_


def renommer(banc: Banc) -> None:
    banc.remplacer(SPECIALITES, NOM, NOUVEAU_NOM)


def reecrire_un_avis(banc: Banc) -> None:
    banc.remplacer(SMR, LIBELLE, LIBELLE + b" (essai)")


def nom(banc: Banc, a: str | None = None) -> str | None:
    return banc.lecteur().medicament(SPECIALITE, a).donnees.denomination


def codes(reponse: Enveloppe) -> list[Av]:
    return [a.code for a in reponse.avertissements]


def passages(banc: Banc) -> list[tuple[str, str]]:
    """Le début et la fin de chaque passage, d'après le manifeste seul."""
    bornes: dict[str, tuple[str, str]] = {}
    for ligne in manifeste.parcourir(banc.racine):
        if ligne.identifiant in ENTITES:
            debut, _ = bornes.get(ligne.passage_id, (ligne.debut, ""))
            bornes[ligne.passage_id] = (debut, ligne.fin)
    return [(d[:19] + "Z", f[:19] + "Z") for d, f in bornes.values()]


# --- les trois cas de l'addendum ---------------------------------------------------------------


def test_une_archive_sans_evenements_arrete_l_instant_servi(banc: Banc) -> None:
    """Cas 1 : la collecte a écrit, la chaîne n'a pas démarré. Aucun fichier d'événements n'est
    plus récent que le silver, et pourtant il est périmé."""
    renommer(banc)
    banc.collecter()
    (_, fin), (debut, _) = passages(banc)
    fiche = banc.lecteur().medicament(SPECIALITE)
    assert fiche.instant_des_donnees == fiche.fenetre.fin == fin
    assert fiche.donnees.denomination == NOM.decode().strip()
    assert codes(fiche) == [Av.DONNEES_EN_RETARD]
    assert debut in fiche.avertissements[0].texte
    assert fiche.avertissements[0].entites == [SPECIALITES]
    assert "pas encore traité" in fiche.avertissements[0].texte
    # Les événements écrits, le silver ne l'est toujours pas.
    banc.evenements()
    assert nom(banc) == NOM.decode().strip()
    banc.silver()
    a_jour = banc.lecteur().medicament(SPECIALITE)
    assert a_jour.donnees.denomination == NOUVEAU_NOM.decode().strip()
    assert a_jour.instant_des_donnees == passages(banc)[1][1]
    assert codes(a_jour) == []


def test_une_table_appliquee_a_moitie_n_est_pas_a_jour(banc: Banc) -> None:
    """Cas 2 : le silver s'écrit par lots, tous du même instant. Après le premier, la date de la
    table est déjà celle du fichier : seul le compte voit qu'il en manque."""
    reecrire_un_avis(banc)
    banc.collecter()
    banc.evenements()
    attendus = len(banc.en_attente_d_application(SMR))
    assert attendus == 2  # la ligne retirée, puis la ligne ajoutée
    banc.silver([SMR], au_plus=1)
    lu = banc.lecteur().changements(passages(banc)[0][1], entites=[SMR])
    assert lu.donnees.changements == []
    assert lu.instant_des_donnees == passages(banc)[0][1]
    assert codes(lu) == [Av.DONNEES_EN_RETARD]
    assert "0 version(s) ouverte(s) sur 1, 1 fermée(s) sur 1" in lu.avertissements[0].texte
    banc.silver()
    lu = banc.lecteur().changements(passages(banc)[0][1], entites=[SMR])
    assert [c.type.value for c in lu.donnees.changements] == ["supprimee", "creee"]


def test_un_releve_ne_se_sert_jamais_a_moitie(banc: Banc) -> None:
    """Cas 3 : les fichiers d'un relevé ont des instants différents. Quand le SMR n'est pas
    appliqué, les spécialités du même relevé, pourtant appliquées, ne se montrent pas."""
    renommer(banc)
    reecrire_un_avis(banc)
    banc.collecter()
    banc.evenements()
    banc.silver([SPECIALITES])
    assert nom(banc) == NOM.decode().strip()
    lu = banc.lecteur().changements(passages(banc)[0][1], entites=[SPECIALITES])
    assert lu.donnees.changements == []
    assert lu.avertissements[0].entites == [SMR]
    with pytest.raises(LectureRefusee) as refus:  # l'instant du nouveau nom n'est pas servi
        nom(banc, passages(banc)[1][1])
    assert refus.value.code is Code.HORS_DE_LA_FENETRE


# --- l'archive en attente, l'événement en échec, le fichier écarté -----------------------------


def perdre_des_avis(banc: Banc) -> None:
    """Plus de 1 % de lignes en moins : le garde-fou de volume attend une confirmation."""
    banc.retirer(SMR, AVIS.encode())


def test_une_archive_en_attente_n_arrete_que_la_fenetre_de_son_entite(banc: Banc) -> None:
    perdre_des_avis(banc)
    renommer(banc)
    banc.passer()
    (_, fin_1), (debut_2, fin_2) = passages(banc)
    lecteur = banc.lecteur()
    specialites = lecteur.changements(fin_1, entites=[SPECIALITES])
    assert specialites.fenetre.fin == fin_2
    assert [c.type.value for c in specialites.donnees.changements] == ["modifiee"]
    assert codes(specialites) == []
    avis = lecteur.changements(fin_1, entites=[SMR])
    assert (avis.fenetre.fin, avis.donnees.changements) == (fin_1, [])
    assert codes(avis) == [Av.FENETRE_ARRETEE]
    assert "attend une confirmation" in avis.avertissements[0].texte
    # Une lecture des deux a pour fenêtre leur intersection : jamais l'une sans l'autre.
    tout = lecteur.changements(fin_1)
    assert (tout.fenetre.fin, tout.donnees.changements) == (fin_1, [])
    etats = {e.entite: e.etat.value for e in lecteur.fraicheur().donnees.entites}
    assert etats.pop(SMR) == "en_attente"
    assert set(etats.values()) == {"a_jour"}
    # Confirmée à l'heure suivante, elle entre à la date de son archive : le client qui reprend
    # où la réponse s'était arrêtée la reçoit.
    banc.passer()
    suite = banc.lecteur().changements(tout.instant_des_donnees)
    assert [(c.entite, c.type.value) for c in suite.donnees.changements] == [
        (SPECIALITES, "modifiee"),
        (SMR, "supprimee"),
    ]
    assert all(debut_2 <= c.instant <= fin_2 for c in suite.donnees.changements)


def test_une_archive_confirmee_ne_fait_pas_reculer_les_autres(banc: Banc) -> None:
    """Confirmée une heure après, une archive reçoit ses événements à son ancien instant. Tant que
    le silver ne les a pas, elle arrête la fenêtre de son fichier, comme quand elle attendait, et
    pas l'instant des autres (contrôle du palier 1, retouche 1 ; le cas réel du 10/11)."""
    perdre_des_avis(banc)
    renommer(banc)
    banc.passer()
    banc.collecter()
    fins = [fin for _, fin in passages(banc)]

    def specialites() -> tuple[str, str | None]:
        lu = banc.lecteur().medicament(SPECIALITE, sections=["identite"])
        assert codes(lu) == []
        return lu.instant_des_donnees, lu.donnees.denomination

    attendu = (fins[2], NOUVEAU_NOM.decode().strip())
    assert specialites() == attendu
    banc.evenements()  # l'archive est confirmée, le silver ne le sait pas encore
    assert specialites() == attendu
    avis = banc.lecteur().changements(fins[0], entites=[SMR])
    assert (avis.fenetre.fin, avis.donnees.changements) == (fins[0], [])
    assert codes(avis) == [Av.FENETRE_ARRETEE]
    assert "confirmé depuis" in avis.avertissements[0].texte
    etats = {e.entite: e.etat.value for e in banc.lecteur().fraicheur().donnees.entites}
    assert etats[SMR] == "en_attente"
    banc.silver()
    assert specialites() == attendu
    avis = banc.lecteur().changements(fins[0], entites=[SMR])
    assert (avis.fenetre.fin, codes(avis)) == (fins[2], [])
    assert [c.type.value for c in avis.donnees.changements] == ["supprimee"]


def test_une_confirmation_perdue_ne_laisse_pas_passer_la_suite(banc: Banc) -> None:
    """Un événement de l'archive confirmée reste dans la file des échecs : les archives suivantes
    du même fichier ne s'ouvrent pas par-dessus le trou."""
    banc.retirer(SMR, AVIS.encode(), b"69487051")
    banc.passer()
    banc.collecter()
    banc.evenements()
    perdu = banc.en_attente_d_application(SMR)[0].id
    banc.silver(sauf=[perdu])
    banc.servir(SMR, banc.contenu(SMR) + banc.contenu(SMR).splitlines(keepends=True)[0])
    banc.collecter()
    banc.evenements()
    banc.silver(sauf=[perdu])
    fins = [fin for _, fin in passages(banc)]
    avis = banc.lecteur().changements(fins[0], entites=[SMR])
    assert (avis.fenetre.fin, avis.donnees.changements) == (fins[0], [])
    assert codes(avis) == [Av.FENETRE_ARRETEE]
    assert banc.lecteur().medicament(SPECIALITE, sections=["identite"]).fenetre.fin == fins[3]


def test_un_evenement_en_echec_fige_l_instant(banc: Banc) -> None:
    """Ce qu'un message de la file des échecs laisse : tout le reste avance, lui jamais."""
    fin_1 = passages(banc)[0][1]
    reecrire_un_avis(banc)
    banc.collecter()
    banc.evenements()
    perdu = banc.en_attente_d_application(SMR)[-1].id
    banc.silver(sauf=[perdu])
    renommer(banc)  # l'heure suivante s'applique entièrement, et n'est pas servie
    banc.collecter()
    banc.evenements()
    banc.silver(sauf=[perdu])
    lu = banc.lecteur().changements(fin_1)
    assert (lu.instant_des_donnees, lu.donnees.changements) == (fin_1, [])
    assert codes(lu) == [Av.DONNEES_EN_RETARD]
    assert lu.avertissements[0].entites == [SMR]


def test_un_fichier_vide_garde_la_valeur_et_arrete_sa_fenetre(banc: Banc) -> None:
    """Un relevé « inchangé » derrière un fichier vide ne confirme pas la valeur gardée."""
    plein = banc.contenu(INFOS)
    banc.servir(INFOS, b"")
    banc.passer()
    banc.passer()
    fins = [fin for _, fin in passages(banc)]
    lecteur = banc.lecteur()
    lu = lecteur.medicament(SPECIALITE)
    assert lu.fenetre.fin == fins[0]
    assert codes(lu) == [Av.FENETRE_ARRETEE]
    assert "il a été écarté" in lu.avertissements[0].texte
    sans_elles = lecteur.medicament(SPECIALITE, sections=["identite"])
    assert (sans_elles.fenetre.fin, codes(sans_elles)) == (fins[2], [])
    assert {e.entite: e.etat.value for e in lecteur.fraicheur().donnees.entites}[INFOS] == "ecarte"
    # Le fichier revient : la fenêtre repart, et la période écartée se dit encore.
    banc.servir(INFOS, plein)
    banc.passer()
    lecteur = banc.lecteur()
    assert lecteur.medicament(SPECIALITE).fenetre.fin == passages(banc)[3][1]
    assert codes(lecteur.medicament(SPECIALITE)) == []
    pendant = lecteur.medicament(SPECIALITE, fins[1])
    assert codes(pendant) == [Av.VALEUR_GARDEE]
    assert pendant.avertissements[0].entites == [INFOS]


# --- la collecte en cours, l'archive orpheline, l'écriture pendant la lecture -------------------


def test_une_collecte_en_cours_ne_fait_pas_reculer_l_instant(banc: Banc) -> None:
    """Le premier fichier du relevé est déjà « inchangé », le suivant arrive : le servir ferait
    reculer l'instant d'une seconde à l'autre."""
    fin_1 = passages(banc)[0][1]
    banc.collecter([e for e in BDPM if e.identifiant in (BDPM[0].identifiant, SPECIALITES)])
    lecteur = banc.lecteur()
    assert lecteur.medicament(SPECIALITE, sections=["identite"]).fenetre.fin == fin_1
    assert lecteur.fraicheur().donnees.collecte_en_cours is True
    banc.passer()
    lecteur = banc.lecteur()
    assert lecteur.fraicheur().donnees.collecte_en_cours is False
    assert lecteur.medicament(SPECIALITE).fenetre.fin == passages(banc)[2][1]


def test_un_passage_partiel_deja_traite_se_sert(banc: Banc) -> None:
    """Un seul fichier relevé à la main, puis la chaîne : le passage est fini. Sa nouvelle se lit
    pour ce fichier ; une lecture de plusieurs fichiers s'arrête au dernier relevé commun."""
    fin_1 = passages(banc)[0][1]
    renommer(banc)
    banc.collecter([e for e in BDPM if e.identifiant == SPECIALITES])
    banc.evenements()
    banc.silver()
    lecteur = banc.lecteur()
    assert lecteur.fraicheur().donnees.collecte_en_cours is False
    lu = lecteur.changements(fin_1, entites=[SPECIALITES])
    assert [c.type.value for c in lu.donnees.changements] == ["modifiee"]
    assert lu.fenetre.fin == passages(banc)[1][1]
    assert lecteur.changements(fin_1).fenetre.fin == fin_1


def test_une_archive_hors_du_manifeste_compte_aussi(banc: Banc) -> None:
    """La collecte coupée entre l'archive et sa ligne : la chaîne lit l'archive, pas la ligne."""
    renommer(banc)
    banc.collecter()
    chemin = manifeste.chemin_manifeste(banc.racine)
    lignes = chemin.read_text(encoding="utf-8").splitlines(keepends=True)
    debut_2 = passages(banc)[1][0]
    chemin.write_text(
        "".join(
            ligne for ligne in lignes if not (SPECIALITES in ligne and f'"{debut_2[:13]}' in ligne)
        ),
        encoding="utf-8",
    )
    banc.evenements()
    banc.collecter()  # la même version, archivée de nouveau : aucun changement de plus
    banc.evenements()
    banc.silver(sauf=[banc.en_attente_d_application(SPECIALITES)[0].id])
    lu = banc.lecteur().medicament(SPECIALITE)
    assert lu.instant_des_donnees == passages(banc)[0][1]  # pas celui des deux relevés suivants
    assert codes(lu) == [Av.DONNEES_EN_RETARD]
    assert lu.donnees.denomination == NOM.decode().strip()
    banc.silver()
    assert nom(banc) == NOUVEAU_NOM.decode().strip()


def test_une_ecriture_pendant_la_lecture_ne_se_voit_pas(banc: Banc) -> None:
    """Les tables ouvertes gardent leur instantané ; la lecture suivante rouvre tout."""
    lecteur = banc.lecteur()
    avant = lecteur.medicament(SPECIALITE)
    etat = lecteur._etat
    assert etat is not None
    renommer(banc)
    banc.passer()
    relue = etat.lire(SPECIALITES, AlwaysTrue(), ("denomination",))
    assert NOUVEAU_NOM.decode().strip() not in relue["denomination"].to_pylist()
    apres = lecteur.medicament(SPECIALITE)
    assert lecteur._etat is not etat
    assert (avant.donnees.denomination, apres.donnees.denomination) == (
        NOM.decode().strip(),
        NOUVEAU_NOM.decode().strip(),
    )


def test_ce_qui_s_ecrit_pendant_l_ouverture_est_un_retard(
    banc: Banc, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Les tables s'ouvrent d'abord. La chaîne finit juste après : ses bilans sont là, les
    tables ouvertes ne les ont pas, et l'instant servi reste celui d'avant."""
    from pharmaflux.lecture import etat as module

    renommer(banc)
    banc.collecter()
    vrai = module._compter_versions

    def compter(tables: object) -> object:
        lus = vrai(tables)  # type: ignore[arg-type]
        banc.evenements()
        banc.silver()
        return lus

    monkeypatch.setattr(module, "_compter_versions", compter)
    lecteur = banc.lecteur()
    assert lecteur.medicament(SPECIALITE).donnees.denomination == NOM.decode().strip()
    monkeypatch.setattr(module, "_compter_versions", vrai)
    # La signature a été prise avant d'ouvrir : la lecture suivante rouvre d'elle-même.
    assert lecteur.medicament(SPECIALITE).donnees.denomination == NOUVEAU_NOM.decode().strip()


# --- reprendre sans trou ni doublon ------------------------------------------------------------


def test_un_client_qui_reprend_ne_saute_ni_ne_repete_rien(banc: Banc) -> None:
    """Un client lit tout, et un autre suit chaque fichier seul. Chacun lit à chaque étape de la
    chaîne, même au milieu, et repart de ``instant_des_donnees`` : son instant ne recule jamais,
    et il reçoit tout, une fois."""
    depart = passages(banc)[0][1]
    clients: dict[str | None, str] = dict.fromkeys([None, *ENTITES], depart)
    recus: dict[str | None, list[tuple[str, str]]] = {client: [] for client in clients}

    def lire() -> None:
        lecteur = banc.lecteur()
        for client, repere in clients.items():
            lu = lecteur.changements(repere, entites=[client] if client else [])
            assert lu.instant_des_donnees >= repere, f"l'instant servi a reculé ({client})"
            clients[client] = lu.instant_des_donnees
            recus[client] += [(c.entite, c.id) for c in lu.donnees.changements]

    gestes: list[Callable[[], None]] = [
        lambda: renommer(banc),
        lambda: reecrire_un_avis(banc),
        lambda: perdre_des_avis(banc),  # en attente, puis confirmée une heure après
        lambda: banc.remplacer(SPECIALITES, NOUVEAU_NOM, NOM),
        lambda: None,
        lambda: None,
    ]
    for geste in gestes:
        geste()
        banc.collecter()
        lire()
        banc.evenements()
        lire()
        banc.silver([SPECIALITES])
        lire()
        banc.silver()
        lire()
    attendus = sorted((entite, id_) for id_, (entite, _) in tous_les_changements(banc).items())
    assert len(attendus) >= 5
    assert sorted(recus[None]) == attendus
    for entite in ENTITES:
        assert sorted(recus[entite]) == [a for a in attendus if a[0] == entite], entite


# --- le recul de la source ---------------------------------------------------------------------


def test_un_recul_de_la_source_se_dit_tant_qu_il_dure(banc: Banc) -> None:
    """La source ressert une version datée d'avant, puis revient : l'état, la fiche et les
    changements le disent, et la valeur revenue repart de son retour."""
    recent = banc.contenu(SPECIALITES)
    renommer(banc)
    banc.afficher(SPECIALITES, "08/01/2026")
    banc.passer()
    banc.passer()  # une heure de plus sans changement : toujours en recul
    banc.servir(SPECIALITES, recent)
    banc.afficher(SPECIALITES, "20/11/2026")
    banc.passer()
    fins = [fin for _, fin in passages(banc)]
    lecteur = banc.lecteur()
    for instant in fins[1:3]:
        pendant = lecteur.medicament(SPECIALITE, instant)
        assert codes(pendant) == [Av.RECUL_DE_LA_SOURCE]
        assert "datée du 2026-01-08" in pendant.avertissements[0].texte
        assert "celle du 2026-09-29" in pendant.avertissements[0].texte
    assert codes(lecteur.medicament(SPECIALITE, fins[0])) == []
    revenue = lecteur.medicament(SPECIALITE)
    assert codes(revenue) == []
    source = next(s for s in revenue.sources if s.entite == SPECIALITES)
    assert source.observee_depuis is not None
    assert passages(banc)[3][0] <= source.observee_depuis <= fins[3]
    assert (source.date_source, source.des_le_premier_releve) == ("2026-11-20", False)
    changes = lecteur.changements(fins[0])
    assert codes(changes) == [Av.RECUL_DE_LA_SOURCE]
    assert "Elle en est sortie le" in changes.avertissements[0].texte
    assert codes(lecteur.changements(fins[0], fins[1])) == [Av.RECUL_DE_LA_SOURCE]
    assert codes(lecteur.changements(fins[3], fins[3])) == []
    # L'historique montre les trois périodes : le nom, l'autre, le nom.
    versions = lecteur.historique(SPECIALITE, entites=[SPECIALITES]).donnees.versions
    assert [v.valeurs["denomination"] for v in versions] == [
        n.decode().strip() for n in (NOM, NOUVEAU_NOM, NOM)
    ]
    assert [v.fin for v in versions] == [versions[1].debut, versions[2].debut, None]
    # L'intervalle est ouvert à gauche, fermé à droite, à la seconde du changement.
    aller, retour = versions[1].debut, versions[2].debut
    for depuis, jusqu_a, attendus in (
        (fins[0], aller, [aller]),
        (aller, retour, [retour]),
        (aller, aller, []),
        (retour, fins[3], []),
    ):
        lus = lecteur.changements(depuis, jusqu_a, entites=[SPECIALITES]).donnees.changements
        assert [c.instant for c in lus] == attendus


# --- un instant dans la fenêtre, et un médicament absent ---------------------------------------


def test_un_instant_au_milieu_d_un_releve_le_dit(banc: Banc) -> None:
    renommer(banc)
    reecrire_un_avis(banc)
    banc.passer()
    debut, fin = passages(banc)[1]
    lecteur = banc.lecteur()
    milieu = lecteur.historique(SPECIALITE, entites=[SPECIALITES]).donnees.versions[1].debut
    lu = lecteur.medicament(SPECIALITE, milieu, sections=["identite", "avis_smr"])
    assert codes(lu) == [Av.RELEVE_COUPE]
    assert debut in lu.avertissements[0].texte and fin in lu.avertissements[0].texte
    assert codes(lecteur.medicament(SPECIALITE, fin)) == []


def test_un_medicament_absent_a_cet_instant_est_un_fait(banc: Banc) -> None:
    """Connu, mais pas à cet instant : une réponse qui le dit. Jamais vu : un refus."""
    nouveau = b"60000001\tESSAI, comprim\xc3\xa9\tcomprim\xc3\xa9\torale\tAutorisation active\t"
    nouveau += b"Proc\xc3\xa9dure nationale\tCommercialis\xc3\xa9e\t01/01/2026\t\t\t ESSAI\tNon\r\n"
    banc.servir(SPECIALITES, banc.contenu(SPECIALITES) + nouveau)
    banc.passer()
    fins = [fin for _, fin in passages(banc)]
    banc.retirer(SPECIALITES, b"60000001")
    banc.passer()  # une ligne sur 46 en moins : en attente
    banc.passer()  # confirmée
    lecteur = banc.lecteur()
    present = lecteur.medicament("60000001", fins[1])
    assert present.donnees.present and present.donnees.dans_referentiel
    avant = lecteur.medicament("60000001", fins[0]).donnees
    apres = lecteur.medicament("60000001").donnees
    for fiche in (avant, apres):
        assert (fiche.present, fiche.dans_referentiel, fiche.identite) == (False, False, None)
        assert fiche.observation is not None
        assert fiche.observation.premiere > fins[0]
        assert fiche.observation.derniere is not None
    trouve = lecteur.rechercher("essai").donnees.medicaments
    assert [(m.code_cis, m.present) for m in trouve] == [("60000001", False)]
    for lecture in (lecteur.medicament, lecteur.historique, lecteur.alternatives):
        with pytest.raises(LectureRefusee) as refus:
            lecture("99999999")
        assert refus.value.code is Code.MEDICAMENT_INCONNU


# --- les changements d'un médicament passent par ses dossiers ----------------------------------


def test_le_filtre_par_medicament_n_oublie_pas_les_liens(banc: Banc) -> None:
    """``bdpm.liens_ct`` ne porte pas de CIS : ses changements se trouvent par les dossiers."""
    banc.remplacer(
        "bdpm.liens_ct",
        b"CT-21973\thttps://www.has-sante.fr/jcms/",
        b"CT-21973\thttps://www.has-sante.fr/jcms/essai_",
    )
    banc.passer()
    lu: ReponseChangements = banc.lecteur().changements(passages(banc)[0][1], cis=[AVIS])
    assert [(c.entite, c.type.value) for c in lu.donnees.changements] == [
        ("bdpm.liens_ct", "supprimee"),
        ("bdpm.liens_ct", "creee"),
    ]
    assert all(c.codes_cis_lies == [AVIS] for c in lu.donnees.changements)
    assert (
        banc.lecteur().changements(passages(banc)[0][1], cis=[SPECIALITE]).donnees.changements == []
    )


def test_le_filtre_par_medicament_est_la_lecture_entiere_reduite(banc: Banc) -> None:
    """Une présentation change de CIS : sa clé est le CIP13, c'est une modification. Le filtre
    sur l'ancien médicament, sur le nouveau ou sur les deux rend le même événement, entier
    (contrôle du palier 1, retouche 2 : quatre cas réels en deux mois)."""
    ancien, nouveau, cip13 = "60002283", "60003620", "3400949497294"
    banc.remplacer(
        "bdpm.presentations", f"{ancien}\t4949729\t".encode(), f"{nouveau}\t4949729\t".encode()
    )
    renommer(banc)
    reecrire_un_avis(banc)
    banc.passer()
    # Puis la présentation change encore, chez le nouveau médicament seul.
    banc.remplacer("bdpm.presentations", b"\t3400949497294\toui\t", b"\t3400949497294\tnon\t")
    banc.passer()
    depart = passages(banc)[0][1]
    lecteur = banc.lecteur()
    entiere = lecteur.changements(depart, limite=200).donnees
    assert len(entiere.changements) == 5

    def de(changement: Changement, cis: set[str]) -> bool:
        etats = (changement.avant, changement.apres)
        return any(etat and etat.get("code_cis") in cis for etat in etats)

    for cis in ({ancien}, {nouveau}, {ancien, nouveau}, {SPECIALITE}, {AVIS}, {AVIS, ancien}):
        filtree = lecteur.changements(depart, cis=sorted(cis), limite=200).donnees
        attendus = [c for c in entiere.changements if de(c, cis)]
        assert attendus, cis
        assert [_sans_numeros(c) for c in filtree.changements] == [
            _sans_numeros(c) for c in attendus
        ], cis
        assert filtree.comptes is not None
        assert filtree.comptes.total == len(attendus)
        comptes: Counter[tuple[str, str]] = Counter()
        for compte in filtree.comptes.par_periode:
            for type_ in ("creee", "modifiee", "supprimee"):
                comptes[(compte.entite, type_)] += getattr(compte, type_)
        assert +comptes == Counter((c.entite, c.type.value) for c in attendus), cis
        for type_ in TypeChangement:  # le filtre par type se lit après, sur le vrai type
            seuls = lecteur.changements(depart, cis=sorted(cis), types=[type_.value]).donnees
            assert [c.id for c in seuls.changements] == [c.id for c in attendus if c.type is type_]
    passage = lecteur.changements(depart, cis=[ancien]).donnees
    (modification,) = passage.changements
    assert modification.type is TypeChangement.MODIFIEE
    assert modification.cle == {"code_cip13": cip13}
    assert modification.champs_modifies == ["code_cis"]
    assert [m.code_cis for m in passage.medicaments] == [ancien, nouveau]


def _sans_numeros(changement: Changement) -> dict[str, object]:
    """Un changement sans ses numéros de source, propres à chaque réponse."""
    return changement.model_dump(mode="json", exclude={"source_avant", "source_apres"})


def test_l_etat_ouvert_ne_lit_rien_au_dela_de_l_instant_servi(banc: Banc) -> None:
    """Une version fermée après l'instant figé d'une suite reste ouverte dans cette suite."""
    lecteur = banc.lecteur()
    premiere = lecteur.historique("62934770", limite=1)
    assert premiere.suite is not None
    banc.retirer("bdpm.disponibilite", b"62934770")
    banc.passer()
    banc.passer()
    seconde = lecteur.historique("62934770", limite=200, suite=premiere.suite)
    assert seconde.instant_des_donnees == premiere.instant_des_donnees
    assert all(v.fin is None for v in seconde.donnees.versions)
    fraiche = lecteur.historique("62934770")
    assert [v.entite for v in fraiche.donnees.versions if v.fin] == ["bdpm.disponibilite"]
    assert Av.FIN_DE_PUBLICATION in codes(fraiche)
    assert lire_instant(fraiche.fenetre.fin) - lire_instant(premiere.fenetre.fin) > timedelta(
        hours=1
    )


def test_sans_aucun_releve_complet_rien_n_est_servi(banc: Banc) -> None:
    """Un rejeu complet efface les bilans avant de les réécrire : rien n'est servi pendant."""
    shutil.rmtree(banc.sortie / "bilans")
    with pytest.raises(LectureRefusee) as refus:
        banc.lecteur().medicament(SPECIALITE)
    assert refus.value.code is Code.DONNEES_ABSENTES
    assert "make rebatir" in refus.value.message
