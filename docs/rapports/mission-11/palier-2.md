# Mission 11 — palier 2 : la chaîne (B, C, D, E)

## Synthèse

**Fait** :
- **B, le pic** : chaque ligne d'avancée de `index mettre-a-jour` donne le résident courant et le
  maximum, et une ligne suit le chargement du modèle. Le workflow `rejeu-pic.yml`, lancé à la
  demande, rejoue les deux appels du 09/12 sous les limites de l'unité du VPS ;
- **C, les petits défauts** : le déclencheur lu dans le manifeste, la ligne « résident maximal »
  en Mio, les signaux ignorés pendant la conclusion (Qdrant à 5 s), et `horaire.py` l. 131 et 211 ;
- **D, le changement injecté** : un test de la CI fait passer LARIAM 250 mg en « Remise à
  disposition » par la vraie collecte, puis par toute la chaîne ;
- **E, l'ADR 0003** : accepté, corrigé. La disparition se compte par médicament : 27 sur 34
  après une remise (79 %).

**Vérifications locales** (commit testé : celui de ce rapport) : vertes. **Le test D et le rejeu
du pic n'ont pas tourné** : ils demandent les services ou le vrai modèle. D tournera dans la CI de
ce commit ; le rejeu, quand beko le lancera.

**Écarts à l'ordre** :
- le rejeu est un workflow à part (`rejeu-pic.yml`), et non un job de `ci.yml` ;
- les fichiers du rejeu vont dans `infra/index/`, et non `infra/vps/`.

**Questions pour l'IeC** : aucune.

**Propositions d'évolution** : aucune.

**Aucun fichier que root lit ne change.**

## Détail

### B. Le pic du 09/12

**La mesure** (`index/construction.py`, `index/encodeur.py`) :
- `maximum_mio()` lit `ru_maxrss` ;
- chaque ligne d'avancée finit par « résident N Mio, maximum M Mio ». Le maximum ne décroît
  jamais : la première ligne où il saute situe le pic ;
- avant le premier texte à encoder, `E5Onnx.preparer()` charge la session seule, et une ligne
  « mise à jour, modèle chargé : résident …, maximum … » suit. Le chargement et le premier appel
  se distinguent donc ;
- rien à encoder : ni chargement, ni ligne. L'encodeur de test n'a rien à charger, il n'écrit pas
  cette ligne ;
- le coût : un appel système par ligne.

**Le rejeu** (`infra/index/rejouer_pic.py`, `.github/workflows/rejeu-pic.yml`) :
- **dans git, seulement les longueurs en jetons** (`pic-0912-longueurs.json`). Pour le 09/12 :
  deux appels, 85 puis 74 textes, 312 jetons au plus. Pour le témoin du 04/12 : six appels, 294
  textes. Elles ont été comptées sur le Mac par le tokenizer seul, sans ONNX, à partir des textes
  retrouvés à la mission 10 (`data/m10/pic-0912/`, hors de git) ;
- **les textes** sont taillés au jeton près dans trois fichiers du jeu de démo. Les 159 textes du
  09/12 ont tous la longueur exacte ; 293 sur 294 pour le témoin, et le dernier garde la même forme
  de lot. Les formes de lot sont celles du VPS, le contenu ne l'est pas ;
- **les réglages** : fils au défaut (comme le VPS) puis un fil, changés dans le seul processus de
  mesure ;
- **le workflow** : à la demande seulement, par l'étiquette `rejeu-pic` sur la PR ou par
  `workflow_dispatch` après la fusion (retouche du contrôle, plus bas). Le script tourne sous
  `sudo systemd-run` avec les limites de l'unité qui comptent ici : `MemoryMax=512M`,
  `MemorySwapMax=0`, `CPUQuota=100%`, `ProtectProc=invisible`, `ProcSubset=pid`. Par défaut, 20
  processus neufs par jeu et par réglage, soit 80 chargements. Un processus tué au plafond est un
  résultat. Les mesures sont déposées en artefact pour 30 jours ;
- le script tourne en quelques secondes avec `--modele test` (`tests/test_rejeu_pic.py`).

**Pourquoi un workflow à part** : le contrôle de la série a demandé de ne pas toucher `ci.yml`
sans nécessité. Un `workflow_dispatch` dans `ci.yml` aurait rendu tous ses jobs lançables à la
main. Les actions y sont épinglées aux mêmes empreintes.

**Pour beko**, après le push et la CI verte. Créer l'étiquette, une seule fois :

```bash
gh label create rejeu-pic
```

puis la poser sur la PR, ce qui lance le rejeu :

```bash
gh pr edit 12 --add-label rejeu-pic
```

Pour relancer le rejeu, retirer l'étiquette, puis la remettre. Le résumé est à la fin du journal du
job, et le détail dans l'artefact `rejeu-pic`. Je conclurai sur une série, selon la table du §0 B,
dans `conclusion-pic.md`.

### C. Les petits défauts

