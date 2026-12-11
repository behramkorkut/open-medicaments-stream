# Mission 10 — contrôle de la réponse à la relecture 1 (IeC)

**Date** : 11/12/2026 · commit contrôlé : `319514f`.

**Verdict : accepté. Le bloquant est levé dans le code ; il reste l'essai de beko vers le VPS.**

## Ce que l'IeC a vérifié

- **Le périmètre** : `git diff b855b19 319514f -- src` est vide. Le code observé est celui qui part à la
  fusion. Les trois fichiers de relectures sont commités.
- **`rapatrier.sh`** : les deux exclusions sont ancrées à la racine, et le retard s'affiche avant et après.
  - Le motif de lecture de la date marche sur le vrai `collecte.jsonl` du Mac, et la ligne du VPS a la
    même forme. Le script lui-même n'a pas été lancé.
  - `--simuler` n'écrit plus rien. L'affichage unique dans ce mode est accepté.
- **Le test des retraits** exige maintenant que le témoin sans découpage dépasse la borne : il peut
  échouer.
- **Les tests relancés par l'IeC** sur le Mac : `test_rapatrier.py`, `test_has_collecte.py`,
  `test_index_maj_bornes.py` sans le vrai modèle, 43 passés, aucun sauté. `ruff` est conforme.
- **Les comptes** 5, 11, 17 et 28 sont corrigés, et le journal l'est par une ligne neuve.

## Les points signalés par le codeur

- **L'essai `prctl`** : la réponse est acceptée. Le trou a été fermé sur `main` le 14/11 (`a38436b`) :
  un nom de commande en variable est refusé. `pr.md` peut le dire.
- **La lecture de sa propre session** par `grep` et `sed -n`, après le refus d'un `cd` : acceptée. Le
  garde-fou interdit d'y écrire, pas d'y lire.

## Ce qui reste

1. Les tests HAS à horloge simulée (`controle-relecture-1.md`, dernière section), dans un commit de plus.
2. Le push de beko, puis la CI. `test_rapatrier.py` doit y être passé, pas sauté.
3. L'essai de beko : `rapatrier.sh --simuler`, puis la copie. Celle du Mac date du **14/11**, alors que
   l'ADR 0014 la dit hebdomadaire.
4. La relecture 2, limitée à ces commits.

## Le commit des tests HAS : `6696b6b`, accepté

- L'horloge des tests n'avance que par les pauses demandées. Les pauses attendues sont exactes, sans
  tolérance : les quatre tests gagnent en rigueur en même temps qu'en stabilité.
- `src/` et `uv.lock` sont identiques à `b855b19`.
- Relancé par l'IeC : `test_has_collecte.py`, 31 passés ; `ruff` conforme.

beko peut pousser `319514f` et `6696b6b` ensemble.

## L'essai de `rapatrier.sh` par beko, vers le VPS : conforme

beko a lancé la simulation, puis la copie, le 11/12 après 23 h UTC.
- **Le retard** : copie au 14/11 à 18:17:02 UTC avant, au 11/12 à 22:17:06 UTC après, comme le VPS.
- **Les avis de la HAS n'ont pas bougé** : 724 fichiers et `has-pages.jsonl`, mêmes empreintes avant et
  après (`29ae4073…`).
- **La BDPM est complète** : `collecte.jsonl` passe de 6 116 à 13 994 lignes, avec la même empreinte des
  deux côtés (`765097d6…`). Les 220 archives qu'il cite sont présentes et lisibles.

Le bloquant de la relecture 1 est donc levé, essai réel compris.

## La CI de `6696b6b` : verte

Run 48894035246, première tentative, sans réessai du registre.
- **`verifier`** : 1 048 passés, 19 sautés (courtier, Qdrant, vrai modèle). Les cinq tests de
  `test_rapatrier.py` y sont passés, avec le `rsync` de Linux.
- **`integration`** : 14 passés, puis 5 avec le vrai modèle.

## La relecture 2 (12/12) : CONFORME, quatre points non bloquants

| Point | Décision de l'IeC |
|---|---|
| 1. ce fichier absent du commit | à commiter tel quel, avec `relecture-2.md` |
| 2. journal et ADR 0014 dépassés par l'essai de beko | une ligne neuve au journal ; dans l'ADR, la copie est « à lancer chaque semaine par beko », à jour au 11/12 |
| 3. `pr.md` | à écrire maintenant, avec les cinq suites du tour 1 |
| 4. « VPS muet » non éprouvé | un test de plus, avec un faux `ssh` en échec à la lecture de la date. Le script ne change que par le commentaire sur la forme attendue de `passage_id` |

Ces changements sont petits et bornés : ils ne demandent pas de relecture 3. L'IeC les contrôle à la
revue finale.
