# État de l'IeC

Le point de reprise d'une session de l'ingénieur en chef. **Une session neuve le lit en premier**,
après `CLAUDE.md` et `docs/agents/processus.md`. L'IeC le tient à jour à chaque étape. beko le
committe sur `main`.

**Mis à jour le 26/12/2026 à 23:22 (heure de Paris).**

## Où on en est

**Mission 11 : fiabiliser la CI et la chaîne.** Branche `mission-11-fiabiliser-puis-api`, PR 12 en
brouillon sur `behramkorkut/open-medicaments-stream`.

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
  - `2a7b9da` : sa limite passe à 30 minutes. Accepté, **pas encore poussé**.
  - Le rejeu du pic (run 52012694812) : 80 processus neufs, de 392 à 394 Mio, aucun tué. Le pic du
    09/12 ne se reproduit pas, sa cause reste inconnue.
  - `bdef9f8` : la conclusion de B (`conclusion-pic.md`), acceptée, **pas encore poussée**. Contrôle
    `controle-conclusion-pic.md`. Rien ne change au calcul.
  - `524810d` : l'ADR 0014 dit les deux défauts corrigés. Accepté, **pas encore poussé**.
- **Conversation avec le codeur** :
  `pharmaflux-codeur/docs/conversations/mission-11/conversation-Mission11-palier02.md`.
  La dernière entrée est `M11-P02-022` (IeC), écrite le 26/12 à 23:22. Le fichier est committé
  jusqu'à `M11-P02-020` ; la suite partira avec le prochain commit du codeur. La conversation continue
  dans `conversation-Mission11-cloture.md` (`M11-PCL-001`).
- **Les modèles** : beko garde Claude Opus 5.6 (26/12). L'addendum 3 (`4e9080d`)
  l'écrit, et passe la relecture à Claude Opus 5.5.

## La prochaine étape

1. **beko pousse la branche** : `2a7b9da`, `bdef9f8` et `524810d` ensemble, une seule CI. Le compte `gh`
   actif doit être celui du dépôt : avec un autre compte, la lecture marche, mais une écriture
   répond 404.
2. **`main` ne se pousse pas encore.** Un push de `main` lance aussi la CI, et `main` n'a pas les
   correctifs de la mission 11 : trois de ses quatre derniers runs sont rouges. Ses commits locaux
   partiront au moment de la fusion.
3. **Lire la CI du push de la branche** quand beko dit qu'elle est finie. Elle doit être verte.
4. Ensuite viennent la relecture par Claude Opus 5.5 (`/relire-mission 11`, lancée par beko dans
   `pharmaflux-relecteur/`), puis `pr.md` (qui dira que le §0 a été écrit sous Opus 5.6, et quels modèles ont codé),
   la revue finale, la fusion, et le dépôt sur le VPS par beko. Pour le dépôt, beko rouvre le
   compte du codeur le jour même, selon la procédure « Mettre à jour après la clôture ».
   La conversation de cette phase est dans `conversation-Mission11-cloture.md`.

## Les sessions

| Rôle | Session | Dossier | Modèle |
|---|---|---|---|
| IeC | session neuve du 26/12 | `pharmaflux/` (`main`) | Claude Opus 5.6 |
| Codeur m11 | session neuve du 26/12, `local_5df76c4d-72f6-494d-be4b-a25c2c66a83e` | `pharmaflux-codeur/` | Claude Opus 5.6 (addendum 3) |
| Relecteur m11 | pas encore lancé | `pharmaflux-relecteur/` | Claude Opus 5.5 (addendum 3) |

## Les règles qui comptent maintenant

- **Le circuit par fichier** (depuis le 26/12) : chaque entrée a un numéro (`M11-P02-XXX`) et un
  horodatage. Elle s'ajoute en fin de fichier et ne se modifie jamais. Le signal à l'autre session
  ne transmet **que le numéro**. Détail dans `processus.md`.
- **L'IeC** écrit les contrôles dans `pharmaflux-codeur/docs/relectures/mission-11/`, et ses
  entrées dans le fichier de conversation. Il ne committe ni ne pousse jamais. Son git est en
  lecture, plus `git fetch`. `gh` est en lecture seulement : `gh api`, `gh run rerun`, `gh pr …`
  en écriture et `git push` sont à beko.
- **Le VPS** : le compte du codeur est fermé depuis le 22/12. Plus aucun agent n'y accède. Les
  relevés passent par beko (`ssh vps1`). Ne jamais recopier une IP ni un nom d'hôte.
- **Alamel** : son dépôt est en lecture seule. Ne jamais toucher à ses conteneurs (`alamel-*`)
  sur le VPS-1 ni sur le Mac.
- **Le Mac** : rien de Pharmaflux n'y tourne en continu. Aucune suite complète ni vrai modèle sans
  prévenir beko.
- Un refus du garde-fou se signale, et ne se contourne jamais.

## Les reports

- **Mission 12** (API en lecture et serveur MCP), avec le PRD v1.3, qui corrige le §7.5 (le crédit
  est caduc). Questions pour son §0 : l'hébergement public et l'authentification sur le VPS
  partagé avec Alamel ; les licences des sources pour un usage commercial ; le refus médical et la
  mention « pas un dispositif médical ».
- **CI** : `actions/checkout`, `actions/cache` et `astral-sh/setup-uv` visent encore Node.js 20.
  Leurs versions épinglées sont à mettre à jour, en mission 12.
- **Facultatif pour beko** : l'heure de sa connexion au VPS le 09/12, à rapprocher du pic de
  00:17 UTC (commande dans l'addendum 1, section « Les commandes pour beko »).
