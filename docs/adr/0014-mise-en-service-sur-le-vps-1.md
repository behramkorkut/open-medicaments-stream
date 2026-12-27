# ADR-0014 — Mettre la chaîne en service sur le VPS-1, au fil de la collecte

**Statut :** accepté (mission 10) · **Date :** 2026-11-19 · **Mission :** 10
**Remplace / remplacé par :** — · complète l'ADR 0001 (la collecte horaire)

## Contexte

Jusqu'à la mission 09, le VPS-1 ne faisait que collecter (ADR 0001). Les événements, le bus,
le silver et l'index ne tournaient que sur le Mac, à la main. Aucun changement de la BDPM
n'arrivait donc tout seul jusqu'à l'index, et beko ne veut plus de processus Pharmaflux sur son
Mac.

Les contraintes de départ :
- **le VPS-1**, relevé le 14/11 : 2 cœurs, 3,8 Go de mémoire, 28 Go de disque libres ;
- **le partage avec Alamel** : sa pré-production y reste installée, et elle doit pouvoir
  redémarrer à côté. Pharmaflux tient donc dans 2 Go résidents, conteneurs compris ;
- **aucun port entrant, aucun secret, aucun compte de Pharmaflux dans le groupe `docker`.**

Ce qui a été mesuré sur le VPS (`docs/rapports/mission-10/`) :
- **le premier remplissage** (14-15/11) : 3 h 51 min, dont 3 h 41 min pour encoder 75 605
  fragments à 5,7 fragments/s ;
- **l'observation**, du 15/11 au 11/12 : 627 passages horaires et 28 vérifications, tous complets
  sauf cinq passages du 20/11, dont l'étape `index` a été tuée par le plafond de mémoire.

## Décision

La chaîne tourne **sur le VPS-1, lancée par chaque passage de la collecte**, une commande à la
fois, sous un compte sans droits, dans des unités systemd durcies. L'archive reste la seule
source ; tout le reste est dérivé et se rebâtit.

**La topologie.**
- **Les conteneurs.** Redpanda et Qdrant tournent dans le projet compose `pharmaflux`, avec
  `docker-compose.yml` et un second fichier, `infra/vps/vps.yml`. Ils écoutent sur `127.0.0.1`
  et sont plafonnés à 1 Go et 512 Mo, sans échange. Ils démarrent par une unité système,
  `pharmaflux-conteneurs.service`, et les fichiers compose appartiennent à root.
- **Les comptes.** La collecte reste sous `pharmaflux`. La chaîne tourne sous
  `pharmaflux-chaine`, qui lit l'archive et écrit `/srv/pharmaflux/derive`. Un filtre `nft` lui
  ferme Internet et les ports d'Alamel.
- **Le code.** Une version par dossier, `/srv/pharmaflux/code/versions/<commit>/`, avec son
  `.venv` et son `VERSION`. La version en service est le lien `courante`, basculé de façon
  atomique sous le verrou de la chaîne. Chaque étape lance l'interprète de sa version.

**L'enchaînement** (`pharmaflux chaine …`).
- **`passer`, le passage horaire**, est lancé par `OnSuccess=` et `OnFailure=` de la collecte,
  par un complément qui ne change rien d'autre. Il enchaîne `evenements`, `schemas`, `publier`,
  `silver consommer` et `index mettre-a-jour`.
- **Le verrou.** Un `flock` : une seule commande à la fois. Quand il est tenu, la commande sort
  en code 0 avec une ligne, et le passage suivant rattrape.
- **Les échecs.**
  - Le seul échec circonscrit est `publier` en code 3, prouvé par `publication.json`, et jamais
    par une sortie texte. Tout autre échec arrête le passage.
  - Un format changé (index, extracteur, modèle, contrat, silver) est refusé avant toute étape,
    avec le geste à faire. Le témoin `derive/chaine/formats.json` porte ces formats.
- **`verifier`**, chaque jour à 03:40 UTC : `verifier-bus`, `silver verifier`, `index verifier`
  et `index etat --complet`.
- **`remplir`** rebâtit tout depuis l'archive. Il est lancé à la main, sous sa propre unité.
- **`etat`**, en texte et en JSON, ne lance rien, n'écrit rien et ne joint aucun service. Sa
  première ligne dit tout. Il donne aussi le délai de chaque archive, de son arrivée dans le
  manifeste à la fin de l'étape `index`, étape par étape.

