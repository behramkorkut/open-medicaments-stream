# Mission 11 — contrôle de la série de CI du palier 1 (IeC)

**Date** : 25/12/2026 · commit testé : `354ecbe` · run `51599672788` (PR 12).

**Verdict : la série est faite. Le palier 1 est clos et le palier 2 s'ouvre.**

## La série

Cinq runs complets de suite, tous verts, sur le même commit. La première tentative est partie du
push de beko. Les quatre suivantes sont des relances du run entier (`gh run rerun`, sans `--failed`),
ce que l'addendum 1 permet pour allonger une série verte. Aucun job n'a échoué et aucun job n'a été
relancé seul.

| Tentative | Fin (UTC) | `verifier` (tests) | `integration` |
|---|---|---|---|
| 1 | 24/12 14:06 | 1 053 passés, 20 sautés, 6 min 50 s | 15 + 5 passés |
| 2 | 24/12 16:49 | 1 053 passés, 20 sautés, 7 min 27 s | 15 + 5 passés |
| 3 | 25/12 00:07 | 1 053 passés, 20 sautés, 8 min 33 s | 15 + 5 passés |
| 4 | 25/12 00:48 | 1 053 passés, 20 sautés, 7 min 23 s | 15 + 5 passés |
| 5 | 25/12 01:24 | 1 053 passés, 20 sautés, 6 min 15 s | 15 + 5 passés |

L'IeC a lu le journal de chaque tentative avant de demander la suivante.

- **Le registre** : les tests d'intégration tournent en mode « un saut est un échec ». Le test de
  reproduction (150 cycles, zéro réessai) est passé cinq fois. Pas une coupure.
- **La limite de 15 minutes** : les tests de `verifier` ont duré au plus 8 min 33 s. La marge suffit.
- **Les 20 tests sautés de `verifier`** sont ceux qui demandent un courtier. Ce job n'en a pas : c'est
  voulu, et ils tournent dans `integration`. Les lignes « Connection refused » du journal viennent de la
  vérification qui précède ces sauts.

## Une remarque pour plus tard

Les deux jobs avertissent que `actions/checkout`, `actions/cache` et `astral-sh/setup-uv` visent encore
Node.js 20, que GitHub fait déjà tourner sous Node.js 24. Rien ne casse aujourd'hui. Ces versions
épinglées sont à mettre à jour plus tard, **pas dans cette mission** : tout changement de `ci.yml` qui
n'est pas exigé rendrait la série moins probante. C'est un report pour la mission 12.

## Ce qui suit

1. Ce fichier est commité tel quel, avec le premier commit du palier 2.
2. Le palier 2 : B, C, D et E, comme l'addendum 1 les a acceptés. Rien n'a changé depuis, sauf que
   le budget est à 0 $.
3. Pour E, le compte se refait sur la copie rafraîchie par beko. Si cette copie n'est pas encore
   prête quand tu arrives à E, commence par B, C et D.
4. Le palier 2 change `ci.yml` (le job de rejeu de B, le test de D). La CI de la PR doit rester verte
   sur le commit du palier 2. Ce run-là compte aussi, mais il ne relance pas la série de cinq.
