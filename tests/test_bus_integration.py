"""Mission 03, décisions 4 et 6 : la publication contre le Redpanda local (intégration).

Marqués ``integration`` : sautés, et dit, quand aucun courtier ne répond sur
``PHARMAFLUX_COURTIER`` (défaut ``127.0.0.1:19092``, celui de
``docker compose -p pharmaflux up -d``). En CI, la variable
``PHARMAFLUX_INTEGRATION_EXIGEE`` fait de ce saut un échec : un job vert a
lancé les tests. Les fixtures (``bus``, ``prefixe``, ``registre``,
``lecteur``) sont dans ``conftest.py``, partagées avec la mission 04. Les
topics et les sujets du registre portent un suffixe unique par test et sont
supprimés en fin de session (mission 07). Seules les fixtures sont lues,
jamais ``~/pharmaflux-data``, pour que la CI ait le même jeu que le Mac.
"""

from __future__ import annotations

import http.client
import json
import select
import socket
import uuid
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from confluent_kafka import Consumer, TopicPartition

from pharmaflux.bus import enveloppe as env
from pharmaflux.bus import publication, verification
from pharmaflux.bus.client import (
    CONFIG_ECHECS,
    CONFIG_EVENEMENTS,
    BusKafka,
    LecteurKafka,
    Livraison,
    definition_echecs,
    definition_evenements,
)
from pharmaflux.bus.registre import (
    SCHEMA_EVENEMENT,
    TYPE_CONTENU,
    Registre,
    charger_schema,
    enregistrer_tout,
    sujets_du_projet,
)
from pharmaflux.bus.registre import sujet as sujet_de
from pharmaflux.evenements import schema
from pharmaflux.evenements.comparaison import appliquer, etat_du_snapshot
from tests.conftest import COURTIER, REGISTRE, Nettoyage
from tests.test_bus import DISPO, PRESENTATIONS, _snap, _sortie
from tests.test_bus_verification import BusCoupe, _lignes

pytestmark = pytest.mark.integration


def _verifier(lecteur: LecteurKafka, sortie: Path, prefixe: str) -> verification.Rapport:
    return verification.verifier(
        lecteur,
        [PRESENTATIONS, DISPO],
        verification.reference_fichiers(sortie),
        description_reference="fichiers",
        prefixe=prefixe,
    )


def _relire(topic: str) -> list[dict[str, object]]:
    """Tous les messages du topic depuis le début, partition par partition, sans commit."""
    consommateur = Consumer(
        {
            "bootstrap.servers": COURTIER,
            "group.id": f"pharmaflux-test-{uuid.uuid4().hex[:8]}",
            "enable.auto.commit": False,
            "auto.offset.reset": "earliest",
        }
    )
    try:
        metadonnees = consommateur.list_topics(topic, timeout=10)
        partitions = sorted(metadonnees.topics[topic].partitions)
        messages = []
        for partition in partitions:
            tp = TopicPartition(topic, partition)
            _, fin = consommateur.get_watermark_offsets(tp, timeout=10)
            consommateur.assign([TopicPartition(topic, partition, 0)])
            position = 0
            while position < fin:
                message = consommateur.poll(10.0)
                assert message is not None and message.error() is None, (partition, position)
                position = (message.offset() or 0) + 1
                en_tetes = dict(message.headers() or [])
                messages.append(
                    {
                        "partition": partition,
                        "offset": message.offset(),
                        "cle": message.key(),
                        "valeur": message.value(),
                        "en_tetes": {k: v for k, v in en_tetes.items()},
                        "horodatage": message.timestamp(),
                    }
                )
            consommateur.unassign()
        return messages
    finally:
        consommateur.close()


