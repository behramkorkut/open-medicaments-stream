# Mission 11 — contrôle de la CI du palier 2, second run (IeC)

**Date** : 26/12/2026 · commit testé : `4a1fc1c` · run `51992393556`, tentative 1 (PR 12).

**Verdict : vert, avec le test D passé et non sauté. Le rejeu du pic (B) peut partir. Une retouche est
demandée : la limite du job `integration`.**

## Ce qui est vérifié

| Quoi | Résultat |
|---|---|
| `verifier` | vert, 9 min 25 s sur 15 ; 1 066 passés, 21 sautés (sans services, c'est attendu) |
| Tests d'intégration | 15 passés, aucun sauté |
| Vrai modèle | 5 passés |
| Le test D (`-m chaine`) | **1 passé, aucun sauté**, 65,9 s |
| `integration` | vert, **18 min 40 s sur 20** |

Les deux défauts du run 51798198035 sont corrigés : le test des lignes d'avancée et la 4d passent.

**Le délai du changement injecté** : indexé en 14,0 s (événements 4,3 s, silver 1,7 s, index 6,6 s). Ce
chiffre vaut pour le jeu de démo et l'encodeur de test. Il ne dit rien du délai sur le VPS.

**La durée du test D** passe de 12,9 s à 65,9 s, sans que la chaîne ait ralenti : le run précédent
s'arrêtait à la 4d, donc avant `index verifier` et `chaine etat`. Le détail de ces deux commandes
n'est pas mesuré dans le journal.

## La retouche : la limite du job `integration`

Le job a fini à 80 secondes de sa limite de 20 minutes. Sa durée varie déjà beaucoup d'un run à
l'autre : de 13 min 34 s à 17 min 19 s dans la série du palier 1, sur le même commit et sans le test D,
qui ajoute maintenant plus d'une minute. Et la collecte du test rattrape chaque bascule de jour
depuis le 27/10. Un runner un peu lent suffirait donc à couper un run sain. C'est le défaut que
l'addendum 2 a fait corriger pour `verifier`.

- **`timeout-minutes` du job `integration` passe de 20 à 30** dans `ci.yml`, avec la raison en
  commentaire. Rien d'autre ne change dans ce fichier.
- Un commit à part, tout de suite. Il partira avec le push de la conclusion de B : une seule CI pour
  les deux.

## Ce qui suit

1. beko pose l'étiquette `rejeu-pic`. Le rejeu tourne sur `4a1fc1c`, sans attendre la retouche.
2. beko dépose l'artefact dans `data/m11/rejeu-pic/` du dossier du codeur.
3. Le codeur conclut B dans `docs/rapports/mission-11/conclusion-pic.md`, selon la table du §0 B.
