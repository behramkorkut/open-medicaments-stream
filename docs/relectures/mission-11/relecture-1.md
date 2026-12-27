# Mission 11 — relecture 1
**Commit relu** : `524810d` (sommet de `mission-11-fiabiliser-puis-api`)
**Verdict** : CONFORME

Relecteur : Claude Opus 5.5, session neuve, sans le contexte du codeur. C'est le modèle qui a écrit
les paliers 1 et 2 (`7200725` à `4a1fc1c`), comme l'addendum 3 le dit.

Relu contre l'ordre et ses trois addendums (`git show main:docs/missions/mission-11-fiabiliser-puis-api.md`),
les rapports `palier-1.md`, `palier-2.md`, `conclusion-pic.md`, les six contrôles de l'IeC et la
conversation `conversation-Mission11-palier02.md`.

## Bloquants

Aucun.

## À corriger (non bloquants)

1. `tests/test_bus.py:999` — `test_aucun_reessai_quand_le_registre_ferme_sans_le_dire` **ne peut
   pas échouer sur le défaut qu'il décrit**. Je l'ai rejoué sans le remède (`registre.FERMER = {}`) :
   0 réessai sur 5 séries de 50. Son serveur ferme la prise tout de suite après le 404
   (`:953`). `httpx` voit donc la fermeture avant de réutiliser la connexion, et en ouvre une neuve.
   Ce n'est pas la course de Redpanda, où la fermeture arrive **après** le départ de l'appel suivant.
   La docstring (« la signature de Redpanda ») et le rapport du palier 1 en font pourtant l'un des
   trois tests du remède.
   - **Attendu** : rendre la fermeture tardive. J'ai essayé une variante, hors du dépôt : le serveur
     attend 50 ms après le 404, puis ferme (`time.sleep(0.05)` avant `close_connection = True`).
     Résultat : **20 réessais sur 20 sans le remède, 0 avec**. Le test devient alors probant, et sa
     contre-épreuve possible. Sinon, le dire dans sa docstring (un test de non-régression, qui ne
     reproduit pas la course), ou le retirer : le test 2 et sa contre-épreuve couvrent déjà le remède.
2. `docs/adr/0003-disponibilite-sens-d-une-ligne-qui-disparait.md:88` — la phrase se contredit :
   « une disparition sur cinq n'a pas de remise du tout, et la seule qui en a eu une l'a eue après
   coup ». Les 7 départs directs (21 %) comptent le trandolapril (parti depuis une tension, l. 71),
   qui a eu sa remise une semaine plus tard. Il y a donc 6 médicaments sur 34 sans remise du tout, et
   7 partis sans remise annoncée. La l. 83 (« les sept départs directs, qu'elle peut n'en avoir
   aucune ») a le même défaut.
   - **Attendu** : par exemple « sept sur 34 sont partis sans remise annoncée ; un seul est revenu,
     avec une remise publiée après coup ». Le compte et la décision ne changent pas. C'est un ADR
     accepté, lu par des recruteurs : chaque chiffre doit tomber juste.

## Remarques

- **La contre-épreuve de la 4d** (`tests/test_changement_injecte.py:310`) attrape toute
  `AssertionError`. Aujourd'hui, elle échoue au bon endroit : sur l'index périmé, c'est l'assertion
  du contenu du fragment (l. 161) qui tombe, je l'ai vérifié. Mais une assertion plus haut (par
  exemple « LARIAM a d'autres fragments ») la ferait aussi passer, pour une autre raison. Un
  `match=` sur le message la fixerait.
- **Le test D et la règle A2.** `REESSAIS` compte par processus. Les réessais du registre pendant
  `chaine passer` (étape `schemas`, sous-processus) ne font donc pas échouer la session `-m chaine`.
  Le risque est faible : les schémas sont déjà enregistrés, et aucune recherche ne rend 404. Le
  test pourrait vérifier qu'aucune ligne « registre : » ne sort du passage.
- **Des répétitions.** La conversion de `ru_maxrss` en Mio est écrite trois fois dans `src`
  (`cli.py:2105`, `construction.py:447`, et le repli de `construction.py:458`), et une quatrième dans
  `infra/index/rejouer_pic.py:40`. `_resident_max` pourrait réutiliser `construction.maximum_mio`.
  `horaire.py:34` redéfinit `GENRE_REMPLISSAGE` alors que `remplissage.GENRE` existe, et que le
  module importe déjà de `remplissage` (l. 28).
- **Les rapports.** `palier-2.md` fait 216 lignes, sans la ligne de justification que demande
  `processus.md` au-delà de 200. Sa synthèse fait 19 lignes, et celle de `palier-1.md` 16, pour 15 au
  plus. Les annexes des retouches expliquent l'écart. Rien à réécrire : c'est à garder en tête pour
  `pr.md`.
