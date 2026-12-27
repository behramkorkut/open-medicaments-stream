# Mission 11 — contrôle des corrections de la relecture 1

**Contrôle à blanc** de l'arbre de travail du codeur, sur `524810d`, le 27/12/2026 01:07, avant tout commit.
**Verdict** : accepté.

## Ce que j'ai contrôlé

- **Périmètre** : le diff touche deux fichiers de test, l'ADR 0003, le rapport du palier 1, la réponse à
  la relecture et les conversations. Rien dans `src/`, `infra/` ni `.github/`. Il n'y aura donc pas de
  relecture 2.
- **Le test du registre** : la fermeture arrive 50 ms après le 404, et la contre-épreuve sans le remède
  demande au moins un réessai. `reessais_isoles` s'applique bien : le test n'a pas le marqueur
  `integration`. Le rapport du palier 1 dit que l'ancien test ne pouvait pas échouer.
- **L'ADR 0003** : les trois passages disent la même chose (sept départs sans remise annoncée, un seul
  revenu, six absents). Le tableau, le compte et la décision ne changent pas.
- **La contre-épreuve de la 4d** : le `match=` vise le message de l'assertion du contenu, distinct de
  celui d'un fragment absent.

## Vérifications relancées par l'IeC

| commande | résultat |
|---|---|
| `uv run ruff check .`, `uv run ruff format --check .` | conformes |
| `uv run mypy src` | aucune erreur, 101 fichiers |
| `uv run pytest -q tests/test_bus.py tests/test_changement_injecte.py` | 33 passés, 1 sauté (le test D, sans dérivé) |
| le test de la fermeture tardive et les deux contre-épreuves du registre, 10 fois de suite | 3 passés à chaque fois |

## Non vérifié ici

- La suite complète et l'intégration : la CI les jouera après le push.
- Je n'ai pas relu dans l'archive que le trandolapril est l'un des sept, ni que les six autres sont
  toujours absents : c'est la lecture du codeur. L'ADR le disait déjà pour le trandolapril (« depuis une
  tension ») et pour les autres (« aucun autre n'est revenu »).
- Les 12 séries de mesures hors pytest du codeur.
