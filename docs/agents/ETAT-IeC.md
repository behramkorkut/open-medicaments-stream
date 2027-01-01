# État de l'IeC

Le point de reprise d'une session de l'ingénieur en chef. **Une session neuve le lit en premier**,
après `CLAUDE.md` et `docs/agents/processus.md`. L'IeC le tient à jour à chaque étape. beko le
committe sur `main`.

**Mis à jour le 01/01/2027, à l'écriture de l'ordre de la mission 12 (heure de Paris).**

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

1. **beko** committe l'ordre et le PRD sur `main`, pousse, prépare la mission, puis ouvre la session du
   codeur.
2. **Le codeur** rend le §0 et l'écrit dans
   `pharmaflux-codeur/docs/conversations/mission-12/conversation-Mission12-palier00.md`.
3. **L'IeC** tranche dans l'addendum 1. À vérifier d'abord : la mémoire de la fiche, la révision du
   protocole MCP que parlent les clients de beko, et les versions des dépendances.

Ne jamais faire de rebase de `main` : les documents citent des numéros de commits.

## Les sessions

| Rôle | Session | Dossier | Modèle |
|---|---|---|---|
| IeC | ouverte le 26/12 | `pharmaflux/` (`main`) | Claude Opus 5.6 |
| Codeur m12 | session neuve, à ouvrir | `pharmaflux-codeur/` | Claude Opus 5.6 |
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
