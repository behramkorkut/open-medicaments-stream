# Mission 12 — contrôle du palier 1 (IeC)

**Date** : 02/01/2027 · contrôle à blanc de l'arbre de travail, parti de `463a6e2`.

**Verdict : le palier est bon, mais deux retouches sont demandées avant le commit.** Les deux défauts sont
reproduits : l'un fait reculer l'instant servi, l'autre rend une suppression qui n'a pas eu lieu.

## Ce que l'IeC a relancé

Dans une copie jetable de l'arbre, sans rien y modifier.

- `ruff check` et `ruff format --check` sur `src` et les nouveaux fichiers de tests : conformes. `mypy src` :
  aucune erreur, 114 fichiers. Les deux workflows se lisent. Crochets git : conformes.
- `test_lecture.py`, `test_lecture_passages.py`, `test_chaine.py`, `test_chaine_horaire.py`,
  `test_memoire.py`, `test_rejeu_pic.py`, `test_changement_injecte.py` : 160 passés, 1 sauté (`chaine`, qui
  demande les services). L'un d'eux a d'abord échoué parce que la copie n'avait pas `VERSION` ; rejoué avec
  le fichier, il passe.
- Sur les deux mois : 63 629 changements depuis le 25/10, le même nombre que les lignes des fichiers
  d'événements ; 0,35 s ; 185 Mio pour six lectures enchaînées. Une fiche au 15/11 porte bien
  l'avertissement de recul.

## Retouche 1 : une archive confirmée fait reculer l'instant servi

**Ce qui se passe.** Une archive en attente n'arrête que la fenêtre de son fichier : c'est juste. Une heure
plus tard, `evenements` la confirme et réécrit son bilan, **à son ancien instant**. Jusqu'à ce que le silver
suive, son passage redevient incomplet, et l'instant servi recule avant lui **pour tous les fichiers**.

**Reproduit** avec le banc : `perdre_des_avis`, `renommer`, `passer`, `collecter`, puis `evenements` sans
`silver`.

| Moment | Instant servi pour les spécialités |
|---|---|
| après la deuxième collecte | `17:18:16Z`, avec le nouveau nom |
| après `evenements` | `15:17:24Z`, avec **l'ancien nom** |
| après `silver` | `17:18:16Z` |

Un client qui suit les spécialités et reprend avec l'instant reçu est refusé (`hors_de_la_fenetre`). C'est
le cas réel du 10/11 : cinq fichiers sur sept ont été confirmés une heure après. Ton test de reprise ne le
voit pas, parce qu'il lit toutes les entités à la fois.

**Attendu.** Tant que ses événements ne sont pas tous appliqués, une archive **confirmée** arrête la
fenêtre de son fichier, comme quand elle attendait, et pas l'instant des autres. Un instant déjà servi pour
un fichier ne recule plus.

**Tests** :
- celui du tableau ;
- le test de reprise, rejoué avec un client **par entité** en plus du client global. À chaque étape,
  l'instant de chacun ne recule pas, et chacun reçoit tout, une fois.

## Retouche 2 : un filtre par médicament rend une fausse suppression

**Ce qui se passe.** La clé des présentations est le CIP13, pas le CIS. Quand une présentation change de CIS,
le filtre `code_cis` ne garde qu'une des deux versions. La modification sort alors comme une suppression, ou
comme une création, sous le même identifiant.

**Mesuré** sur les deux mois, présentation `3400930239254`, événement `17385852…` du 11/11 :

| Filtre | Type rendu |
|---|---|
| `62115276` | `supprimee`, sans après |
| `64163298` | `creee`, sans avant |
| les deux | `modifiee`, de `62115276` à `64163298` |

C'est arrivé quatre fois en deux mois. Dire d'une présentation qu'elle est supprimée alors qu'elle a changé
de code est une erreur de fait, et un même identifiant ne peut pas avoir deux types.

**Attendu.** Le filtre choisit les événements dont l'avant **ou** l'après porte un des CIS. Leur type, leurs
deux états et les comptes sont ceux de la lecture sans filtre. Les deux médicaments figurent dans
`medicaments`.

**Test** : sur les changements du jeu, auxquels s'ajoute une présentation qui change de CIS, la lecture
filtrée est égale à la lecture entière réduite à ces CIS, types et comptes compris.

## Ce qui est accepté

- **La règle de l'instant servi**, par un compte. C'est mieux que ce que l'addendum demandait, pour 0,3 s.
- **Question 1** : les deux précisions, oui. Une collecte en cours ne se sert pas ; un passage partiel déjà
  traité se sert pour ses fichiers.
- **Question 2** : `sqlalchemy` et `pydantic` déclarés au verrou du palier 2, oui. Aucune version ne bouge.
- **La fiche, les alternatives, la recherche, le curseur, les refus sans chemin du poste** : lus, rien à
  redire.
- **Le rangement** : la conversion ne reste écrite que dans `memoire.py`.
- **La CI** : empreintes conformes à l'addendum, `prune-cache: true` aux trois endroits.
- **Le récit du recul**, dans `docs/donnees/README.md` : exact sur les dates, les fichiers et le total.

## À garder pour la suite, sans retouche ici

- **Palier 3** : `caracteres_max` n'est pas une garantie. Si un seul élément dépasse encore après les deux
  réductions de texte, la réponse sort trop longue. Le MCP devra dire ce qu'il fait alors.
- **Palier 2** : `fraicheur` garde son tour de lecture pendant la sonde de Qdrant, jusqu'à deux secondes. À
  mesurer dans l'API ; à sortir du verrou si cela se voit.

---

## Contrôle des retouches (02/01/2027 14:33)

**Verdict : accepté. Le palier 1 peut être committé.**

- **Retouche 1** : ma reproduction donne maintenant `17:18:16Z` et le nouveau nom à chaque étape, sans refus.
  La règle est juste : l'archive confirmée arrête son fichier, et rien ne se sert par-dessus un trou. Le test
  de reprise suit un client par fichier.
- **Retouche 2** : l'événement `17385852…` est `modifiee`, avec ses deux états, pour les trois filtres. Le
  test compare le filtre à la lecture entière réduite, comptes et types compris.
- **Relancé** dans la copie jetable : `test_lecture_passages.py` 21, `test_lecture.py` 47, les tests du
  rangement 95 et 1 sauté (`chaine`) ; `ruff`, le format et `mypy` conformes. Sur les deux mois : mêmes
  63 629 changements, 0,39 s, 184 Mio.
- **Pas vérifié ici** : la suite complète, le test `chaine` sur les vrais services et les actions de la CI.
  La PR en brouillon les lira.
- **Le refus du garde-fou** sur `shasum` : signalé et pas refait, comme il faut.
- **L'historique qui s'arrête** quand une présentation change de médicament : accepté avec la description de
  `fin`. La page `docs/api-et-mcp.md` le redira au palier 3.