| Défaut | Correction | Test |
|---|---|---|
| `declencheur` toujours vide | le dernier passage de collecte du manifeste : `passage_collecte`, `lignes`, `erreurs`. `MONITOR_*` n'est plus lu | `test_le_declencheur_est_le_dernier_passage_de_collecte` |
| « résident maximal » en Mo, « encodage » trompeur | Mio, « processus principal » et « fragments (sous-processus) » ; la ligne de `construire` aussi | `test_index.py` |
| un arrêt pendant la conclusion perd la ligne | signaux ignorés dès la dernière étape rendue, et dans la branche d'erreur ; Qdrant à 5 s dans la conclusion (`Qdrant(…, delai_s=…)`) | SIGTERM pendant la conclusion, sa contre-épreuve, le délai |
| `horaire.py:131` | le premier passage compte depuis le dernier **remplissage** | une vérification entre les deux ne cache plus rien |
| `horaire.py:211` | le témoin ne s'écrit qu'en code 0 | `publier` 3 prouvé : complet, code 1, pas de témoin |

- **Le déclencheur** : une collecte tuée avant d'écrire ne se nomme pas. Elle se voit, puisque le
  déclencheur reste celui du passage précédent.
- **La contre-épreuve de la conclusion** : avec `ignorer_les_signaux` neutralisé, le même SIGTERM
  fait sortir `Interruption`, et aucune ligne n'est écrite. C'est le défaut de la mission 10, et le
  test prouve qu'il est détecté.
- **Il reste une fenêtre** : un signal entre l'entrée dans la branche d'erreur et sa première
  instruction. Elle est de l'ordre d'une instruction Python.
- **Le journal existant** : aucune ligne n'est réécrite. Les passages déjà écrits gardent
  `declencheur: null`.

### D. Le changement injecté

`tests/test_changement_injecte.py`, marqueur `chaine`. Dans `ci.yml`, une étape juste après
« Passage horaire, vérifications et état », avec `PHARMAFLUX_CHAINE_DERIVE` et
`PHARMAFLUX_INTEGRATION_EXIGEE` (un saut y est un échec). Ailleurs, il est sauté et le dit.

1. **La copie du jeu**, dans un dossier temporaire. `executer_passage` collecte le seul fichier de
   disponibilité, avec un `MockTransport`. La ligne de LARIAM y passe au statut 4, daté du jour ; le
   reste du fichier est repris à l'octet. Les en-têtes sont ceux de la fixture.
2. **`chaine passer`** dans un sous-processus, sur la copie et le dérivé de la CI, avec l'encodeur
   de test. Le passage doit être complet, en code 0, porter cette seule archive, et nommer ce
   passage de collecte comme déclencheur.
3. **Les vérifications** :
   - les événements de l'archive ne touchent que le CIS 65999556, statut 1 avant, 4 après ;
   - dans le silver, le statut est 1 une seconde avant l'observation, et 4 à l'observation ;
   - dans l'index, le fragment de disponibilité dit « Remise à disposition » et plus « Rupture de
     stock ». L'instant a avancé, rien n'est en suspens, et `index verifier` est conforme ;
   - `chemin.preparer`, sans aucun appel, fournit le nouveau fragment et jamais l'ancien. C'est
     l'indicateur « réponses périmées : 0 » (PRD §2.2), sans la rédaction ;
   - `chaine etat --format json` range l'archive « porteuse », avec son délai. Le test affiche le
     délai et ses étapes, sans le comparer à un seuil.

**La collecte se fait à l'heure réelle**, et non sur une horloge simulée : `chaine etat` ne compte
le délai que des archives arrivées après la mise en service. L'index franchit donc aussi les
bascules de jour du 27/10 à aujourd'hui, comme le ferait un VPS resté arrêté ; c'est voulu.

**Non éprouvé sur le Mac** : docker y est exclu. La première preuve sera la CI de ce commit.

### E. L'ADR 0003

**La borne** : la copie rafraîchie par beko, lue sans rien écrire. Son manifeste se termine sur le
passage de collecte `20261225T011703Z` (25/12, 01:17 UTC). La dernière version du fichier comptée est
`bronze/bdpm/CIS_CIP_Dispo_Spec.txt/2026-12-24/20261224T131723Z__a8f406d372a7.txt.gz`. En tout, 7
versions, du 24/10 au 24/12.

| On compte… | Disparues | Après 4 | Après 3 | Directes (1 ou 2) |
|---|---|---|---|---|
| la ligne (CIS, CIP13, lien) | 60 | 29 (48 %) | 0 | 31 |
| la fiche (lien) | 36 | 26 (72 %) | 0 | 10 |
| **le médicament (CIS)** | **34** | **27 (79 %)** | 0 | **7** |

- 24 des 31 départs directs de lignes concernent un médicament toujours signalé à la version
  suivante : des fiches réécrites.
- Une ligne au statut 4 part de 184 à 397 jours après sa date de début, médiane 211.
- **Un retour** : le trandolapril 2 mg (CIS 62961098) part le 09/12 depuis une tension, puis
  revient le 16/12 avec une remise à disposition datée du 04/12. Le reste du compte est celui du
  §0, avec la semaine en plus.