**Le durcissement.**
- `MemoryMax=512M` sans échange, et `OOMPolicy=continue` : un processus tué se compte, il ne
  coupe pas l'unité.
- `CPUQuota=100%` pour le passage et la vérification, 150 % pour le remplissage, et
  `CPUWeight=20`.
- Un score d'exposition de 1,1 hors ligne et de 1,2 une fois installées, pour les trois unités
  de la chaîne (la collecte est à 1,3). `MemoryDenyWriteExecute` est retiré,
  parce que le Python d'uv n'a pas d'en-tête `GNU_STACK`.

## Conséquences

- **La BDPM va seule jusqu'à l'index.**
  - Les 22 passages porteurs d'événements ont un délai médian de 60,5 s. Le maximum est de
    18 253 s, le 20/11 ; le gros lot du 01/12 a pris 455 s.
  - Les fichiers servis vides sont écartés sans faire échouer la chaîne : 23 fois pour
    `CIS_InfoImportantes`.
- **La cible de 60 s du PRD n'est pas tenue**, et ce qui pèse est connu :
  - la chaîne attend la fin de la collecte entière, soit 25 s le plus souvent et 84 s une fois ;
  - l'étape `index` a un coût fixe de 14 s, mesuré du 15 au 19/11.

  La déclencher archive par archive changerait la collecte : c'est une autre décision.
- **La mémoire.**
  - Le groupe de la chaîne touche 512 Mo à chaque passage, mais c'est du cache.
  - Le plus gros processus est d'ordinaire celui des fragments, à 436 Mio au plus sur la seconde
    observation. Le seuil d'alerte est de 450 Mio.
  - **Le 20/11, le lot de la semaine (5 200 CIS) a fait tuer l'étape `index` cinq fois**, à
    514-515 Mio. Le sixième passage a fini seul. `index mettre-a-jour` encodait et écrivait un lot
    entier avec le modèle chargé.
  - Depuis le 24/11 (`b855b19`), elle encode d'abord dans le cache, par lots bornés, rend le
    modèle, puis écrit par requêtes bornées. Le lot du 01/12 (1 478 CIS) est passé en une fois, à
    429 Mio. Aucun lot de la taille du 20/11 n'est encore venu.
  - Du 18/11 à 16:17 au 19/11 à 05:17 UTC, après la relance d'Alamel et la construction d'une
    de ses images, les passages ont pris 1 à 2 s de plus, et l'étape `index` a perdu environ
    20 Mio de résident. La cause n'est pas établie. Alamel tourne toujours, et à l'état stable il
    ne pèse sur rien : l'effet est faible et sans conséquence.
- **Le disque est partagé.** Redpanda garde ses valeurs de développement, dont
  `storage_min_free_bytes` à 10 Mo : il remplirait le disque, Alamel compris, presque
  jusqu'au bout. `chaine etat` montre donc la place libre, 22 Gio sur 37,6 au 19/11. Une
  rétention du bus, ou un plancher plus haut, reste à décider si l'archive grossit.
- **Ce qui coûte.**
  - Chaque fichier que root lit passe par la branche, le contrôle de l'IeC, puis beko.
  - Un changement de format demande un geste écrit, et non une reprise silencieuse.
  - Rien de dérivé n'est sauvegardé : après une perte, on rebâtit en 4 h environ.
- **Le Mac est au repos.** Plus de conteneur ni de tâche planifiée : il ne garde que le
  développement, les tests et la copie de l'archive. `rapatrier.sh` est à lancer chaque semaine par
  beko ; la copie est à jour au 11/12, après quatre semaines sans rapatriement. Un seul écrivain par
  famille : le VPS pour la BDPM et Open Medic, le Mac pour les avis de la HAS, que
  `rapatrier.sh` ne ramène donc jamais.
