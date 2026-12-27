# ADR-0003 — Disponibilité : une ligne qui disparaît est une fin de publication, pas une remise à disposition

**Statut :** **accepté**, corrigé par la mission 11 (25/12/2026) ; proposé le 26/10/2026, à revoir
avant le 07/12/2026, revu en retard · **Date :** 2026-10-26 · **Missions :** 01, 11
**Remplace / remplacé par :** —

## Contexte

`CIS_CIP_Dispo_Spec.txt` reprend les fiches « Disponibilité des produits
de santé » de l'ANSM (`docs/donnees/bdpm.disponibilite.md`, archive du
24/10/2026) : 703 lignes, 679 CIS, 290 fiches distinctes. Quatre statuts :
tension d'approvisionnement 499, **remise à disposition 119**, rupture de
stock 61, arrêt de commercialisation 24. La date de remise à disposition
est renseignée sur les 119 lignes de statut 4 et sur elles seules, toujours
égale à la date de début. 47 lignes ont un début postérieur à leur mise à
jour (un arrêt annoncé au `01/07/2027`). Aucune combinaison de colonnes
n'est unique ; 5 lignes entières sont en doublon. Le PRD v0.1 (§6.3)
lisait une ligne qui disparaît comme une « fin de la situation (remise à
disposition probable) ». L'archive ne compte encore qu'une version du
fichier (datée du 21/10 par la page BDPM) : aucune disparition n'a été
observée.

## Décision

**La remise à disposition est un statut explicite du fichier (code 4,
daté). Une ligne qui disparaît est une fin de publication de la fiche par
l'ANSM**, qui survient après une remise (la ligne 4 reste un temps puis
part), après un arrêt de commercialisation, ou par retrait ou correction de
la fiche ; ce n'est pas, en règle, une remise à disposition. Le Lot 1
compare ligne à ligne (CIS, CIP13, lien ANSM) ; **la disparition qui a un
sens se compte par médicament (CIS)** (révision de la mission 11, plus bas).
L'assistant (Lot 3) dit d'une ligne disparue : « la fiche n'est plus publiée
par l'ANSM depuis le <date> », sans affirmer de remise à disposition.

**Méthode d'observation**, sur les archives successives, par fiche :
(a) combien de lignes passent par le statut 4 avant de disparaître, et
combien disparaissent directement depuis 1 ou 2 ; (b) la durée de vie d'une
ligne 4 ; (c) si une ligne disparue réapparaît, et avec quel statut ;
(d) la fréquence de changement du fichier. Les archives se listent avec
`pharmaflux.bronze.lister`, se lisent avec les contrats, et deux versions se
comparent sur l'ensemble des triplets (CIS, CIP13, lien).

**Critère de passage à « accepté »** : au moins trente disparitions
observées, dont au moins quatre sur cinq précédées d'un statut 4 ou d'un
statut 3 sur la même fiche. Si la majorité des disparitions viennent
directement d'un statut 1 ou 2, la lecture du PRD v0.1 reprend du poids
(la fin de la situation ne serait pas toujours publiée) et l'ADR est
réécrit, avec une règle d'inférence prudente et datée.

## Révision de la mission 11 (25/12/2026)

**Les observations**, sur la copie de l'archive du Mac : 7 versions du fichier,
du 24/10 au 24/12/2026, de 703 à 733 lignes.

| On compte… | Disparues | Après un statut 4 | Après un statut 3 | Directement depuis 1 ou 2 |
|---|---|---|---|---|
| la ligne (CIS, CIP13, lien), comme le critère d'origine | 60 | 29 (48 %) | 0 | 31 (52 %) |
| la fiche (le lien ANSM) | 36 | 26 (72 %) | 0 | 10 (28 %) |
| **le médicament (CIS)** | **34** | **27 (79 %)** | 0 | **7 (21 %)** |

- **La ligne compte mal.** 24 des 31 départs directs de lignes concernent un médicament toujours
  signalé à la version suivante, sous une autre ligne : ce sont des fiches réécrites (un CIP13
  ajouté ou retiré, un lien changé), pas des fins.
