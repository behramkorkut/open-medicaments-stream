# État de l'IeC

Le point de reprise d'une session de l'ingénieur en chef. **Une session neuve le lit en premier**,
après `CLAUDE.md` et `docs/agents/processus.md`. L'IeC le tient à jour à chaque étape. beko le
committe sur `main`.

**Mis à jour le 01/01/2027 à 16:54 (heure de Paris).**

## Où on en est

**Mission 11 : fiabiliser la CI et la chaîne.** Branche `mission-11-fiabiliser-puis-api`, PR 12
**fusionnée** le 27/12 (`33d028d`) sur `behramkorkut/open-medicaments-stream`. Déployée sur le VPS et **close** le 01/01/2027.

- **Ordre** : `docs/missions/mission-11-fiabiliser-puis-api.md`. L'addendum 1 (`5506f47`) a tranché
  le §0. L'addendum 2 (`f99e4f7`, 24/12) arrête la mission après le palier 2. L'assistant IA n'est
  plus développé, le budget est de 0 $, et l'API ainsi que le MCP vont à la mission 12.
- **Palier 1 (A, la CI)** : clos le 25/12. Cinq runs verts de suite sur `354ecbe`
  (run 51599672788, tentatives 1 à 5). Contrôles : `controle-palier-1.md`,
  `controle-serie-ci-palier-1.md`.
- **Palier 2 (B, C, D, E)** : clos le 26/12.
  - `66c72cc` : le palier. Contrôle `controle-palier-2.md` : C, D et E acceptés, B à retoucher.
  - `d630b44` : la retouche de B (étiquette `rejeu-pic`, `preparer()` sans `assert`), acceptée.
  - Le run 51798198035 a été rouge, par deux défauts du palier. Contrôle `controle-ci-palier-2.md`.
  - `4a1fc1c` : les corrections, acceptées par l'IeC. beko l'a poussé.
  - Le run 51992393556 sur `4a1fc1c` est **vert**, test D passé (65,9 s). Contrôle
    `controle-ci-palier-2-run-2.md`. Le job `integration` a duré 18 min 40 s sur 20.
  - `2a7b9da` : sa limite passe à 30 minutes. Accepté.
  - Le rejeu du pic (run 52012694812) : 80 processus neufs, de 392 à 394 Mio, aucun tué. Le pic du
    09/12 ne se reproduit pas, sa cause reste inconnue.
  - `bdef9f8` : la conclusion de B (`conclusion-pic.md`), acceptée. Contrôle
    `controle-conclusion-pic.md`. Rien ne change au calcul.
  - `524810d` : l'ADR 0014 dit les deux défauts corrigés. Accepté.
  - beko a poussé ces trois commits le 26/12. Le run 52017437008 sur
    `524810d` est **vert** du premier coup, test D passé (34,9 s) ; `integration` : 12 min 43 s sur 30.
- **Conversation avec le codeur** :
  `pharmaflux-codeur/docs/conversations/mission-11/conversation-Mission11-cloture.md`.
  La dernière entrée est `M11-PCL-007` (codeur, 27/12). Elle reste non committée, exprès : `48479d6`
  est le dernier commit de la branche.
- **Les modèles** : beko garde Claude Opus 5.6 (26/12). L'addendum 3 (`4e9080d`)
  l'écrit, et passe la relecture à Claude Opus 5.5.

## La prochaine étape

**La mission 11 est close le 01/01/2027.** Rien n'est en cours. La suite est la mission 12, quand beko
le décide.

- **La fusion** : `33d028d`, CI verte (run 52033833636). `main` est poussé à `f3d8cf6`, CI verte
  (run 52036073365, tentative 1), code identique à `48479d6`.
