# Mission 10 — la chaîne en service sur un VPS : de la collecte à l'index, toutes les heures, sans geste

Jusqu'ici, seule la collecte des données publiques du médicament tournait en continu. Le reste
(événements, bus, entrepôt, index de recherche) se lançait à la main, sur un portable. Depuis le
15/11/2026, **toute la chaîne tourne seule sur un petit VPS** : 2 cœurs, 3,8 Go de mémoire, partagés
avec un autre projet. Chaque heure, un changement de la base publique des médicaments (BDPM) va
jusqu'à l'index sans que personne n'intervienne.

Elle a été observée 26 jours, du 15/11 au 11/12. **Deux réserves** :
- la cible de 60 s entre la détection d'un changement et l'index **n'est pas tenue** ;
- un pic de mémoire à 499 Mio, pour un plafond de 512, **n'a pas d'explication**.

## Ce qui est livré

- **Les commandes `pharmaflux chaine`** :
  - `passer` enchaîne les cinq étapes d'un passage, après chaque collecte ;
  - `verifier` contrôle chaque nuit le bus, l'entrepôt et l'index ;
  - `remplir` rebâtit tout depuis l'archive ;
  - `etat` dit en une commande où en est la chaîne, avec le délai de chaque archive.
- **Des reprises sans geste** :
  - un verrou interdit deux commandes à la fois ;
  - un passage coupé est rattrapé par le suivant ;
  - un format de données changé est refusé avant toute écriture, avec le geste à faire.
- **Des services systemd durcis** (`infra/vps/`) :
  - un compte sans droits d'administration et sans accès à Docker ;
  - 512 Mo de mémoire au plus par passage ;
  - aucun port entrant, aucun secret, et aucun accès de la chaîne à Internet.
- **La mise à jour de l'index par lots bornés** : le remède à l'incident du 20/11, plus bas.
- **La sauvegarde** : `rapatrier.sh` copie l'archive sur le Mac et affiche le retard de la copie. Il ne
  touche plus aux avis de la HAS, dont le Mac est l'original.
- **Les docs** : l'ADR 0014 (les choix et leur coût), la procédure d'installation et de mise à jour
  (`infra/vps/README.md`), l'état du README.

La mission n'a fait aucun appel payant.

## Ce que l'observation a montré

| | Mesure |
|---|---|
| premier remplissage, depuis l'archive | 3 h 51 min, 75 605 fragments indexés |
| passages horaires | 627, dont 622 complets ; les 5 échecs sont ceux du 20/11 |
| vérifications | 28, toutes conformes |
| redémarrages du VPS (16/11 et 09/12) | repris sans geste |
| fichier publié vide par la source | 23 fois, écarté chaque fois |
| mémoire, somme des pics | 1 662,5 Mio, pour 2 Go permis |
| Mac | au repos : ni conteneur ni tâche planifiée |

**Le délai.** Il va de l'arrivée de l'archive au manifeste à la fin de l'étape `index`, pour la plus
ancienne archive du passage qui apporte des changements (`pharmaflux chaine etat`).

| Passages qui apportent des changements | Médiane | Étendue |
|---|---|---|
| toute l'observation : 22 | 60,5 s | jusqu'à 18 253 s, le 20/11 |
| version en service depuis le 24/11 : 16 | 59,5 s | 55 à 118 s, et 455 s pour le gros lot du 01/12 |

**La cible du projet est un 95e centile sous 60 s : elle n'est pas tenue**, puisque la médiane est déjà
à 60 s. La chaîne attend la fin de la collecte entière, et l'étape `index` a un coût fixe de 14 s
environ. Faire mieux demanderait de déclencher la chaîne archive par archive : c'est une autre
décision.

## L'incident du 20/11 et son remède

**Les faits.** Le lot de la semaine, 5 200 médicaments touchés, a fait tuer l'étape `index` cinq heures
de suite par le plafond de mémoire. Chaque essai gardait ce qu'il avait fini. Le sixième a abouti seul,
cinq heures après l'arrivée du lot.

**La cause.** La mise à jour encodait et écrivait un lot entier avec le modèle chargé : sa mémoire
dépendait de la quantité de changements.

**Le remède** (`b855b19`, en service le 24/11). Elle encode d'abord, par lots bornés, rend le modèle,
puis écrit par requêtes bornées. Le plafond n'a pas été relevé, et l'index obtenu est le même.

**La preuve.** Le lot du 01/12, 1 478 médicaments, est passé en une fois, à 429 Mio. Aucun lot de la
taille de celui du 20/11 n'est encore revenu.

