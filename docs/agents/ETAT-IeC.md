# État de l'IeC

Le point de reprise d'une session de l'ingénieur en chef. **Une session neuve le lit en premier**,
après `CLAUDE.md` et `docs/agents/processus.md`. L'IeC le tient à jour à chaque étape. beko le
committe sur `main`.

**Mis à jour le 02/01/2027 au soir (heure de Paris), CI du palier 1 de la mission 12 verte.**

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

**Le palier 1 est committé (`ffc361e`) et accepté**, après deux retouches. Le contrôle est dans
`docs/relectures/mission-12/controle-palier-1.md`, sur la branche. L'addendum 1 est sur `main` (`2c9d6d2`).

1. **Fait** : la branche est poussée et la **PR 13 est ouverte en brouillon**, à ne pas fusionner avant la fin.
2. **Fait** : sa CI est verte (run 53352326294, `ffc361e`) : 1 135 tests passés dans `verifier`, et le test
   `chaine` passé sur les vrais services dans `integration`. Cette CI n'a pas essayé `upload-artifact`,
   qui ne sert qu'en cas d'échec, ni `rejeu-pic.yml`.
3. **Le codeur** prépare le palier 2 (l'API). Il écrit le `pyproject.toml` prévu et la commande du verrou dans
   `conversation-Mission12-palier02.md`, et attend. L'IeC les vérifie, puis les donne à beko, pas avant le 03/01.
4. **À la clôture**, `publier-mission.sh` ne servira pas, parce qu'il crée une PR : un push, puis
   `gh pr edit` (titre et `pr.md`) et `gh pr ready`, par beko.

**À contrôler au palier 2** : `sqlalchemy` et `pydantic` déclarés sans qu'une version bouge ; la sonde de
Qdrant, tenue sous le verrou de lecture ; `Sec-Fetch-Site` ; l'attente bornée. **Au palier 3** : ce que fait le
MCP quand une réponse dépasse encore `caracteres_max`.

**Aux paliers 2 et 3** : `starlette` 1.11.2 au moins, donc pas de verrou avant le 03/01 ; `mcp` 2.4.1 possible
à partir du 07/01 ; les deux époques du protocole par un vrai processus `stdio`.

**Les refus connus du garde-fou, pour l'IeC** : `gh auth status`, `gh label list`, `git remote`, et une
commande git après un `cd -`. `gh run watch` est permis à l'IeC depuis le 02/01/2027.

**Le compte `gh` de beko** : le compte actif du Mac peut être son compte professionnel. Dans un onglet réservé
à Pharmaflux, `export GH_TOKEN="$(gh auth token --user behramkorkut)"`, puis `gh api user --jq .login` doit
répondre `behramkorkut`. Ne pas proposer `gh auth switch`, qui change le compte pour tous ses projets.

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
- **Avant tout `chaine remplir` sur le VPS** : le rejeu complet de deux mois a culminé à 570 Mio sur le Mac
  (§0 de la mission 12), et l'unité est plafonnée à 512 Mo. À mesurer sous Linux d'abord.
- **Une alerte à la collecte** quand la date d'un fichier source recule (vu du 10 au 20/11).
- **Sans mission prévue** : l'interface Streamlit, l'évaluation de l'assistant dans la CI, les liens par
  dossier et le regroupement des citations (mission 09).
- **Facultatif pour beko** : l'heure de sa connexion au VPS le 09/12, à rapprocher du pic de
  00:17 UTC (commande dans l'addendum 1 de la mission 11, « Les commandes pour beko »).