def test_publication_complete_sur_le_courtier(
    bus: BusKafka, registre: Registre, lecteur: LecteurKafka, prefixe: str, tmp_path: Path
) -> None:
    sortie, n_pres, n_dispo = _sortie(tmp_path)
    rapport = publication.executer(sortie, bus, registre, prefixe=prefixe)
    assert rapport.code_sortie == 0
    assert rapport.topics == {
        env.nom_topic(DISPO, prefixe): n_dispo,
        env.nom_topic(PRESENTATIONS, prefixe): n_pres,
    }
    messages = _relire(env.nom_topic(PRESENTATIONS, prefixe))
    assert len(messages) == n_pres
    # La valeur est la ligne du fichier à l'octet ; les en-têtes disent d'où elle vient.
    lignes = {
        ligne
        for fichier in sorted((sortie / "evenements" / PRESENTATIONS).glob("*.jsonl"))
        for ligne in fichier.read_bytes().splitlines()
    }
    assert {m["valeur"] for m in messages} == lignes
    identifiants = [m["en_tetes"]["id"] for m in messages]
    assert len(set(identifiants)) == n_pres, "aucun doublon après une publication propre"
    assert {m["en_tetes"]["schema_id"] for m in messages} == {
        str(registre.identifiant(sujet_de(env.nom_topic(PRESENTATIONS, prefixe)))).encode()
    }
    # Trois partitions, la clé est l'objet JSON cle, le même médicament toujours sur la même.
    assert {m["partition"] for m in messages} == {0, 1, 2}
    par_cle: dict[bytes, set[int]] = {}
    for m in messages:
        assert isinstance(m["cle"], bytes) and json.loads(m["cle"])
        par_cle.setdefault(m["cle"], set()).add(int(m["partition"]))  # type: ignore[arg-type]
    assert all(len(partitions) == 1 for partitions in par_cle.values())
    # L'horodatage est date_observation, pas l'horloge.
    for m in messages:
        e = schema.deserialiser(m["valeur"].decode())  # type: ignore[union-attr]
        assert m["horodatage"] == (
            1,
            env.horodatage_ms(e.date_observation),
        )  # TIMESTAMP_CREATE_TIME
    # Dans l'ordre du topic, partition après partition, appliquer redonne le dernier snapshot.
    evenements = [schema.deserialiser(m["valeur"].decode()) for m in messages]  # type: ignore[union-attr]
    b = _snap(PRESENTATIONS, "presentations_b.txt", "1517")
    assert appliquer({}, evenements) == etat_du_snapshot(b)
    assert _relire(env.topic_echecs(prefixe)) == []
    # verifier-bus : aucune différence, aucun doublon, la rétention posée par le projet (déc. 5).
    rapport = _verifier(lecteur, sortie, prefixe)
    assert rapport.code_sortie == 0 and rapport.doublons == 0, [
        t.differences for t in rapport.topics
    ]
    assert [t.messages for t in rapport.topics] == [n_pres, n_dispo, 0]
    assert [t.configuration for t in rapport.topics] == [
        CONFIG_EVENEMENTS,
        CONFIG_EVENEMENTS,
        CONFIG_ECHECS,
    ], "le courtier rend ce que le projet a posé à la création"
    assert [t.partitions for t in rapport.topics] == [3, 3, 1]


@pytest.mark.parametrize("coupure", [0, 1, 2])
def test_publication_coupee_puis_reprise(
    bus: BusKafka,
    registre: Registre,
    lecteur: LecteurKafka,
    prefixe: str,
    tmp_path: Path,
    coupure: int,
) -> None:
    """Décision 6 : coupée pendant chaque fichier, puis --reprendre ; doublons du seul republié."""
    sortie, _, _ = _sortie(tmp_path)
    fichiers = publication.lister_fichiers(sortie)
    with pytest.raises(publication.LivraisonEchouee, match="sans accusé"):
        publication.executer(sortie, BusCoupe(bus, coupure), registre, prefixe=prefixe)
    reprise = publication.executer(sortie, bus, registre, reprendre=True, prefixe=prefixe)
    assert reprise.code_sortie == 0
    rapport = _verifier(lecteur, sortie, prefixe)
    assert rapport.code_sortie == 0, [t.differences for t in rapport.topics]
    entite, chemin = fichiers[coupure]
    lignes = _lignes(sortie / chemin)
    par_fichier = {f: n for t in rapport.topics for f, n in t.doublons_par_fichier.items()}
    assert par_fichier == {chemin: lignes} and rapport.doublons == lignes
    # Les doublons sont des copies exactes : même valeur, même clé, même horodatage.
    par_id: dict[object, list[tuple[object, object, object]]] = {}
    for m in _relire(env.nom_topic(entite, prefixe)):
        en_tetes = m["en_tetes"]
        assert isinstance(en_tetes, dict)
        par_id.setdefault(en_tetes["id"], []).append((m["valeur"], m["cle"], m["horodatage"]))
    doubles = [v for v in par_id.values() if len(v) == 2]
    assert len(doubles) == lignes and all(a == b for a, b in doubles)
    assert all(len(v) <= 2 for v in par_id.values())