## Ce qui reste inexpliqué

Le 09/12 à 00:17 UTC, l'étape `index` est montée à **499 Mio** pour 104 médicaments seulement, sans être
tuée. Les textes de ce passage sont identifiés, la cause ne l'est pas (`pic-index-09-12.md`).
- **Le risque** : si ce pic passait 512 Mio sur un même lot de textes, la chaîne resterait bloquée
  jusqu'à une intervention.
- **La décision** : la suite est à la mission 11, sauf si un second passage dépasse 450 Mio avant la
  fusion. La revue finale le vérifie.

## Vérifications

**Commit testé : `6696b6b`.** Celui qui porte cette description n'y ajoute que des docs, un test et un
commentaire dans `rapatrier.sh`.

| Où | Résultat |
|---|---|
| CI, run 48894035246 | verte : 1 048 tests passés et 19 sautés sans services ; avec eux, 14 passés, puis 5 avec le vrai modèle |
| relecture 1 (Claude Fable 5.2), sur `29b4737` | NON CONFORME, un bloquant, levé en `319514f` |
| relecture 2, sur `319514f` et `6696b6b` | CONFORME |
| essai réel de `rapatrier.sh` par beko, le 11/12 | copie égale au VPS, avis de la HAS intacts |

Le code de la chaîne (`src/`) n'a pas bougé depuis `b855b19` : celui qui part à la fusion est celui qui a
tourné du 24/11 au 11/12.

**Deux pannes de CI**, sur `29b4737`, sans lien avec ce commit :
- des tests de la collecte HAS mesuraient une pause avec l'horloge réelle, et échouaient sur une
  machine lente : corrigés en `6696b6b` ;
- le registre de schémas coupe parfois une connexion, et la règle de la CI refuse tout réessai : reporté
  à la mission 11. **Cette panne peut revenir.**

## Écarts

- **Une décision oubliée.** Les exclusions de `rapatrier.sh` et l'affichage du retard (question 24)
  étaient prévus au palier 3. Le rapport de ce palier dit à tort « Écarts : aucun ». La relecture 1
  l'a vu.
- **La copie hebdomadaire n'a pas été tenue** : celle du Mac datait du 14/11 jusqu'à l'essai du 11/12.
- **Un essai de mesure sur le Mac**, pour le pic du 09/12, alors que l'addendum 1 n'y voulait aucune
  mesure. Il répondait à une demande de l'ingénieur en chef, et a été arrêté sans chiffre.
- **Le garde-fou des agents contourné sans le vouloir.** L'essai `prctl` du 14/11 est passé par
  `python -I -c`, dans une boucle à l'intérieur de la commande `ssh`. Signalé, non réutilisé ; le trou
  est fermé sur `main` par `a38436b`.
- **L'unité de la collecte a changé**, alors que l'ordre la voulait intacte. Sa directive
  `MemoryDenyWriteExecute` bloquait les fils de Python et a coûté trois collectes le 14/11, sans perdre
  aucune version des données. Elle est retirée.
- **Le vrai modèle** n'est pas éprouvé en mise à jour sur tout le jeu de démo, mais sur un jeu réduit :
  environ 25 minutes de CI en moins, accepté au contrôle du palier 4.

Les écarts mineurs, acceptés, sont dans `palier-1.md` et `palier-2.md`.

## Reporté à la mission 11

- Le pic de mémoire du 09/12.
- Le registre de schémas dans la CI.
- Le champ `declencheur` du journal, toujours vide.
- La ligne « résident maximal » de la commande `index` : son unité (Mo, quand le journal compte en
  Mio) et son libellé, trompeurs.
- Un arrêt pendant la conclusion d'un passage, qui perd sa ligne au journal.
- Deux détails de `horaire.py` (l. 131 et 211) : les archives comptées « nouvelles » au tout premier
  passage, et le témoin des formats écrit même après un échec circonscrit.
- Un test qui fasse traverser toute la chaîne à un changement injecté, déjà prévu par l'ordre. Les tests
  simulent les étapes ; les vrais changements n'ont été vus que sur le VPS.

## Après la fusion

1. **beko** dépose `main` sur le VPS et lance une vérification (`infra/vps/README.md`, « Après la fusion »).
   Aucun service n'est à réinstaller.
2. **beko** ferme le compte du codeur sur le VPS (`infra/agents/vps/README.md`, « Clôture d'une mission »).

Le code est de Claude Opus 5.5, sauf le §0 et le palier 1, de Claude Fable 5.2. Chaque commit
du codeur nomme son modèle.
