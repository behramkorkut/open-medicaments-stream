# Mission 11 — contrôle du palier 2 (IeC)

**Date** : 25/12/2026 · commit contrôlé : `66c72cc`.

**Verdict : C, D et E sont acceptés. B demande une retouche avant le push, parce que le rejeu ne
peut pas être lancé tel qu'il est écrit.**

## Ce que l'IeC a relancé

- `ruff check` conforme ; `mypy src` sans erreur sur 101 fichiers.
- `test_chaine.py`, `test_chaine_horaire.py`, `test_rejeu_pic.py`, `test_changement_injecte.py` et
  `test_index_maj_bornes.py` : 102 passés, 1 sauté. Le test sauté est le test D, qui demande le
  dérivé de la CI.

## B. Le pic : une retouche bloquante

**La mesure est acceptée.** Le maximum `ru_maxrss` à chaque ligne d'avancée, et la ligne « modèle
chargé » avant le premier texte : c'est ce que l'addendum demandait. Ne rien écrire quand il n'y a
rien à encoder est juste.

**Le rejeu ne peut pas être lancé avant la fusion.** GitHub ne lance un workflow par
`workflow_dispatch` que si son fichier existe sur la branche par défaut. `rejeu-pic.yml` n'existe
que sur la branche de la mission. La commande `gh workflow run rejeu-pic.yml --ref …` échouerait
donc. Or B se conclut sur une série de mesures **avant** la fusion.

**La retouche** : un second déclencheur, par étiquette de la PR, qui reste à la demande et ne
bloque rien.

```yaml
on:
  workflow_dispatch: …            # inchangé, utile après la fusion
  pull_request:
    types: [labeled]
jobs:
  rejeu:
    if: github.event_name == 'workflow_dispatch' || github.event.label.name == 'rejeu-pic'
```

- Le nombre de répétitions prend 20 quand l'entrée est absente :
  `REPETITIONS: ${{ inputs.repetitions || '20' }}`.
- Les autres événements de la PR ne déclenchent pas ce workflow, puisque seul `labeled` est
  retenu. Une autre étiquette donne un job sauté, qui ne bloque rien. Écris-le dans le commentaire
  d'en-tête.
- Dans ton rapport, donne à beko ces deux commandes : `gh label create rejeu-pic`, une seule fois,
  puis `gh pr edit 12 --add-label rejeu-pic`. Pour relancer le rejeu, il retire l'étiquette puis la
  remet.

**Un défaut à corriger dans le même commit** : `E5Onnx.preparer()` charge la session dans un
`assert`. Sous `python -O`, les `assert` sont retirés, et le modèle ne serait alors pas chargé.
L'effet de bord ne doit pas dépendre d'un `assert`. Écris par exemple
`if self._session is None: raise RuntimeError(...)`, ou un appel explicite au chargement.

## C. Les petits défauts : acceptés

- **Le déclencheur** se lit dans le manifeste, et aucun fichier que root lit ne change. Le cas de
  la collecte tuée avant d'écrire est bien décrit : le déclencheur reste alors celui du passage
  précédent.
- **Les unités** : la ligne passe en Mio, avec « processus principal » et « fragments ». La
  correction du diviseur (`1 << 20` au lieu de `1 000 000`) est juste.
- **La conclusion** : les signaux sont ignorés dès la dernière étape rendue et dans les deux
  branches d'erreur, et Qdrant a 5 s. La contre-épreuve, qui neutralise `ignorer_les_signaux`,
  prouve que le test détecte le défaut de la mission 10.
- **`horaire.py:131`** : le repère est maintenant le remplissage. Sans remplissage dans le journal,
  aucune archive n'est comptée, comme avant. **`horaire.py:211`** : le témoin s'écrit en code 0
  seulement.

## D. Le changement injecté : accepté, sous réserve de la CI

- L'injection passe par la vraie collecte, avec `executer_passage` et un `MockTransport`, sur une
  copie du jeu. Le changement ne vit que dans le test.
- Les cinq vérifications y sont : l'événement, le silver de part et d'autre de l'observation,
  l'index avec `index verifier`, `preparer` sans appel, et le délai affiché sans seuil.
- **À surveiller** : la collecte se fait à l'heure réelle, et l'index franchit donc toutes les
  bascules de jour depuis le 27/10. Ce coût grandit chaque jour. Ton rapport sur la CI donnera la
  durée de cette étape. Si elle dépasse quelques minutes, c'est une question pour l'IeC, pas une
  correction à faire seul.
- **Le test n'a jamais tourné.** La CI du commit retouché en sera la première preuve. Elle doit
  être verte, avec le test D passé et non sauté.

## E. L'ADR 0003 : accepté

Le compte est fait sur la copie du 25/12, avec la borne écrite. Le tableau donne les trois unités.
L'ADR dit franchement que le critère d'origine n'est pas atteint (79 % au lieu de 80 %), explique
pourquoi l'unité change, et garde la lecture prudente. Rien ne change au calcul. C'est le bon
traitement.

## Ce qui suit

1. Un commit : le déclencheur par étiquette, l'en-tête du workflow, `preparer()` sans `assert`, et
   le rapport mis à jour (commandes de beko). Ce fichier est commité tel quel avec lui.
2. beko pousse. La CI de la PR doit être verte, avec le test D passé. Ce run ne relance pas la série
   de cinq.
3. beko pose l'étiquette `rejeu-pic`. Tu lis l'artefact et tu conclus B sur cette série, selon la
   table du §0, dans `docs/rapports/mission-11/conclusion-pic.md`.
4. Le contrôle de cette conclusion ferme le palier 2. Viendra ensuite la relecture (Claude Opus 5.6).