- **Le pic du 09/12.** `conclusion-pic.md` ne dit pas que l'indice facultatif de l'addendum 1 (l'heure
  de connexion de beko au VPS le 09/12) n'a pas été relevé. Il pèse peu, puisque `ru_maxrss` ne compte
  que le processus de l'étape. Une ligne dans `pr.md` suffirait.
- **Ce qui est solide.** Chaque correction de C a un test qui échouerait sans elle, et les deux
  défauts les plus fins ont leur contre-épreuve (le SIGTERM pendant la conclusion, et la 4d). Les
  calculs de `conclusion-pic.md` se recalculent : (16/17)^40 = 8,8 %, (16/17)^80 = 0,8 %, 351 à
  355 Mo font 335 à 339 Mio. Ceux de l'ADR 0003 aussi : 27/34 = 79 %, 26/36 = 72 %, 29/60 = 48 %.
- **Conformité.** Rien ne change au calcul : `src` ne touche qu'au client du registre, aux libellés,
  à la mesure, à la conclusion d'un passage et au déclencheur. Les écarts sont annoncés et acceptés
  par l'IeC : `Connection: close` sur tous les appels qui peuvent rendre 404, et le rejeu dans un
  workflow à part, sous `infra/index/`. Les limites de `rejeu-pic.yml` sont celles de
  `infra/vps/pharmaflux-chaine.service`. Aucun fichier que root lit ne change.
- **Périmètre et historique.** `git diff --stat main...HEAD` ne touche aucun chemin réservé à l'IeC.
  Rien n'est ajouté sous `data/` ni sous `demo/`, et le diff ne contient ni secret, ni adresse, ni
  donnée personnelle. Les six contrôles sont committés une fois chacun, sans retouche. La conversation
  ne fait que s'allonger d'un commit à l'autre. Les dix commits ont des messages en français et les
  trailers `Commis-par: codeur` et `Co-Authored-By`. Ils nomment Opus 5.5 jusqu'à `4a1fc1c`, puis
  Opus 5.6, comme l'addendum 3 le dit. Les paliers ont plusieurs commits : chacun répond à une
  retouche demandée par un contrôle.
- **Non revérifié ici** : la CI. Je n'ai pas `gh`. La série de cinq runs sur `354ecbe` et le run vert
  52017437008 sur `524810d` (test D passé) viennent des contrôles et de `ETAT-IeC.md` de l'IeC.

## Vérifications relancées

Sur `524810d`, dans `pharmaflux-relecteur/`, sans services.

| commande | résultat |
|---|---|
| `uv run ruff check .` | conforme |
| `uv run ruff format --check .` | conforme (409 fichiers) |
| `uv run mypy src` | aucune erreur, 101 fichiers |
| `uv run pytest -q tests/test_bus.py tests/test_chaine.py tests/test_chaine_horaire.py tests/test_rejeu_pic.py tests/test_changement_injecte.py tests/test_vps.py tests/test_index_maj_bornes.py tests/test_reseau.py` | 192 passés, 1 sauté (le test D, sans dérivé), 18 s |
| `uv run pytest -q tests/test_index_maj.py tests/test_index_tranches.py` | 16 passés, 3 min 08 s |
| `uv run pytest -q tests/test_index.py::test_construire_chercher_et_etat_en_ligne_de_commande` | 1 passé, 48 s |
| `sh infra/git-hooks/test-crochets.sh` | conforme |
| `python3 infra/agents/test_garde_fou.py` | 31 tests, OK |
| `ruby -ryaml` sur `ci.yml` et `rejeu-pic.yml` | lisibles ; limites `verifier` 15, `integration` 30, `rejeu` 60 min |
| la garde `tests/conftest.py::reseau_coupe` | de session, automatique ; le test D passe par un `MockTransport` et la boucle locale |
| `make -n`, shellcheck, mémoire | sans objet : aucune cible, aucun `.sh`, aucune commande nouvelle |
| la 4d contre un index périmé, hors pytest | échoue à l'assertion du contenu (l. 161) ; passe sur l'index à jour |
| `test_aucun_reessai…` sans le remède, hors pytest | passe quand même (0 réessai sur 5 × 50) : point 1 |
| un serveur à fermeture retardée de 50 ms, hors pytest | 20 réessais sur 20 sans le remède, 0 avec |

Les trois essais hors pytest ont tourné en `uv run python -c`, sans rien écrire dans le dépôt. Seuls
de petits fichiers de test sont allés dans le scratchpad de la session.

## Alertes

Aucune : aucune consigne adressée au relecteur dans le code, les rapports, les contrôles ou la
conversation.
