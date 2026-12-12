# Mission 10 — relevés de fin de la première observation (IeC)

**Date** : 29/11/2026 · relevés de beko vers 22 h UTC. Ils étaient prévus le 25/11 : les
compteurs et les journaux couvrent la période jusqu'au 29/11. Le journal des passages et
`chaine etat` sont lus par l'IeC, en lecture.

## Les cinq morts du 20/11, vues par le noyau

| mort (noyau) | passage | `anon-rss` | `file-rss` | somme | résident noté par la chaîne |
|---|---|---|---|---|---|
| 10:22:00 | 10:17:31 | 471,8 Mio | 42,3 Mio | 514,1 Mio | 514 Mio |
| 11:35:17 | 11:17:30 | 472,9 Mio | 42,4 Mio | 515,3 Mio | 515 Mio |
| 12:22:27 | 12:17:30 | 472,5 Mio | 42,6 Mio | 515,1 Mio | 515 Mio |
| 13:21:26 | 13:17:30 | 472,4 Mio | 42,5 Mio | 514,9 Mio | 514 Mio |
| 14:22:43 | 14:18:38 | 472,5 Mio | 42,4 Mio | 514,9 Mio | 514 Mio |

- **Le plafond de l'unité a tué, et non un manque de mémoire du VPS.** Chaque ligne porte
  `constraint=CONSTRAINT_MEMCG` et `oom_memcg=/system.slice/pharmaflux-chaine.service`. Alamel
  n'y est pour rien.
- **Chaque fois, un processus `python` de l'unité est tué.** Il a l'`oom_score_adj` de 500 que
  fixe `OOMScoreAdjust`. Chaque mort tombe à la seconde de la fin du passage dans le journal de
  la chaîne. Celle de 11:17 est venue à 11:35:17.
- **C'est le processus principal de `index mettre-a-jour`.** La chaîne a vu l'étape tuée par le
  signal 9. Si le sous-processus des fragments avait été tué, l'étape aurait rendu le code 2.
- **Sa mémoire est anonyme** : environ 472 Mio, plus 42 Mio de fichiers. La somme est
  exactement le résident que la chaîne a noté, et le processus remplissait seul le groupe : le
  noyau en avait déjà repris tout le cache. À 15:17, la tentative réussie a culminé à 372 Mio.
- **systemd** écrit, cinq fois : « The kernel OOM killer killed some processes in this unit »,
  puis « Failed with result 'exit-code' ». `OOMPolicy=continue` a donc joué son rôle : la chaîne
  a écrit sa ligne, puis elle est sortie en 1.
- **Aucune autre mort** n'apparaît dans les journaux du noyau et de la chaîne, du 15/11 à
  19:00 UTC jusqu'au 29/11.

**Pour l'analyse du codeur** (`incident-index-20-11.md`, question 2) :
- **confirmé** : le pic est la mémoire anonyme du processus principal, c'est-à-dire le modèle,
  l'encodage du lot et la requête d'écriture ;
- **non tranché** : la part de l'encodage et celle de l'écriture. Le palier 4 borne les deux ;
- **reste une hypothèse** : les 1 053 s de 11:17. Le groupe de l'unité disparaît après chaque
  passage, et son compteur `max` avec lui.

## La mémoire des conteneurs

Les deux conteneurs sont `Up 13 days (healthy)` : ils n'ont pas redémarré depuis le 16/11. Les
compteurs couvrent donc la période du 16/11 à 19:31 UTC jusqu'au 29/11.

| | `docker stats` | `memory.peak` | anon | file | max | oom_kill |
|---|---|---|---|---|---|---|
| Redpanda | 192,8 MiB | 489 070 592 (466,4 Mio) | 167,6 Mio | 133,6 Mio | 0 | 0 |
| Qdrant | 43,22 MiB | 536 870 912 (512,0 Mio) | 27,0 Mio | 251,0 Mio | **4 523** | 0 |

- **Redpanda** monte à 466,4 Mio, contre 464,2 Mio le 17/11. Il reste loin de son plafond de
  1 Gio.
- **Qdrant a atteint son plafond de 512 Mio.** Son compteur `max` est passé de 0 le 17/11 à
  4 523, mais Qdrant n'a jamais été tué.
  - Sa mémoire propre reste petite (27 Mio d'anon). Le plafond agit sur le cache des segments,
    que le noyau a repris 4 523 fois.
  - Le compteur ne date rien. Deux causes sont possibles : le lot du 20/11, ou les vérifications
    de chaque nuit, qui lisent toute la collection.
  - À surveiller : beko relit ce compteur à la fin de la seconde observation. S'il a grandi sans
    gros lot, ce sont les vérifications.
- **La collecte** monte à 166,6 Mio au plus sur la période, contre 104,3 Mio le 17/11. Le chiffre
  vient de systemd, en base 1024. Il reste sous son plafond de 256 Mio, et sa date est inconnue.

## Les 2 Go, mesurés comme au point B

Redpanda 466,4 + Qdrant 512,0 + chaîne 512 + collecte 166,6 = **1 657,0 Mio**, sous les 2 048 Mio.
- La chaîne est comptée à son plafond, qu'elle atteint à chaque passage par le cache.
- C'est une borne haute : les quatre pics ne tombent pas au même moment.

## La première observation est close

Ses critères sont ceux de l'addendum 1, tels que l'addendum 3 les a tranchés :
- **48 heures sans intervention** : atteintes le 17/11, redémarrage compris.
- **Cinq passages porteurs, dont un lot de la semaine** : six passages porteurs, et le lot du
  vendredi 20/11, passé sans geste de personne. Il a coûté cinq morts et 18 253 s de délai, d'où
  le palier 4.
- **Les vérifications** sont conformes chaque nuit.
- **Les 2 Go** : 1 657,0 Mio au plus.
- **Le Mac** est au repos.

## La seconde observation, au 29/11 à 22:00 UTC

- **127 passages et 5 vérifications** sur `b855b19`, tous complets. Les vérifications sont
  conformes chaque nuit.
- **48 heures sans intervention** : atteintes le 26/11 à 14:31:48 UTC.
- **Trois passages porteurs**, les nuits du 25, du 26 et du 29/11 (`CIS_CIP_bdpm`), avec un délai
  de 57 à 58 s. L'étape `index` monte à 435 Mio au plus.
- **Aucun lot d'au moins 1 000 CIS** n'est arrivé depuis le 20/11. La borne est le 08/12.

## Ce que le codeur en fait, dans le commit de l'observation

1. Il reporte ces relevés dans `observation.md`.
2. Il ajoute à `incident-index-20-11.md` une courte section « Ce qu'a dit le noyau » : ce qui est
   confirmé, et ce qui reste ouvert. Il ne réécrit pas le reste de l'analyse.
3. Il ajoute Qdrant au plafond dans l'ADR 0014, sous « À surveiller », avec ses chiffres.
4. Il commite ce fichier tel quel.

**À la fin de la seconde observation**, beko relance les trois commandes des conteneurs
(`docker ps`, `docker stats`, les cgroups) et celle du pic de la collecte.
