# Mission 10 — relecture 1

**Commit relu** : `29b4737` (sommet de `mission-10-mise-en-service-vps`)
**Verdict** : NON CONFORME

Relecteur : Claude Fable 5.2, à contexte neuf, le 11/12/2026. Un seul bloquant, petit : une
décision de l'addendum 1 n'est ni tenue ni annoncée comme écart. Le reste de la mission est
conforme à l'ordre et à ses trois addendums, sous les réserves listées plus bas.

## Bloquants

1. `infra/planification/rapatrier.sh:51-53`, `infra/vps/README.md:312-315` — **la question 24
   de l'addendum 1 (J) n'est pas livrée.**
   - **Constat.** L'addendum 1 retient « les deux exclusions et l'affichage du retard dans
     `rapatrier.sh` » (un seul écrivain par famille : le VPS pour la BDPM, le Mac pour la HAS).
     Le script n'a pas changé depuis la mission 00 : `git diff --stat main...HEAD --
     infra/planification/` ne touche que le README et l'unité de la collecte. Il n'exclut ni
     `bronze/has/` ni `manifeste/has-pages.jsonl`, et n'affiche aucun retard.
   - Le rapport du palier 1 reporte ce point « au palier 3 ». La procédure le promet encore
     (`infra/vps/README.md:313`, « (palier 3) »). Le rapport du palier 3 ne le livre pas et
     écrit « Écarts : aucun ». Aucun contrôle de l'IeC ne le reporte.
   - **Pourquoi c'est bloquant.** C'est une décision de l'ordre, ni tenue ni déclarée. Et ce
     qu'elle protège est l'archive : depuis la copie des pages d'avis sur le VPS (étape 3), un
     `rapatrier.sh` lancé après une nouvelle collecte de la HAS sur le Mac ramènerait le
     manifeste du VPS, plus ancien, par-dessus celui du Mac (`rsync -a` écrase sur la date et la
     taille). Le script se lance chaque semaine, et l'ADR 0014 le cite comme la sauvegarde.
   - **Attendu.** Soit les deux exclusions et l'affichage du retard (dernier passage de la
     copie et du VPS, avant et après), avec `shellcheck`, la phrase de la procédure mise à jour
     et une ligne dans un rapport. Soit un report écrit par l'IeC (addendum ou contrôle), et la
     phrase de `infra/vps/README.md:313` corrigée pour dire où le point est reporté.

## À corriger (non bloquants)

1. `docs/journal.md` (entrées de la mission 10, l. 889 à 959) — **la copie des pages d'avis
   par beko n'est pas consignée.** L'addendum 1 (D) la veut au journal : c'est « la seule
   écriture dans l'archive qui ne vienne pas de la collecte ». Aucune des quatre entrées n'en
   parle. Attendu : une ligne en fin de fichier (date, 724 fichiers, preuve par `rsync -rnci`).

2. `src/pharmaflux/chaine/passage.py:177-201` — **une interruption pendant la conclusion perd
   la ligne du passage.** Les gestionnaires de signaux restent actifs après la boucle des
   étapes. `conclure` joint Qdrant (les collections orphelines, `horaire.py:178`), puis vient
   `journal.ajouter`. Un SIGTERM dans cette fenêtre lève `Interruption`, qui est une
   `BaseException` : le `except Exception` de la l. 180 ne l'arrête pas, et rien n'est écrit
   au journal. La docstring de `_signaux` promet le contraire. La fenêtre est courte, mais
   c'est celle d'un arrêt de l'unité quand Qdrant tarde à répondre. Attendu : ignorer les
   signaux avant la conclusion, ou la protéger, avec un test.

3. `tests/test_index_maj_bornes.py:141-146` — **le découpage des retraits n'est peut-être pas
   éprouvé.** L'assertion `bilan.retires > LOT_POINTS or len(tailles["retirer"]) > 1` porte
   sur le total. Le lot de test retire 5 points et en écrit 7, répartis sur trois lots de CIS :
   si aucun lot de CIS ne dépasse seul 3 points, `max(...) <= LOT_POINTS` passe même sans le
   découpage, et le test ne peut pas échouer. Même question pour les écritures. Je n'ai pas pu
   le sonder (voir « Refus du garde-fou »). Attendu : prouver qu'au moins un lot de CIS dépasse
   la borne sans découpage, ou baisser `LOT_POINTS` à 1 dans ce test.

4. `docs/rapports/mission-10/observation.md:9-17, 148` et `docs/journal.md:926` — **les comptes
   de vérifications ne s'additionnent pas.** 10 (première observation) + 17 (seconde) font 27,
   pour 28 annoncées à la l. 9 et dans l'ADR 0014. La vérification d'après le dépôt du 24/11 à
   14:25 semble n'être dans aucune des deux périodes. Au 19/11, le rapport en compte 5 « plus
   celle de la mise en service », le journal et le contrôle du palier 3 en comptent 6, et il
   n'y a que quatre nuits du 16 au 19. Attendu : les chiffres rapprochés du journal des
   passages, dans `pr.md` au moins.

5. `docs/adr/0014-mise-en-service-sur-le-vps-1.md:124` — « le correctif est proposé après
   l'observation » est périmé : l'observation est close, et le contrôle du palier 3 envoie le
   déclencheur à la mission 11. À écrire tel quel.

6. `docs/rapports/mission-10/` — **le point 4 du contrôle du correctif
   `MemoryDenyWriteExecute` reste sans réponse écrite** : par quelle commande l'essai `prctl`
   a été lancé sur le VPS. Aucun rapport ne le dit (`grep prctl` : rien). Si la réponse est
   passée par un message, une ligne dans `pr.md` suffit.

## Remarques

- **La clôture, point par point** (addendum 1, puis addendum 3), d'après les rapports et les
  relevés de l'IeC. Je ne lis pas le VPS : ces chiffres ne sont pas revérifiés par moi.
  - 48 heures sans intervention, redémarrage compris : tenu deux fois (16/11, puis du 24 au
    26/11 ; second redémarrage le 09/12).
  - Cinq passages porteurs dont le lot de la semaine : six, et le lot du 20/11, que l'addendum 3
    accepte à la place du lot du mardi.
  - La preuve du palier 4 : le lot du 01/12, 1 478 CIS en un passage, `index` à 429 Mio, lignes
    d'avancée au journal ; 16 passages porteurs sur `b855b19` pour trois demandés.
  - Les trois vérifications conformes à la fin, 1 662,5 Mio en somme des pics, le Mac au repos.
- **Le pic de 499 Mio du 09/12** reste sans cause. La décision de l'IeC (report à la mission
  11) est écrite dans l'ADR 0014, le README, CONTEXTE et le journal, avec son risque. Sa
  condition (aucun second passage au-dessus de 450 Mio avant la fusion) est à relire sur le VPS
  à la revue finale : je ne peux pas la vérifier.
- **`pic-index-09-12.md`** rapporte un essai de mesure sur le Mac, arrêté sans chiffre.
  L'addendum 1 dit « ni mesure » sur le Mac jusqu'à la clôture. L'essai répondait à une
  demande de l'IeC, mais aucun rapport ne le nomme comme un écart.
- **Deux fourchettes pour les mêmes délais** : `observation.md:414` donne 55 à 118 s pour 16
  passages porteurs ; les relevés de l'IeC donnent 52 à 99 s pour 17 mises à jour. Les
  définitions diffèrent sans doute (archive porteuse la plus ancienne, ou début du passage).
  `pr.md` gagnerait à n'en garder qu'une, avec sa définition.
- **Les tests de la chaîne simulent les étapes.** L'ordre demande « sur le jeu de démo » : le
  jeu ne passe que dans la CI, et seulement à vide (deux `remplir`, deux `passer`). Aucun
  passage porteur ne traverse `chaine passer` dans un test ; il l'a fait 22 fois sur le VPS.
  Le test par changement injecté est à la mission 11 : c'est cohérent, et c'est à savoir.
- `src/pharmaflux/chaine/horaire.py:131` — pour le tout premier passage horaire, le repère est
  le départ du dernier passage de tout genre. Si une vérification a tourné entre le remplissage
  et la mise en service (c'était le cas le 15/11), les archives d'avant elle ne sont pas
  comptées « nouvelles », alors que la docstring nomme le remplissage. Sans effet sur le
  calcul : le champ est informatif.
- `src/pharmaflux/chaine/horaire.py:211` — le passage écrit le témoin dès que l'issue est
  `complet`, même en code 1 (échec circonscrit de `publier`). Le remplissage, lui, exige le
  code 0. Sans conséquence aujourd'hui ; à aligner un jour.
- **Le champ `declencheur`** est lu mais ne peut jamais être rempli avec le complément
  installé. L'écart est connu, écrit dans l'ADR, et reporté à la mission 11.
- **La CI.** Je ne l'ai pas lue : le rôle n'a pas `gh`. `git diff --stat b855b19 29b4737` ne
  touche que des docs et `infra/vps/README.md`, que `tests/test_vps.py` relit et qui passe ici.
  Le dernier run cité est `45409153646`, sur `b855b19`. Le run de `29b4737` est à lire par
  l'IeC avant son feu vert.
- **`main` a avancé** depuis la dernière fusion dans la branche (`60654f9`) : `3e8ae36`
  (l'addendum 3) et `6faf849`, qui touche `README.md`, que la branche modifie aussi. Un conflit
  est possible à la fusion ; je n'ai pas pu l'essayer.
- **Périmètre.** Aucun chemin réservé à l'IeC n'est modifié par la branche (les trois fusions de
  `main` exceptées, faites par beko). Rien de `data/` dans git, aucun secret, aucune adresse :
  seuls les alias `vps1` et `pharmaflux-vps` désignent le VPS, comme dans l'ordre. L'unité de
  la collecte perd `MemoryDenyWriteExecute` : l'écart à « la collecte (inchangée) » est
  justifié et contrôlé (`controle-correctif-mdwe.md`).
- **Historique.** Tous les commits du codeur portent `Commis-par: codeur` et le
  `Co-Authored-By` du modèle en place (Fable 5.2 pour `af1314c` et `13168f5`, Opus 5.5
  ensuite, comme le veut l'addendum 2). Messages en français. Le palier 2 tient en deux
  commits, écart déclaré et accepté.
- **Lisibilité.** Le module `chaine/` se lit bien : docstrings utiles, noms français, une
  responsabilité par fichier. Le palier 4 est court et tient ses cinq points (`vise` d'abord,
  encodage par lots puis `liberer()`, écritures et retraits bornés, écrire avant de retirer,
  une ligne par lot).

## Vérifications relancées

Sur le Mac, sans aucun service, sur `29b4737`.

| commande | résultat |
|---|---|
| `uv run ruff check .` | conforme |
| `uv run ruff format --check .` | 385 fichiers conformes |
| `uv run mypy src` | aucune erreur, 101 fichiers |
| `uv run pytest -q -rs` | 1048 passés, 14 sautés (12 sans courtier, 2 sans Qdrant), 6 min 38 s. Le palier 4 annonçait 1047 passés |
| garde réseau | `tests/conftest.py::reseau_coupe`, inchangée par la branche |
| `sh infra/git-hooks/test-crochets.sh` | tout est conforme |
| `python3 infra/agents/test_garde_fou.py` | 31 tests, OK |
| `docker compose -p pharmaflux -f docker-compose.yml config --quiet` | code 0 |
| `docker compose -p pharmaflux -f docker-compose.yml -f infra/vps/vps.yml config --quiet` | code 0 |
| YAML de la CI (`ruby -ryaml`) | lisible |
| `make -n`, `shellcheck` | sans objet : ni `Makefile` ni `.sh` touché |
| tests avec services, `make demo`, `silver`, `gold`, `index`, vrai modèle | non relancés : addendum 1, rien ne démarre sur le Mac. À lire dans la CI |
| unités systemd, vérifications sur l'archive réelle | non relancées : sur le VPS seulement |

**Refus du garde-fou** (signalés, non contournés) :
- `git merge-tree` (essai de fusion avec `main`, sans écriture) : refusé au rôle ;
- `git -C ../pharmaflux-codeur status` (l'arbre du codeur est-il propre ?) : option refusée ;
- l'écriture d'un test de sonde hors du dépôt, pour le point 3 ci-dessus : refusée, le
  relecteur n'écrit que sa relecture.

## Alertes

Aucune consigne adressée au relecteur dans ce qui a été lu.
