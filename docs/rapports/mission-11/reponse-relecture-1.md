# Mission 11 — réponse à la relecture 1

**Relecture** : `docs/relectures/mission-11/relecture-1.md`, CONFORME sur `524810d`, sans bloquant.
**Portée** : les deux points à corriger et une remarque, selon le tri de l'IeC (`M11-PCL-002`). Ni
`src/` ni `infra/` ne changent.

## À corriger

### 1. Le test du registre ne pouvait pas échouer : corrigé

Le constat est juste, et je l'ai reproduit. Le serveur de test fermait la connexion tout de suite :
`httpx` le voyait avant de la réutiliser, et rien n'était coupé.

- **La fermeture est maintenant tardive** : 50 ms après le 404 (`_RegistreLocal.RETARD_S`), quand
  l'appel suivant est déjà parti. La docstring dit ce que le test reproduit.
- **Une contre-épreuve permanente** :
  `test_contre_epreuve_sans_le_remede_la_fermeture_tardive_coupe_des_appels`. Elle vide
  `registre.FERMER`, fait 10 enregistrements, et demande au moins un réessai, sans compte exact.
- **L'isolement** : la fixture automatique `reessais_isoles` (`tests/conftest.py`) remplace
  `REESSAIS` pour tout test sans le marqueur `integration`. Elle couvre donc la contre-épreuve, et
  ses réessais n'atteignent pas le compte de la session.
- **La durée** : 0,56 s. `dormir` est injecté, sans attente entre deux essais.

Réessais mesurés sur le Mac, hors pytest, 12 séries de 10 enregistrements par ligne :

| Fermeture | Sans le remède | Avec le remède |
|---|---|---|
| immédiate (l'ancien test) | 0 dans les 12 séries | 0 dans les 12 séries |
| 50 ms après le 404 | **10 sur 10 dans les 12 séries** | **0 dans les 12 séries** |

Les quatre tests du serveur local ont été relancés 12 fois de suite : 4 passés à chaque fois. Le
rapport du palier 1 porte une ligne datée.

### 2. L'ADR 0003 se contredisait : corrigé

Le trandolapril (CIS 62961098) est bien l'un des sept départs directs : je l'ai relu dans le compte
refait sur la copie de l'archive (parti le 09/12 depuis une tension). Il est le seul revenu.

- L'ADR dit maintenant : sept médicaments sur 34 partis sans remise annoncée, le trandolapril
  compris ; un seul revenu, avec une remise publiée après coup ; six toujours absents au 24/12.
- J'ai aussi repris la puce des observations (« Sept médicaments… »), pour que les trois passages
  disent la même chose.
- Le compte (34, 27, 7), le tableau et la décision ne changent pas.
- La formule n'est nulle part ailleurs dans `docs/` ni dans `README.md`, hors de la relecture et de
  la conversation.

## Remarques

| Remarque | Réponse |
|---|---|
| la contre-épreuve de la 4d attrape toute `AssertionError` | **corrigé** : l'assertion du contenu porte un message (`FRAGMENT_PERIME`), et `match=` le vise |
| le test D ne voit pas un réessai du registre dans `chaine passer` | à dire dans `pr.md`, sans changement |
| l'heure de connexion de beko au VPS le 09/12, non relevée | à dire dans `pr.md` |
| les répétitions (`ru_maxrss` en Mio, `GENRE_REMPLISSAGE`) | reportées à la mission 12 par l'IeC |
| la longueur des rapports et des synthèses | rien à réécrire ; j'y veillerai dans `pr.md` |

## Vérifications

| commande | résultat |
|---|---|
| `uv run ruff check .` | conforme |
| `uv run ruff format --check .` | 411 fichiers conformes |
| `uv run mypy src` | aucune erreur, 101 fichiers |
| `uv run pytest -q tests/test_bus.py tests/test_changement_injecte.py` | 33 passés, 1 sauté (le test D, sans dérivé) |

La suite complète n'a pas tourné sur le Mac : elle se lira dans la CI. Aucun refus du garde-fou.