L'ADR passe à « accepté », avec l'unité « médicament ». Le critère d'origine reste écrit, avec
pourquoi il est remplacé, et la décision prudente est gardée. Rien ne change au calcul ni à la
phrase de l'assistant. Le script de compte est hors de git (`data/m11/dispo2.py`).

### Les vérifications locales

| commande | résultat |
|---|---|
| `uv run ruff check .` | conforme |
| `uv run ruff format --check .` | 402 fichiers conformes |
| `uv run mypy src` | aucune erreur, 101 fichiers |
| `uv run pytest -q tests/test_chaine.py tests/test_chaine_horaire.py tests/test_rejeu_pic.py tests/test_changement_injecte.py tests/test_vps.py tests/test_bus.py` | 173 passés, 1 sauté (le test D, sans dérivé) |
| `uv run pytest -q tests/test_index.py tests/test_index_maj.py tests/test_index_maj_bornes.py tests/test_index_tranches.py tests/test_index_has.py` | 62 passés, en 3 min 31 s |
| `sh infra/git-hooks/test-crochets.sh` | conforme |
| YAML de `ci.yml` et `rejeu-pic.yml` (`ruby -ryaml`) | lisibles |
| la garde `tests/conftest.py::reseau_coupe` | active ; le test D n'utilise que la boucle locale et un `MockTransport` |
| `make -n`, shellcheck | sans objet : aucune cible, aucun script shell |
| mémoire | aucune commande nouvelle. Le rejeu est lui-même la mesure, sous 512 Mio |

**Ce qui n'a pas tourné** : le test D et le rejeu, faute de services et de vrai modèle sur le Mac
(docker y est exclu). La suite complète se lit dans la CI.

### Les refus du garde-fou

Aucun pendant ce palier.

## Après le contrôle : la retouche de B

Deux défauts relevés par le contrôle du palier 2, corrigés dans un commit :
- **Le rejeu ne pouvait pas partir avant la fusion.** GitHub ne lance `workflow_dispatch` que pour
  un fichier présent sur la branche par défaut. `rejeu-pic.yml` part maintenant aussi sur
  `pull_request: types: [labeled]`, avec un `if` sur l'étiquette `rejeu-pic`. Une autre étiquette
  donne un job sauté, qui ne bloque rien. Les répétitions valent
  `${{ inputs.repetitions || '20' }}`, et l'en-tête du workflow dit tout cela. Les commandes de
  beko sont plus haut, dans B.
- **`E5Onnx.preparer()` chargeait la session dans un `assert`**, que `python -O` retire. Il la
  charge maintenant par un `if` qui lève `ModeleIndisponible` si elle manque.

Vérifications : le YAML de `rejeu-pic.yml` est lisible, `ruff` et `mypy src` conformes,
`test_index_maj_bornes.py` et `test_rejeu_pic.py` passent (13 passés).

## Après la CI rouge de `d630b44` (run 51798198035)

Deux défauts du palier 2, relevés par le contrôle de cette CI et corrigés dans un commit :
- **Le maximum sous le résident.** Une ligne a lu « résident 1087 Mio, maximum 1086 Mio ». Les deux
  viennent de deux compteurs du noyau, lus à des instants différents. La ligne affiche maintenant
  comme maximum le plus grand des deux (`construction._memoire`, avec la raison en commentaire). Le
  test garde son inégalité, et un test de plus fixe le cas lu dans la CI : 1087 et 1086 donnent
  « maximum 1087 ».
- **La vérification 4d dépendait du classement.** L'encodeur de test ramenait un autre médicament,
  et la porte structurelle s'abstenait. La 4d fait maintenant tourner **tout** `chemin.preparer` :
  règles, repérage, dédoublonnage, rappel par section, porte structurelle et contenu de l'appel.
  Seul le classement est remplacé, par une liste fixe : un fragment d'un autre médicament, puis ceux
  de LARIAM **sauf** sa disponibilité.
  - Le fragment de disponibilité ne peut donc venir que du rappel par section de l'assistant, lu
    dans l'index. Le test l'exige (`trace["rappel_section"]`).
  - Puis il juge le texte même que le LLM recevrait : le bloc de ce fragment dit « Remise à
    disposition », jamais « Rupture de stock ».
  - **Aucun code de l'assistant ne change.**
- **La 4d éprouvée sans services**, par deux tests sur un petit index simulé : elle passe quand
  LARIAM est remis à disposition, et échoue quand l'index est resté à « Rupture de stock ». Ces deux
  tests tournent dans le job `verifier`. Seul le test de bout en bout garde le marqueur `chaine`.

Vérifications : `ruff`, le format et `mypy src` conformes. `test_changement_injecte.py` et
`test_index_maj_bornes.py` : 13 passés et 1 sauté, le test de bout en bout, sans dérivé. La CI sera la
preuve du test D.
