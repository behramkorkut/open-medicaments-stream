# Mission 10 — le pic de 499 Mio du 09/12 à 00:17 UTC : analyse

**Date** : 11/12/2026. Code étudié : `b855b19`, celui du VPS. Aucun code n'est modifié et rien n'a
été lancé sur le VPS.

## Synthèse

- **La cause n'est pas trouvée.** Les textes de ce passage sont identifiés, dans leur ordre exact.
  Ils diffèrent du lot du 01/12 par leur nature et par leurs formes de lot, mais rien ne prouve
  que cette différence fasse le pic.
- **L'essai sur le Mac n'a donné aucune mesure.** Je l'ai arrêté avant la première ligne de
  résultat, parce qu'il chargeait trop la machine de beko. La comparaison demandée reste à faire.
- **Le pic n'est pas situé.** La ligne « résident maximal : encodage 523 Mo » donne le maximum du
  processus principal sur toute sa vie, écriture comprise. Son libellé est trompeur.
- **Avis** : « À surveiller » dans l'ADR 0014, et report à la mission 11.

## Comment les textes ont été retrouvés

- L'entrepôt, le cache des vecteurs, les pages de la HAS et le manifeste ont été copiés du VPS,
  en lecture, dans `data/m10/pic-0912/` (hors de git).
- Les fragments ont été recalculés sur le Mac aux instants du journal de la chaîne. Les comptes
  sont ceux de la production : 479 fragments pour 104 CIS le 09/12, 5 503 pour 1 478 CIS le
  01/12, 1 323 pour 297 CIS le 04/12.
- Le cache garde l'ordre d'insertion. À chaque passage correspond une plage continue de rangs, de
  la longueur attendue (159, 1 220, 294), dans l'ordre que donne le code. Les textes encodés et
  leur ordre sont donc **établis**.

## Ce qui a été encodé

| | **09/12 00:17** | 01/12 16:17 | 04/12 00:17 |
|---|---|---|---|
| maximum du processus principal | **523 Mo** | 355 Mo | 354 Mo |
| textes encodés | 159 | 1 220 | 294 |
| jetons : médiane / maximum | 137 / 312 | 171 / 477 | 82 / 323 |
| textes tronqués à 512 jetons | 0 | 0 | 0 |
| section dominante | `informations` (157) | `informations` (638) | `presentations` (293) |
| appels à l'encodeur | 2 | 22 | 6 |
| textes par appel, au plus | 85 | 81 | 67 |
| passages 2 × 512 de suite, au plus | **15** | 10 | 1 |

Les deux appels du 09/12, en passages du modèle (lignes × largeur), dans l'ordre d'exécution :

| appel | textes | 2 × 512 | 4 × 256 | 8 × 128 | 16 × 64 |
|---|---|---|---|---|---|
| 1 | 85 | 15 | 6 | 4 | 1 |
| 2 | 74 | 13 | 5 | 4 | 0 |

Ce que cela écarte :
- **un texte hors norme** : le plus long a 312 jetons, contre 477 le 01/12 ;
- **une forme nouvelle** : les quatre formes ont servi le 01/12 ;
- **la taille de l'appel** : 85 textes, contre 81 le 01/12.

Ce qui reste particulier : les passages 2 × 512 sont plus nombreux de suite, 15 puis 13, contre 10
au plus le 01/12. L'écart est modeste. Je n'ai pas compté ces suites dans le remplissage du 14/11,
qui a encodé les avis de la HAS sans dépasser 356 Mo : s'il en contenait de plus longues, cette
piste tomberait.

## L'essai sur le Mac

Il devait encoder les textes des trois passages, et un témoin des 256 textes les plus longs du
01/12, dans un processus neuf à chaque mesure. Arrêté en cours, il n'a rien affiché : il n'y a
**aucun chiffre** à en tirer.

## Le lien avec les morts du 20/11

**Établi**
- Les deux fois, c'est le processus principal de `index mettre-a-jour` qui monte.
- Le 20/11, l'ancien code passait à l'encodeur, en un seul appel, tous les textes nouveaux d'un
  lot de 256 CIS, puis les écrivait modèle chargé. Le palier 4 borne l'appel et sépare l'écriture.
- Le 09/12, le code du palier 4 a quand même atteint 499 Mio.

**Hypothèses**
- Le pic du 09/12 vient de l'encodage. C'est le plus probable : le lot écrit était petit (159
  points), et les écritures du 01/12, bien plus grosses, n'ont pas fait de pic. Mais aucune mesure
  ne le situe.
- Le même mécanisme a contribué aux morts du 20/11.
- Le pic dépend des textes, donc se répéterait à chaque reprise ; ou bien il dépend du moment
  (threads d'ONNX Runtime, allocateur), et une reprise passerait. Rien ne tranche.

## Avis

**« À surveiller » dans l'ADR 0014, et report à la mission 11.**
- Le pic est isolé parmi les mises à jour depuis le palier 4, et n'a tué personne.
- Sans cause établie, une correction avant la fusion ne pourrait pas être vérifiée.
- Une mort se verrait, et chaque appel fini reste au cache. Le risque restant : si le pic dépend
  des textes et dépasse 512 Mio dans un même appel, la chaîne se bloque à cet appel. La marge du
  09/12 était de 13 Mio.

Pour la mission 11 :
1. écrire le **maximum** du résident à chaque ligne d'avancée, à côté du résident courant : le
   pic serait situé à un appel près ;
2. corriger le libellé « encodage » de la ligne finale ;
3. rejouer les deux appels du 09/12 sous Linux, avec 2 threads, plusieurs fois ;
4. selon le résultat seulement, réduire `LOT_TEXTES` ou borner les threads.

Si un second passage dépasse 450 Mio avant la fusion, cet avis ne tient plus.