- **À surveiller.**
  - Le résident des fragments : il suit la taille du silver, sans dériver pendant l'observation.
  - La place libre du disque.
  - Qdrant à son plafond : le 29/11, `memory.peak` est à 512,0 Mio, avec un compteur `max` de
    4 523 (0 le 17/11), inchangé le 09/12. Aucun processus n'a été tué, et l'anon n'est que de
    27 Mio : le noyau reprend le cache des segments. Les vérifications de chaque nuit ne sont donc
    pas en cause ; le lot du 20/11 l'est probablement, sans preuve.
  - **Le pic de l'étape `index` à 499 Mio**, le 09/12 à 00:17 UTC, pour 104 CIS. C'est le processus
    principal, et la cause n'est pas trouvée (`docs/rapports/mission-10/pic-index-09-12.md`).
    - **Le risque** : la marge n'était que de 13 Mio. Si le pic dépend des textes et passe 512 Mio
      dans un même appel à l'encodeur, la chaîne se bloque à cet appel jusqu'à un geste.
    - **La mission 11 l'a rejoué sans le reproduire** (26/12) : 80 processus neufs sur le runner de
      la CI, sous les limites de l'unité, de 392 à 394 Mio, aucun tué. Ni les lots ni les fils ne
      changent. Le runner n'est pas le VPS, et un pic rare reste possible : la cause est inconnue.
    - Chaque ligne d'avancée de l'étape donne maintenant le maximum du processus. Un nouveau
      passage au-dessus de 450 Mio se situera donc dans le journal, et rouvrirait la décision
      (`docs/rapports/mission-11/conclusion-pic.md`).
  - **Un arrêt pendant la conclusion d'un passage** (SIGTERM après la dernière étape, pendant que
    la chaîne interroge Qdrant) perd la ligne de ce passage au journal ; ce que les étapes ont
    écrit reste. La fenêtre est courte. Le correctif a été reporté à la mission 11, pour ne pas
    changer le code observé.
    - **Corrigé par la mission 11** (`66c72cc`) : les signaux sont ignorés dès la dernière étape
      rendue, et Qdrant a 5 s pour répondre. Le VPS n'en profite qu'après le dépôt de cette version.
  - L'âge de la dernière vérification.
  - Un passage à vide qui dépasserait la minute : il faudrait un court-circuit quand le silver
    n'a rien reçu.
- **Un écart connu.** Les variables `MONITOR_*` n'arrivent pas au passage : systemd voit deux
  déclencheurs, la même collecte par `OnSuccess=` et par `OnFailure=`. Le champ `declencheur`
  est donc vide. Il n'est qu'informatif, et le correctif a été reporté à la mission 11.
  - **Corrigé par la mission 11** (`66c72cc`) : le champ se lit dans le manifeste, où il nomme le
    dernier passage de collecte. Les unités ne changent pas. Le VPS n'en profite qu'après le dépôt
    de cette version, et les passages déjà écrits au journal gardent un champ vide.

## Options écartées

| Option | Pourquoi pas |
|---|---|
| Un minuteur propre à la chaîne, ou au démarrage | un déclencheur de plus ; la collecte rattrape déjà après un redémarrage (`Persistent=true`) |
| Attendre quand le verrou est tenu | un passage bloqué en cache un autre ; le suivant rattrape une heure plus tard au plus |
| Le compte de la chaîne dans le groupe `docker` | un accès root ; la chaîne joint les services par leurs ports locaux |
| Le code par un clone de git sur le VPS, mis à jour sur place | sans version par dossier, un passage pourrait mélanger deux versions ; `git archive` et une bascule sous le verrou l'évitent |
| Un fichier d'environnement ou un dossier de travail dans les unités | systemd les lit en root, et suivrait un lien vers du code que le codeur écrit |
| Un plafond processeur dans `vps.yml` | Redpanda tient sur un cœur (`--smp=1`), et Qdrant ne travaille fort que pendant une construction |
| Rester sur le Mac | le Mac dort, et beko n'en veut plus pour ce qui tourne en continu |

## Références

- PRD §2.2 (délai de traitement) et §10.1 (sauvegarde).
- Ordre de la mission 10 et ses addendums.
- `infra/vps/README.md` (la procédure) et `infra/agents/vps/README.md` (le compte du codeur).
- `docs/rapports/mission-10/` : `mesures-remplissage.md`, `palier-2.md`, `palier-4.md`,
  `observation.md`, `incident-index-20-11.md`, `pic-index-09-12.md`.
- ADR 0001 (la collecte), 0006 (le garde-fou de volume), 0007 (le bus), 0009 (le silver), 0011
  (l'index).