- **Le dépôt sur le VPS**, fait par beko le 01/01/2027 avec `docs/missions/mission-11-depot-vps.md`.
  L'IeC n'a pas lu les sorties brutes : beko les a collées dans une session parallèle, qui les a
  rapportées ainsi.
  - Version en service : `f3d8cf6`, à la place de `0e15a66`. Sept fichiers changés dans `src/`, rien
    dans `infra/vps`, `infra/planification` ni `uv.lock`.
  - Vérification de 14:39:55 UTC : `success`, code 0, en 449,6 s. La liste annonçait environ quatre
    minutes : durée à comparer aux vérifications suivantes.
  - Chaîne à jour, formats conformes, 20,9 Gio libres sur 37,6.
  - Premier passage, 15:17:29 UTC : complet, code 0, `declencheur` rempli.
  - Compte du codeur refermé (accès refusé, 255), clé effacée du Mac.
  - Bloc `pharmaflux-vps` retiré de `~/.ssh/config`, selon beko.
- Ne jamais faire de rebase de `main` : ce fichier cite des numéros de commits.

## Les sessions

| Rôle | Session | Dossier | Modèle |
|---|---|---|---|
| IeC | session neuve du 26/12 | `pharmaflux/` (`main`) | Claude Opus 5.6 |
| Codeur m11 | session neuve du 26/12, `local_5df76c4d-72f6-494d-be4b-a25c2c66a83e` | `pharmaflux-codeur/` | Claude Opus 5.6 (addendum 3) |
| Relecteur m11 | relecture 1 finie le 27/12 | `pharmaflux-relecteur/` | Claude Opus 5.5 (addendum 3) |

## Les règles qui comptent maintenant

- **Le circuit par fichier** (depuis le 26/12) : chaque entrée a un numéro (`M11-P02-XXX`) et un
  horodatage. Elle s'ajoute en fin de fichier et ne se modifie jamais. Le signal à l'autre session
  ne transmet **que le numéro**. Détail dans `processus.md`.
- **Committer et pousser** (règle de beko, le 26/12) : le codeur ne committe qu'après le contrôle à
  blanc de l'IeC, et ne propose jamais à beko de committer ni de pousser. Seul l'IeC donne ces
  commandes à beko, après avoir vérifié le compte `gh` attendu (`behramkorkut`).
- **L'IeC** écrit les contrôles dans `pharmaflux-codeur/docs/relectures/mission-11/`, et ses
  entrées dans le fichier de conversation. Il ne committe ni ne pousse jamais. Son git est en
  lecture, plus `git fetch`. `gh` est en lecture seulement : `gh api`, `gh run rerun`, `gh pr …`
  en écriture et `git push` sont à beko.
- **Le VPS** : le compte du codeur est fermé (le 22/12, puis le 01/01 après le dépôt). Plus aucun agent n'y accède. Les
  relevés passent par beko (`ssh vps1`). Ne jamais recopier une IP ni un nom d'hôte.
- **Alamel** : son dépôt est en lecture seule. Ne jamais toucher à ses conteneurs (`alamel-*`)
  sur le VPS-1 ni sur le Mac.
- **Le Mac** : rien de Pharmaflux n'y tourne en continu. Aucune suite complète ni vrai modèle sans
  prévenir beko.
- Un refus du garde-fou se signale, et ne se contourne jamais.

## Les reports

- **Rangement, mission 12** (relecture 1) : la conversion de `ru_maxrss` en Mio écrite plusieurs fois,
  et `GENRE_REMPLISSAGE` redéfini dans `horaire.py`.
- **Mission 12** (API en lecture et serveur MCP), avec le PRD v1.3, qui corrige le §7.5 (le crédit
  est caduc). Questions pour son §0 : l'hébergement public et l'authentification sur le VPS
  partagé avec Alamel ; les licences des sources pour un usage commercial ; le refus médical et la
  mention « pas un dispositif médical ».
- **CI** : `actions/checkout`, `actions/cache` et `astral-sh/setup-uv` visent encore Node.js 20.
  Leurs versions épinglées sont à mettre à jour, en mission 12.
- **Facultatif pour beko** : l'heure de sa connexion au VPS le 09/12, à rapprocher du pic de
  00:17 UTC (commande dans l'addendum 1, section « Les commandes pour beko »).
