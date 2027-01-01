# État de l'IeC

Le point de reprise d'une session de l'ingénieur en chef. **Une session neuve le lit en premier**,
après `CLAUDE.md` et `docs/agents/processus.md`. L'IeC le tient à jour à chaque étape. beko le
committe sur `main`.

**Mis à jour le 01/01/2027 à 17:40 (heure de Paris), pour le passage à une session neuve de l'IeC.**

## Où on en est

**Mission 11 : close le 01/01/2027.** PR 12 fusionnée (`33d028d`), `f3d8cf6` en service sur le VPS,
vérification réussie, compte du codeur refermé, clé et bloc ssh retirés. L'IeC n'a pas lu les sorties
brutes du dépôt : une session parallèle les a rapportées. La vérification a duré 449,6 s, à comparer aux
suivantes. Le détail est dans `docs/rapports/mission-11/pr.md` et `docs/relectures/mission-11/`.

**Mission 12 : l'API en lecture, puis le serveur MCP.** Ordre écrit le 01/01/2027 :
`docs/missions/mission-12-api-et-mcp.md`, avec le PRD v1.3.
- **Décision de beko** : l'API puis le MCP, en local, sans hébergement ni paiement. L'API serait le
  produit, le MCP un canal d'accès. La demande payante reste à vérifier.
- Une seule couche de lecture ; les changements et l'historique d'abord ; aucun LLM, 0 $.
- **Le circuit** : trois paliers, contrôle à blanc avant chaque commit. Le §0 se commite avant la
  lecture de l'IeC, comme `CLAUDE.md` le dit.

## La prochaine étape

**Le §0 du codeur est attendu.** L'ordre et le PRD v1.3 sont poussés (`57763a6`), la branche
`mission-12-api-et-mcp` est créée au même commit, et la session du codeur est ouverte depuis le 01/01
vers 17:35. À 17:37, il n'avait encore rien écrit.

1. **Le codeur** rend `docs/rapports/mission-12/points-a-trancher.md`, le commite, et le signale dans
   `pharmaflux-codeur/docs/conversations/mission-12/conversation-Mission12-palier00.md`. Le signal est
   un numéro, par exemple `M12-P00-001`.
2. **L'IeC** lit le §0, refait les vérifications qui comptent, puis tranche dans l'**addendum 1**, en fin
   d'ordre, sur `main`. beko le committe et le pousse. L'IeC transmet alors un numéro au codeur.
3. **La CI de `57763a6`** (run 53166414550) tournait encore à 17:37 : lire son résultat. Seuls des
   documents ont changé ; celle de `1292ba4` est verte.

**Ce que l'addendum 1 doit trancher avec soin**
- **La mémoire de la fiche** : 406 Mio par le gold, 136 à 157 Mio pour l'état d'un CIS par le silver
  (mesures du §0 de la mission 11). Le seuil est de 512 Mo par processus.
- **Une réponse d'un seul instant**, même si la chaîne écrit pendant la lecture.
- **Le MCP** : il importe la couche de lecture, ou il appelle l'API. L'IeC n'a pas d'avis arrêté.
- **Le protocole MCP et Node.js 20** : l'IeC n'a lu que des résumés de recherche, pas les pages
  officielles. Le codeur doit citer la source, et l'IeC la vérifier.
- **Les dépendances** : deux semaines d'âge au moins, groupes à part. Le VPS installe avec `--no-dev`,
  ce qui n'écarte pas un groupe mis par défaut (`default-groups`).

**Les refus connus du garde-fou, pour l'IeC** : `gh auth status`, `gh label list`, `git remote`, et une
commande git après un `cd -`. beko vérifie lui-même son compte `gh`.

Ne jamais faire de rebase de `main` : les documents citent des numéros de commits.

## Les sessions

| Rôle | Session | Dossier | Modèle |
|---|---|---|---|
| IeC | session neuve, à partir du 01/01/2027 | `pharmaflux/` (`main`) | Claude Opus 5.6 |
| Codeur m12 | « Codeur - pharmaflux - Mission 12 API et MCP » (`ListAgents` donne l'adresse) | `pharmaflux-codeur/` | Claude Opus 5.6 |
| Relecteur m12 | session neuve, après le palier 3 | `pharmaflux-relecteur/` | Claude Opus 5.5 |

## Les règles qui comptent maintenant

- **Le circuit par fichier** (depuis le 26/12) : chaque entrée a un numéro (`M12-P01-XXX`) et un
  horodatage. Elle s'ajoute en fin de fichier et ne se modifie jamais. Le signal à l'autre session
  ne transmet **que le numéro**. Détail dans `processus.md`.
- **Committer et pousser** (règle de beko, le 26/12) : le codeur ne committe qu'après le contrôle à
  blanc de l'IeC, et ne propose jamais à beko de committer ni de pousser. Seul l'IeC donne ces
  commandes à beko, après avoir vérifié le compte `gh` attendu (`behramkorkut`).
- **L'IeC** écrit les contrôles dans `pharmaflux-codeur/docs/relectures/mission-12/`, et ses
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

- **Avant toute ouverture au public** (beko) : la demande, les licences pour un usage commercial, la
  qualification de dispositif médical, l'hébergement et l'authentification.
- **Sans mission prévue** : l'interface Streamlit, l'évaluation de l'assistant dans la CI, les liens par
  dossier et le regroupement des citations (mission 09).
- **Facultatif pour beko** : l'heure de sa connexion au VPS le 09/12, à rapprocher du pic de
  00:17 UTC (commande dans l'addendum 1 de la mission 11, « Les commandes pour beko »).