def test_un_message_impubliable_va_dans_la_file_et_la_suite_est_publiee(
    bus: BusKafka, registre: Registre, prefixe: str, tmp_path: Path
) -> None:
    sortie, _, n_dispo = _sortie(tmp_path)
    fichier = sortie / "evenements" / DISPO / "20261024T141700Z__cccccccccccc.jsonl"
    lignes = fichier.read_bytes().splitlines(keepends=True)
    enorme = lignes[1][:-1] + b" " * (2 * 1024 * 1024) + b"\n"  # 2 Mo : le courtier refuserait
    lignes[1] = enorme
    lignes[3] = b"{cassee\n"
    fichier.write_bytes(b"".join(lignes))
    rapport = publication.executer(sortie, bus, registre, prefixe=prefixe)
    assert rapport.code_sortie == 3
    echecs = _relire(env.topic_echecs(prefixe))
    contenus = sorted((json.loads(m["valeur"]) for m in echecs), key=lambda c: c["ligne"])  # type: ignore[arg-type]
    assert [(c["motif"], c["ligne"], c["tronquee"]) for c in contenus] == [
        ("trop_gros", 2, True),
        ("illisible", 4, False),
    ]
    assert contenus[0]["taille"] == len(enorme) - 1 and contenus[0]["id"]
    assert all(m["horodatage"][0] == 2 for m in echecs), (
        "LogAppendTime sur la file"
    )  # TIMESTAMP_LOG_APPEND_TIME
    assert len(_relire(env.nom_topic(DISPO, prefixe))) == n_dispo - 2, "la suite est publiée"


@pytest.mark.usefixtures("bus")
def test_un_produce_vers_un_topic_non_prepare_echoue_sans_le_creer(prefixe: str) -> None:
    """Décision 5 : la création automatique est coupée, la rétention vient toujours du projet."""
    bus = BusKafka(COURTIER, propagation_topic_ms=2_000)  # 30 s par défaut, trop pour un test
    topic = env.nom_topic("bdpm.inconnu", prefixe)
    livraisons: list[Livraison] = []
    enveloppe = env.Enveloppe(topic=topic, cle=b"cle", valeur=b"{}", en_tetes=[], horodatage_ms=0)
    bus.produire(enveloppe, livraisons.append)
    assert bus.attendre(30) == 0, "le message est tranché, pas en attente"
    assert [x.erreur for x in livraisons] == ["Broker: Unknown topic or partition (3)"]
    assert topic not in bus.verifier_courtier(), "le courtier n'a créé aucun topic"


CYCLES_REPRODUCTION = 150


def test_reproduction_enregistrer_pendant_l_effacement_des_topics(
    bus: BusKafka, a_nettoyer: Nettoyage
) -> None:
    """Mission 07, A, devenu une exigence à la mission 11 : 150 cycles, zéro réessai.

    Créer des topics, effacer ceux du cycle précédent, et enregistrer aussitôt les schémas de
    sujets neufs : la fenêtre où le registre coupait le ``POST …/versions`` qui suivait le 404
    d'une recherche (§0 A). L'effacement d'un cycle à l'autre est l'objet de l'essai ; les
    derniers topics et tous les sujets s'effacent en fin de session (``a_nettoyer``), pour que le
    test suivant n'écrive pas dans cette fenêtre. Un réessai fait échouer le test et la session.
    """
    avant = None
    with Registre(REGISTRE) as registre_:
        for _ in range(CYCLES_REPRODUCTION):
            prefixe = f"pharmaflux.test-{uuid.uuid4().hex[:8]}"
            entites = [PRESENTATIONS, DISPO]
            topics = [env.nom_topic(e, prefixe) for e in entites]
            bus.preparer_topics(
                [*(definition_evenements(t) for t in topics),
                 definition_echecs(env.topic_echecs(prefixe))]
            )  # fmt: skip
            a_nettoyer.sujets += [s for s, _ in sujets_du_projet(entites, prefixe)]
            if avant is not None:
                bus.supprimer_topics(avant)  # puis on enregistre aussitôt : la fenêtre fautive
            enregistrer_tout(registre_, entites, prefixe)
            avant = [*topics, env.topic_echecs(prefixe)]
        reessais = registre_.reessais
    assert avant is not None
    a_nettoyer.topics += avant
    assert reessais == 0, (
        f"{reessais} réessai(s) du registre sur {CYCLES_REPRODUCTION} cycles : voir les lignes"
        " « registre : … » horodatées"
    )


