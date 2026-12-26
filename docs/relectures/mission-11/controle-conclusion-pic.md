# Mission 11 — contrôle de la conclusion sur le pic, et clôture du palier 2 (IeC)

**Date** : 26/12/2026 · commit contrôlé : `bdef9f8` · rejeu : run `52012694812` sur `4a1fc1c`.

**Verdict : acceptée. Le palier 2 est clos.** Une mise à jour de l'ADR 0014, que le codeur a proposée,
est demandée avant le push.

## Ce qui est vérifié

| Quoi | Comment | Résultat |
|---|---|---|
| Les mesures | les 80 lignes de l'artefact, recalculées par l'IeC | conformes au tableau, 20 par jeu et par réglage |
| « Aucun appel n'élève le maximum » | maximum comparé à celui d'après le chargement | vrai dans les 80 processus |
| Les probabilités | (16/17)^40 et (16/17)^80 | 8,8 % et 0,8 % : conformes |
| 351 à 355 Mo en Mio | recalculé | 335 à 339 : conforme |
| Les lignes de journal citées au §4 | cherchées dans `construction.py` et `cli.py` | elles existent |
| Le journal du VPS (`--namespace=pharmaflux`) | `pharmaflux-chaine.service` | conforme ; la commande n'a pas été lancée |
| Le périmètre | `git diff --stat 4a1fc1c HEAD -- src tests infra` | aucun fichier |

## L'avis

- **La décision est la bonne** : c'est la ligne « jamais » de la table du §0 B. Ni les lots ni les fils ne
  changent, et la mesure reste.
- **Les limites sont écrites sans détour** : cause inconnue, pic rare non exclu, runner différent du VPS.
  Le codeur en ajoute deux, justes : le rejeu ne couvre que le chargement et l'encodage, et les
  499 Mio sont le maximum de toute la vie du processus.
- **Le §4 rend la suite praticable** : il dit quoi lire si le pic revient, et ce qu'on en ferait.

## La mise à jour de l'ADR 0014 : acceptée

Deux passages sont dépassés depuis le point C du palier 2 :
- l'arrêt pendant la conclusion d'un passage (« Le correctif est reporté à la mission 11 ») ;
- le champ `declencheur` (« est donc vide […] reporté à la mission 11 »).

Dis ce que la mission 11 a corrigé, et que le VPS n'en profite qu'après le dépôt. Garde le constat
d'origine : un ADR raconte aussi ce qui était vrai. Un commit à part, avec ce fichier tel quel.

## Ce qui suit

1. beko pousse `2a7b9da`, `bdef9f8` et ce dernier commit ensemble : une seule CI, qui doit être verte.
2. Puis la relecture 1, par Claude Opus 5.5 (addendum 3), dans une session neuve lancée par beko.
