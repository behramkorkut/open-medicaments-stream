# Mission 10 — revue finale (IeC)

**Date** : 12/12/2026 · sommet contrôlé : `c35db05`.

**Verdict : feu vert pour la fusion**, quand la CI du sommet sera verte. Le sommet n'ajoute à `c35db05`
que ce fichier.

## La condition du pic : tenue

Le journal de la chaîne est relu jusqu'au passage du 11/12 à 23:17:31 UTC.
- Aucun second passage au-dessus de 450 Mio : 436 Mio au plus, en dehors du 20/11 et du 09/12.
- 629 passages, dont 624 complets, et 28 vérifications. Aucune mort depuis le 20/11.
- `chaine etat` : à jour, formats conformes, aucune unité en échec.

Le report du pic à la mission 11 est donc confirmé. beko fusionne sans attendre : si un passage dépasse
450 Mio entre ce relevé et la fusion, il revient à l'IeC.

## Ce que l'IeC a vérifié

- **Les relectures** : la première NON CONFORME, son bloquant levé et éprouvé vers le VPS ; la seconde
  CONFORME sur `6696b6b`. Ses quatre points sont réglés en `c35db05`.
- **Le code** : `src/` et `uv.lock` sont identiques à `b855b19`, qui tourne sur le VPS depuis le 24/11.
- **`c35db05`** : dans `rapatrier.sh`, un commentaire seulement. `test_rapatrier.py` : 6 passés, relancés
  par l'IeC. `ruff` conforme.
- **La CI** de `6696b6b` est verte (run 48894035246). Celle du sommet reste à lire.
- **Les chemins réservés** : aucun n'est modifié par la branche, hors `docs/relectures/`.

## `pr.md` : accepté

Ses chiffres correspondent au journal de la chaîne, à `chaine etat` et à la CI. La cible de 60 s non
tenue et le pic inexpliqué sont dans l'introduction, comme il faut. Les trois ajouts du codeur sont
justes et restent :
- la copie hebdomadaire non tenue ;
- l'unité de la collecte modifiée, et les trois collectes perdues le 14/11 (21:02, 21:17, 22:17 UTC) ;
- le test par changement injecté, à la mission 11.

## Pour la mission 11

Les reports de `pr.md`, plus :
- l'heure de connexion de beko le 09/12, à comparer avec le pic de 00:17 UTC ;
- les faux positifs du garde-fou pour l'IeC ;
- la revue de l'ADR 0003, due avant le 07/12, dont l'IeC n'a pas trouvé trace.

## Après la fusion

1. Le VPS sur `main` : `infra/vps/README.md`, « Après la fusion ».
2. La clôture du compte du codeur : `infra/agents/vps/README.md`, « Clôture d'une mission ». Les agents
   n'ont alors plus aucun accès au VPS.
3. Un redémarrage du VPS, au choix de beko, hors de la minute `:17` et de 03:40 UTC : un noyau plus
   récent est installé depuis le 09/12.