ESSAIS_FERMETURE = 20


def _fermee_par_le_registre(methode: str, chemin: str, corps: object | None) -> tuple[int, bool]:
    """Le statut d'un appel sur une connexion neuve, et si le registre la ferme dans les 200 ms
    qui suivent sa réponse, sans que le client l'ait demandé (mission 11, §0 A)."""
    adresse = urlsplit(REGISTRE)
    connexion = http.client.HTTPConnection(adresse.hostname or "", adresse.port, timeout=5)
    try:
        connexion.request(
            methode,
            chemin,
            body=None if corps is None else json.dumps(corps),
            headers={"Content-Type": TYPE_CONTENU, "Accept": TYPE_CONTENU},
        )
        reponse = connexion.getresponse()
        reponse.read()
        assert connexion.sock is not None
        prete, _, _ = select.select([connexion.sock], [], [], 0.2)
        return reponse.status, bool(prete) and connexion.sock.recv(1, socket.MSG_PEEK) == b""
    finally:
        connexion.close()


@pytest.mark.usefixtures("bus")
def test_le_registre_ne_ferme_que_les_connexions_que_le_client_abandonne(
    a_nettoyer: Nettoyage, capsys: pytest.CaptureFixture[str]
) -> None:
    """La mesure du §0 A, refaite à chaque CI : après quels appels le registre ferme-t-il la
    connexion sans le dire ? Le client garde la sienne seulement pour la règle et pour
    l'enregistrement : ceux-là ne doivent jamais être fermés. Les autres, et les ``DELETE``
    (addendum 1), sont comptés et affichés."""
    schema_ = charger_schema(SCHEMA_EVENEMENT)
    corps = {"schema": json.dumps(schema_, sort_keys=True), "schemaType": "JSON"}
    comptes: dict[str, list[int]] = {}

    def mesurer(nom: str, methode: str, chemin: str, envoi: object | None = None) -> None:
        statut, fermee = _fermee_par_le_registre(methode, chemin, envoi)
        nom = f"{nom} ({statut})"
        comptes.setdefault(nom, [0, 0])[0] += fermee
        comptes[nom][1] += 1

    for _ in range(ESSAIS_FERMETURE):
        s = f"pharmaflux.test-{uuid.uuid4().hex[:8]}.mesure-value"
        a_nettoyer.sujets.append(s)
        mesurer("règle", "PUT", f"/config/{s}", {"compatibility": "BACKWARD_TRANSITIVE"})
        mesurer("compatibilité", "POST", f"/compatibility/subjects/{s}/versions/latest", corps)
        mesurer("recherche", "POST", f"/subjects/{s}", corps)
        mesurer("dernière version", "GET", f"/subjects/{s}/versions/latest")
        mesurer("enregistrement", "POST", f"/subjects/{s}/versions", corps)
        mesurer("recherche", "POST", f"/subjects/{s}", corps)
        mesurer("suppression douce", "DELETE", f"/subjects/{s}")
        mesurer("suppression douce", "DELETE", f"/subjects/{s}")
        mesurer("suppression définitive", "DELETE", f"/subjects/{s}?permanent=true")
        mesurer("suppression définitive", "DELETE", f"/subjects/{s}?permanent=true")
    with capsys.disabled():
        print("\nconnexions fermées par le registre, sans Connection: close du client :")
        for nom, (fermees, total) in comptes.items():
            print(f"  {nom:<34} {fermees}/{total}")
    gardees = [n for n in comptes if n.startswith(("règle", "enregistrement"))]
    assert gardees and all(comptes[n][0] == 0 for n in gardees), comptes