- **Une ligne au statut 4 reste au moins six mois** : de 184 à 397 jours après sa date de début,
  médiane 211. Une remise quitte le fichier longtemps après avoir eu lieu.
- **Un cas éclaire la règle.** Le trandolapril 2 mg (CIS 62961098) part le 09/12 depuis une
  tension d'approvisionnement, puis **revient le 16/12** avec une remise à disposition datée du
  04/12. L'ANSM a donc retiré la tension avant de publier la remise. Si l'on avait lu la
  disparition comme une remise, on aurait eu raison par hasard ; on l'aurait affirmé une semaine
  avant la source.
- **Sept médicaments sur 34 ont quitté le fichier sans remise annoncée**, le trandolapril compris.
  Il est le seul revenu ; les six autres sont toujours absents du fichier au 24/12.

**Le critère d'origine n'est pas atteint** : trente disparitions au moins, dont quatre sur cinq
après un statut 4 ou 3. Compté par ligne, 48 % seulement ; compté par médicament, 79 %, pour
80 % demandés.

**Ce qui change.**
- **L'unité devient le médicament (CIS).** Une ligne remplacée par une autre du même CIS n'est
  pas une fin de publication : le critère d'origine mêlait les fins et les réécritures.
- **« Après une remise ou un arrêt » devient un constat chiffré**, pas une règle : 27 sur 34.
- **La règle est gardée, et elle sort renforcée** : une disparition n'est jamais lue comme une
  remise à disposition. Le trandolapril montre que la disparition peut précéder la remise
  publiée ; les six autres départs directs, qu'une remise ne la suit pas toujours.
- **Rien ne change au calcul** (événements, silver, gold, index), ni à la phrase de l'assistant.

**Pourquoi l'accepter malgré le critère manqué** : le critère devait départager deux lectures.
Les observations ne soutiennent pas la lecture du PRD v0.1 (« remise probable ») : sept
médicaments sur 34 sont partis sans remise annoncée, et un seul est revenu, avec une remise
publiée après coup.
Elles confirment la lecture prudente, qui ne déduit rien. Rester « proposé » attendrait un
chiffre qui ne changerait pas la décision.

## Conséquences

- Le Lot 1 émet un événement `supprimee` daté pour une fiche disparue, sans
  en déduire un statut ; le statut 4 donne un événement `modifiee` ordinaire.
- Le Lot 3 ne répond jamais « remis à disposition » à partir d'une
  disparition ; il cite le dernier statut publié et sa date.
- À surveiller : les quatre mesures ci-dessus, relevées au plus tard le
  07/12/2026 par l'IeC ou le codeur. **Relevées le 25/12/2026** par la
  mission 11 (la révision plus haut) ; le fichier a changé six fois en deux
  mois, et non chaque semaine.
- À surveiller ensuite : un médicament qui revient après une disparition, et
  avec quel statut (un seul cas en deux mois).

## Options écartées

| Option | Pourquoi pas |
|---|---|
| Disparition = remise à disposition probable (PRD v0.1) | contredit par le fichier : la remise est un statut daté, et des tensions de 2023 sont toujours publiées alors qu'aucune remise antérieure à 2025 ne l'est |
| Ignorer les disparitions | une fiche qui part est une information (fin d'arrêt annoncé, correction) ; l'événement `supprimee` doit exister |
| Déduire le statut de `CIS_bdpm.txt` (commercialisé ou non) | autre granularité (spécialité, pas fiche) et autre rythme de mise à jour ; 34 lignes de Dispo_Spec portent déjà sur des CIS « Non commercialisée » |

## Références

PRD v0.2 §6.3, §9 (risque « sens d'une disparition ») · ordre de mission 11,
addendum 1 (E) · `docs/rapports/mission-11/points-a-trancher.md` (E) et
`palier-2.md` · ordre de mission 01
(§0 E, question 3 ; addendum 1) · `docs/rapports/mission-01/points-a-trancher.md`
(E) · `docs/donnees/bdpm.disponibilite.md` · `docs/donnees/README.md`.
