# Mission 10 — relevés de fin de la seconde observation, et décision (IeC)

**Date** : 11/12/2026, vers 22 h UTC. Le journal des passages, `chaine etat` et l'état des unités
sont lus par l'IeC, en lecture. La mémoire des conteneurs vient des relevés de beko du 09/12.

**Décision** : la seconde observation est close, sur la preuve demandée par l'addendum 3. Un pic
de 499 Mio, venu après, reste inexpliqué : il est reporté à la mission 11, sous condition (dernière
section).

## La preuve : le lot du 01/12

Le passage de 16:17:32 UTC, sur `b855b19`, a traité 9 archives. Il a touché **1 478 CIS**.

| Condition de l'addendum 3 | Relevé |
|---|---|
| au moins 1 000 CIS | 1 478, tous par une version |
| un seul passage, aucune étape tuée | complet, code 0, 431,3 s, 0 mort |
| `index` sous 450 Mio | **429 Mio** |
| lignes d'avancée au journal | oui : encodage à 295 Mio, écriture à 207-211 Mio |

L'étape `index` a duré 406,1 s : 1 220 textes encodés, 2 028 points écrits, 129 retirés. La
première écriture vient après le dernier encodage, et le modèle est rendu entre les deux, comme
le veut le palier 4.

Ce lot est plus petit que celui du 20/11 (5 200 CIS). Il ne prouve donc rien au-delà de sa
taille.

## Le reste de l'observation, du 24/11 à 14:31:48 au 11/12 à 21:18 UTC

- **415 passages et 17 vérifications**, tous complets, code 0, sur `b855b19`. Aucun signalement,
  aucune collection orpheline, aucun passage horaire manqué.
- **48 heures sans intervention** : atteintes le 26/11 à 14:31:48 UTC.
- **17 passages ont mis l'index à jour**, pour trois demandés.
- **Délais** : de 52 à 99 s de l'observation à l'index, sauf deux :
  - 432 s pour le lot du 01/12 ;
  - 3 665 s le 03/12. La disponibilité avait perdu 1,4 % de ses lignes : le garde-fou de volume a
    attendu le passage suivant pour confirmer. C'est le comportement voulu.
- **`InfoImportantes` servi vide** : encore écarté chaque fois (par exemple les 03/12 et 09/12).

## Le redémarrage du 09/12

beko a redémarré le VPS ; il est revenu à 01:25:44 UTC, entre les passages de 01:17 et de 02:17.
Les conteneurs, le filtre de sortie et les deux minuteurs sont revenus seuls. La vérification de
03:40 est conforme. Aucune unité n'est en échec.

Ubuntu a ensuite installé un noyau plus récent, le 09/12 à 06:46 UTC (7.0.0-48). Le VPS tourne
sur le 7.0.0-44.

## La mémoire (relevés de beko du 09/12)

Les conteneurs étaient `Up 3 weeks` : ces relevés précèdent le redémarrage, et leurs compteurs
partent du 16/11.

| | `docker stats` | `memory.peak` | anon | file | max | oom_kill |
|---|---|---|---|---|---|---|
| Redpanda | 161 MiB | 466,4 Mio | 133,1 Mio | 162,6 Mio | 0 | 0 |
| Qdrant | 27,43 MiB | 512,0 Mio | 17,1 Mio | 76,5 Mio | 4 523 | 0 |

- **Qdrant** : `max` n'a pas bougé depuis le 29/11. Les vérifications de chaque nuit n'en sont
  donc pas la cause, et le lot du 01/12 non plus. Le plafond a été touché entre le 17/11 et le
  29/11, probablement au lot du 20/11, sans preuve.
- **Collecte** : pic de 172,1 Mio.
- **Somme des pics** : 466,4 + 512 + 512 (chaîne) + 172,1 = **1 662,5 Mio**, sous les 2 Go.
- **Noyau et systemd** : aucune mort depuis celles du 20/11.

## Réserve : 499 Mio le 09/12 à 00:17 UTC

Le seuil d'alerte de 450 Mio a été franchi une fois, à 13 Mio du plafond, sans mort.

| Passage | CIS | encodés | étape `index` | maximum du processus principal |
|---|---|---|---|---|
| 01/12 16:17 | 1 478 | 1 220 | 429 Mio | 355 Mo |
| 04/12 00:17 | 297 | 294 | 425 Mio | 354 Mo |
| **09/12 00:17** | **104** | **159** | **499 Mio** | **523 Mo** |
| 10/12 00:17 | 9 | 17 | 428 Mio | 352 Mo |

Ce qui est établi :
- 523 Mo font 499 Mio : le pic est celui du **processus principal**. Le sous-processus des
  fragments est resté à 445 Mo, comme d'habitude.
- **Il est bref, mais pas situé.** La ligne du journal l'appelle « encodage » ; c'est en fait le
  maximum du processus sur toute sa vie, écriture comprise. Les lignes d'avancée donnent 295 puis 300 Mio en fin de lot, et 211 Mio à
  l'écriture.
- **La taille du lot n'explique rien** : 104 CIS ont pris plus de mémoire que 1 478.
- Le code était le même avant et après. Le passage précède le redémarrage et la mise à jour
  d'Ubuntu.

Ce qui ne l'est pas :
- **La cause.** Les quatre formes de lot de l'encodeur ont toutes dû servir au remplissage du
  14/11, qui n'a pas dépassé 356 Mo : une forme seule ne suffit pas à l'expliquer.
- **Le lien avec le 20/11.** Le processus principal y mourait à 515 Mio. La part de l'encodage et
  celle de l'écriture n'avaient pas été tranchées. Ce pic rend l'encodage plus suspect, sans le
  prouver.

Le risque : si ce pic dépend des textes, il se reproduit à chaque reprise. Un lot qui le porterait
au-dessus de 512 Mio bloquerait la chaîne au même endroit, ce que le palier 4 devait empêcher.

## L'analyse du codeur, et la décision de l'IeC (11/12)

L'analyse est dans `docs/rapports/mission-10/pic-index-09-12.md`. **Elle est acceptée, et la cause
n'est pas trouvée.**
- Les 159 textes et leur ordre sont retrouvés. Aucun n'est tronqué, le plus long fait 312 jetons,
  et les deux appels comptent 85 et 74 textes : rien qui sorte des bornes du palier 4.
- L'essai sur le Mac a été arrêté avant toute mesure. La comparaison demandée manque.

**Décision : report à la mission 11**, pour trois raisons :
- une correction sans cause établie ne pourrait pas être vérifiée ;
- le pic est isolé : un passage sur les 17 qui ont mis l'index à jour, sans mort ;
- une étape tuée se lit dans `chaine etat`, et les appels finis restent au cache.

**Le risque accepté** : la marge n'était que de 13 Mio. Si le pic dépend des textes et passe
512 Mio dans un même appel, la chaîne se bloque à cet appel jusqu'à un geste. L'ADR 0014 l'écrit
tel quel, sous « À surveiller ».

**La condition** : si un second passage dépasse 450 Mio avant la fusion, cette décision tombe et
l'IeC la reprend. Il relit le journal de la chaîne à la revue finale.

**Pour la mission 11** : le maximum du résident à chaque ligne d'avancée, le libellé
« encodage » de la ligne finale, puis l'essai des deux appels sous Linux. Les lots ou les threads
ne changent qu'après une mesure.

Le commit de l'observation peut partir, tel que l'addendum 3 le décrit, avec ce fichier tel quel.
