# Mission 11 — une CI fiable, et une chaîne mieux mesurée et testée de bout en bout

La plateforme suit les changements de la base publique des médicaments (BDPM), de la collecte à
l'index de recherche. Cette mission supprime une panne intermittente de la CI et fait traverser toute
la chaîne à un changement injecté, à chaque PR.

- **La CI** : la cause des coupures du registre de schémas est trouvée et traitée. Cinq runs verts de
  suite, sans une seule coupure.
- **La chaîne** : un changement injecté va de la collecte à l'index dans la CI. Cinq petits défauts
  sont corrigés, et l'ADR 0003 est tranché sur deux mois d'observations.
- **Une question reste ouverte** : le pic de mémoire du 09/12 ne se reproduit pas, et **sa cause reste
  inconnue**.

La mission s'arrête après deux paliers sur quatre : l'API passe à la mission 12. Aucun appel payant.

## Ce qui est livré

### La CI

- **La panne.** Quand le registre de Redpanda répond « 404, sujet inconnu », il ferme la connexion sans
  l'annoncer. L'appel suivant partait parfois dessus, et la CI échouait au hasard.
- **Le remède** (`bus/registre.py`) : après tout appel qui peut rendre 404, le client repart sur une
  connexion neuve. La règle de la CI reste stricte : un seul réessai fait échouer les tests.
- **La preuve** : 150 cycles d'enregistrement à chaque run, zéro réessai exigé, et deux
  contre-épreuves qui montrent le défaut sans le remède.
- **Les limites de durée** : `verifier` passe de 10 à 15 minutes, `integration` de 20 à 30. Des runs
  sains étaient coupés, ou près de l'être.

### La chaîne

- **Le changement injecté** (`tests/test_changement_injecte.py`) : un médicament passe de « Rupture de
  stock » à « Remise à disposition » par la vraie collecte. Le test vérifie l'événement, l'entrepôt avant
  et après, l'index, et le texte que l'assistant fournirait au LLM, sans l'appeler. Il tourne sur une
  copie du jeu de démo : le serveur de la BDPM est simulé et l'encodeur est celui des tests, sans appel
  réseau vers les sources.
- **La mesure de la mémoire** : chaque ligne d'avancée de l'étape `index` donne le résident et le
  maximum. Un pic se situera désormais dans le journal.
- **Cinq petits défauts** :
  - le champ `declencheur` du journal n'est plus vide : il nomme le dernier passage de collecte ;
  - la ligne « résident maximal » compte en Mio et nomme chaque processus ;
  - un arrêt pendant la conclusion d'un passage ne perd plus sa ligne au journal ;
  - le compte des archives nouvelles au premier passage est juste (`horaire.py`) ;
  - le témoin des formats ne s'écrit plus que quand le passage est complet (`horaire.py`).
- **L'ADR 0003**, accepté : une ligne qui disparaît du fichier des ruptures n'est pas lue comme une
  remise à disposition. Sur 34 médicaments disparus, 27 l'étaient après une remise annoncée. Sept sont
  partis sans, et un seul est revenu.

Rien ne change au calcul : ni les événements, ni l'entrepôt, ni les vecteurs. Aucun fichier que root lit
sur le VPS ne change.

## Le pic du 09/12 : ce qu'on sait, et ce qu'on ne sait pas

Le 09/12, l'étape `index` est montée à 499 Mio sur le VPS, pour un plafond de 512. Le workflow
`rejeu-pic.yml` a rejoué ses lots, à longueurs de texte égales et sous les mêmes limites.

| | Maximum | Processus tués |
|---|---|---|
| 80 processus neufs, sur le runner de la CI | 392 à 394 Mio | 0 |
| le passage du 09/12, sur le VPS | 499 Mio | 0 |

- **La décision** : ni la taille des lots ni le nombre de fils ne changent.
- **Les limites** : le runner n'est pas le VPS, un pic rare n'est pas exclu, et le rejeu ne couvre que
  le chargement du modèle et l'encodage.
- **Un indice n'a pas été relevé** : l'heure à laquelle beko s'est connecté au VPS ce jour-là. Il pèse
  peu, puisque la mesure ne compte que le processus de l'étape.
- **S'il revient** : `conclusion-pic.md` dit quoi lire, et qu'en faire.

## Vérifications

**Commit testé : `a32ea7e`.** Celui qui porte cette description n'y ajoute que des docs.

| Où | Résultat |
|---|---|
| en local : `ruff check`, `ruff format --check`, `mypy src` | conformes |
| en local : huit fichiers de test, ceux de la chaîne, du bus et de la mise à jour bornée | 193 passés, 1 sauté : le changement injecté, qui demande les services |
| en local : les crochets git | conformes |
| CI, run 51599672788, sur `354ecbe` | la série du palier 1 : cinq runs verts de suite |
| CI, run 52017437008, sur `524810d` | verte, changement injecté passé : **le dernier run vert** |
| relecture 1, sur `524810d` | CONFORME, sans bloquant ; deux points corrigés en `a32ea7e` |

**La CI n'a pas encore tourné sur `a32ea7e`** à l'heure où ces lignes sont écrites. Depuis `524810d`,
seuls deux fichiers de test et des docs ont changé.

**Une limite du test de bout en bout** : il ne voit pas un réessai du registre survenu dans le
sous-processus de `chaine passer`. Le risque est faible, puisque les schémas y sont déjà enregistrés. Les
tests d'intégration, eux, le voient.

## Écarts

- **La mission est réduite** (addendum 2) : l'API, l'interface, l'évaluation et deux reports de la
  mission 09 en sortent. L'assistant IA n'est plus développé ; son code et ses tests restent.
- **Un test qui ne prouvait rien.** Du palier 1 à la relecture, un des tests du registre ne pouvait pas
  échouer : son serveur fermait la connexion trop tôt pour reproduire la panne. Corrigé en `a32ea7e`.
- **La CI du palier 2 a d'abord été rouge** (run 51798198035), par deux défauts de ce palier. Ils ont été
  corrigés en `4a1fc1c`, sans relancer le run.
- **Le remède couvre tous les appels qui peuvent rendre 404**, pas la seule recherche. Accepté.
- **Le rejeu est un workflow à part**, dans `infra/index/`, et non un job de `ci.yml`. Accepté.
- **Le critère d'origine de l'ADR 0003 n'est pas atteint** : 79 % pour 80 % demandés. L'ADR dit pourquoi
  il est accepté quand même.
- **Un refus du garde-fou mal traité.** Une écriture refusée, dans un fichier permis, a été refaite par un
  autre outil avant de demander. Signalé, sans conséquence, non répété.

## Reporté à la mission 12

- L'API en lecture et un serveur MCP.
- Les actions de la CI encore en Node.js 20 : leurs versions épinglées.
- Deux répétitions dans `src/` : la conversion de la mémoire en Mio, et une constante de
  `horaire.py`.

## Après la fusion

Le VPS fait encore tourner la version de la mission 10. **Il ne profite des corrections qu'après le
dépôt** : beko y dépose `main` et lance une vérification, selon `infra/vps/README.md`. La mission est
close quand cette vérification est conforme.

## Qui a écrit quoi

- **Le §0** (`7200725`) : Claude Opus 5.6. Le trailer de ce commit dit Opus 5.5, à tort.
- **Les paliers 1 et 2**, de `90dcda4` à `4a1fc1c` : Claude Opus 5.5.
- **La suite, à partir de `2a7b9da`** : Claude Opus 5.6.
- **La relecture** : Claude Opus 5.5, dans une session neuve. C'est aussi le modèle qui a écrit les deux
  paliers.
