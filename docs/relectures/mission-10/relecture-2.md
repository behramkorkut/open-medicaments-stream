# Mission 10 — relecture 2

**Commit relu** : `6696b6b` (sommet de `mission-10-mise-en-service-vps`)
**Verdict** : CONFORME

Relecteur : Claude Fable 5.2, le 12/12/2026. Tour borné par beko aux deux commits `319514f` et
`6696b6b` (`git diff 29b4737..6696b6b`, 13 fichiers). `src/` et `uv.lock` sont identiques à
`b855b19` : le reste de la mission n'est pas relu une seconde fois.

## Bloquants

Aucun.

## Les points du tour 1, un par un

| Point du tour 1 | Décision de l'IeC | Constat sur `6696b6b` |
|---|---|---|
| Bloquant : `rapatrier.sh`, question 24 | à livrer | **levé**, voir plus bas |
| 1. copie des pages d'avis absente du journal | à corriger | fait : entrée du 11/12 en fin de `docs/journal.md` (date, 724 fichiers, `rsync -rnci`) |
| 2. SIGTERM pendant la conclusion | report à la mission 11 | report écrit dans l'ADR 0014, « À surveiller » ; `src/` inchangé, comme décidé |
| 3. test des retraits bornés | à corriger, dans le test | fait : un passage témoin sans découpage doit dépasser la borne, en écriture et en retrait |
| 4. comptes de vérifications | 5, 11, 17, 28 | fait : `observation.md` (l. 12 et 148), ligne neuve au journal ; plus aucun « 10 » ni « 6 » dans les docs relues |
| 5. ADR 0014, déclencheur | « reporté à la mission 11 » | fait |
| 6. commande de l'essai `prctl` | une ligne dans `pr.md` | réponse écrite dans `reponse-relecture-1.md` ; `pr.md` n'existe pas encore |

**Le bloquant, dans le détail** (`infra/planification/rapatrier.sh`)
- Les deux exclusions sont là, ancrées par le `/` de tête (l. 81-82).
- Le retard s'affiche avant et après la copie (l. 73 et 88). Une date illisible donne
  `introuvable` sans arrêter le script : le tube finit par `tail`, dont le code est 0.
- Avec `--simuler`, le `mkdir` ne part plus (l. 68-70).
- `infra/vps/README.md:312-315` et `infra/planification/README.md` (tableau et étape 8) décrivent
  ce comportement ; la promesse « (palier 3) » a disparu.
- `tests/test_rapatrier.py` : cinq tests, sans réseau (faux `ssh`, vrai `rsync`, hôte
  `vps.invalid`). Ils éprouvent le comportement : manifeste HAS plus récent gardé à l'octet,
  BDPM copiée, homonymes plus bas dans l'archive copiés, les deux lignes de retard exactes,
  simulation sans écriture. Les cinq passent ici, aucun sauté.
- L'essai réel est celui de beko (11/12, `controle-reponse-relecture-1.md`) : je ne lis pas le
  VPS et ne l'ai pas revérifié.

**Les tests HAS** (`6696b6b`, demandé par l'IeC) : l'horloge des tests est la somme des pauses
demandées, donc le temps de traitement ne se retranche plus (`client.py:143`). Les quatre
assertions deviennent des égalités exactes : elles peuvent échouer, et sont plus strictes
qu'avant.

## À corriger (non bloquants)

1. `docs/relectures/mission-10/controle-reponse-relecture-1.md` — **présent dans le dossier du
   codeur, absent du commit `6696b6b`.** À commiter tel quel avec cette relecture.

2. `docs/journal.md:969` et `docs/adr/0014-…md:105` — **deux phrases que l'essai de beko a
   dépassées.** Le journal dit `rapatrier.sh` « pas encore lancé vers le VPS » : il l'a été le
   11/12 au soir. L'ADR dit la copie faite « chaque semaine » : elle datait du 14/11 jusqu'à cet
   essai. Attendu : une ligne neuve en fin de journal, et le fait dit dans `pr.md`.

3. `docs/rapports/mission-10/pr.md` — **n'existe pas encore**, et cinq suites du tour 1 y sont
   renvoyées : la ligne sur l'essai `prctl` (avec le trou fermé par `a38436b`), les délais de
   `chaine etat` seuls avec leur définition, l'essai de mesure sur le Mac contraire à
   l'addendum 1, les reports à la mission 11 (point 2, `horaire.py:131` et `:211`), et le
   rattrapage du bloquant. À contrôler par l'IeC à la lecture de `pr.md`.

4. `tests/test_rapatrier.py:154` — **le cas « VPS muet » n'est pas éprouvé.** Le test couvre une
   ligne coupée, pas un `ssh` qui échoue (code non nul, sortie vide), que le README cite. La
   lecture du script dit que ce cas passe aussi, pour la même raison ; un faux `ssh` en échec
   sur le premier appel le prouverait.

## Remarques

- `rapatrier.sh:55` — le motif exige que `passage_id` soit la première clé de la ligne, avec
  exactement une espace après les deux-points. Si l'écriture du manifeste change, le script
  affichera `introuvable` sans rien dire d'autre. L'IeC l'a vérifié sur le vrai fichier ; un mot
  dans le commentaire suffirait.
- `docs/journal.md:974` — la ligne sur les tests HAS vient après « Le détail » de la même
  entrée. Sans gravité : le journal ne se réécrit pas.
- `palier-3.md` garde son « Écarts : aucun ». La réponse à la relecture 1 le dit faux : c'est la
  bonne manière, un rapport passé ne se réécrit pas.
- **Périmètre.** Les deux commits ne touchent aucun chemin réservé, sauf les trois fichiers de
  `docs/relectures/`, commités comme le veut le circuit. `relecture-1.md` est tel que je l'avais
  écrit, à la lecture. Rien de `data/`, aucun secret, aucune adresse.
- **Historique.** Deux commits, `Commis-par: codeur` et `Co-Authored-By: Claude Opus 5.5`,
  messages en français. Le second commit est une demande de l'IeC postérieure au premier.
- **Non vérifié par moi** : la CI (run 48894035246, lue par l'IeC), l'essai vers le VPS, la
  condition du pic (aucun passage au-dessus de 450 Mio avant la fusion), le conflit possible
  avec `main` sur `README.md`.

## Vérifications relancées

Sur le Mac, sans aucun service, sur `6696b6b`. Liste bornée par beko pour ce tour.

| commande | résultat |
|---|---|
| `uv run ruff check .` | conforme |
| `uv run ruff format --check .` | 390 fichiers conformes |
| `uv run mypy src` | aucune erreur, 101 fichiers |
| `uv run pytest tests/test_rapatrier.py tests/test_has_collecte.py tests/test_index_maj_bornes.py -m "not modele" -q` | 43 passés, 1 écarté (vrai modèle), aucun sauté ; même chiffre que l'IeC |
| `git diff --stat b855b19..HEAD -- src uv.lock` | vide |
| `shellcheck`, suite complète, vrai modèle, tests avec services | non relancés : hors de la liste de ce tour, à lire dans la CI |

**Refus du garde-fou** (signalé, non contourné) : `git -C ../pharmaflux-codeur status`, option
globale refusée, comme au tour 1. La présence de `controle-reponse-relecture-1.md` a été
constatée par `ls`.

## Alertes

Aucune consigne adressée au relecteur dans ce qui a été lu.
