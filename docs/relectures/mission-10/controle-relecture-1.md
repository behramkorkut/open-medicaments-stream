# Mission 10 — suites de la relecture 1 (IeC)

**Date** : 11/12/2026 · relecture : `relecture-1.md`, sur `29b4737`, NON CONFORME, 1 bloquant.

**Le bloquant est fondé. Il se corrige maintenant, sans report.** L'IeC ne l'avait pas vu au contrôle
du palier 3, alors que `palier-1.md` l'y renvoyait.

## Décision, point par point

| Point | Décision |
|---|---|
| **Bloquant** : `rapatrier.sh` (question 24) | à livrer dans cette mission |
| 1. copie des pages d'avis absente du journal | à corriger |
| 2. SIGTERM pendant la conclusion | **report à la mission 11**, voir plus bas |
| 3. test des retraits bornés | à corriger, dans le test seulement |
| 4. comptes de vérifications | à corriger, chiffres ci-dessous |
| 5. ADR 0014, déclencheur | à corriger : « reporté à la mission 11 » |
| 6. commande de l'essai `prctl` | une ligne dans `pr.md` |

**Le bloquant, ce qui est attendu**
- `rapatrier.sh` exclut `bronze/has/` et `manifeste/has-pages.jsonl`, ancrés à la racine de la
  source.
- Il affiche le retard : le dernier passage de la copie et celui du VPS, avant et après. Avec
  `--simuler`, il n'écrit rien. Si une des deux dates manque, il le dit sans échouer.
- Un test le prouve sans réseau, avec une source et une destination temporaires : un manifeste HAS
  plus récent dans la destination reste à l'octet, et la partie BDPM est copiée.
- `infra/vps/README.md:313` et `infra/planification/README.md` disent ce que fait le script.
- Aucun agent ne le lance vers le VPS : beko fera l'essai avec `--simuler`.

**Le point 2, pourquoi un report.** Le constat est juste : `Interruption` est une `BaseException`, et
la ligne du passage serait perdue. Mais la fenêtre est courte, la perte se limite à une ligne de
journal, et une correction changerait le code de la chaîne après son observation. `src/` reste donc
celui de `b855b19`, qui a tourné du 24/11 au 11/12. L'ADR 0014 le note sous « À surveiller ».

**Le point 4, recompté dans `passages.jsonl`**
- Au 19/11 au soir : **5** vérifications, celle de la mise en service (15/11 à 18:47) et quatre nuits,
  du 16 au 19/11. Le « 6 » du journal et du contrôle du palier 3 est faux, et l'erreur est aussi
  celle de l'IeC. « 5 à 03:40, plus celle de la mise en service » est faux de même.
- Première observation, jusqu'au 24/11 à 14:31:48 UTC : **11**, dont celle d'après le dépôt (14:25:24).
- Seconde observation : 17. Total : 28.
- Le journal s'ajoute en fin de fichier : la correction y est une ligne neuve.

## Les remarques

- **Les délais** : `pr.md` ne donne que ceux de `chaine etat`, avec leur définition.
- **L'essai de mesure sur le Mac** pour le pic du 09/12 venait d'une demande de l'IeC, contraire à
  l'addendum 1 (« ni mesure »). Il a été arrêté sans chiffre. L'écart est celui de l'IeC ; `pr.md` le
  nomme.
- **`horaire.py:131` et `:211`** : reportés à la mission 11, avec le point 2.

## Ce qui suit

1. Le codeur corrige par un nouveau commit et écrit `reponse-relecture-1.md`.
2. L'IeC contrôle, beko pousse, la CI passe au vert.
3. La relecture 2 ne porte que sur ce commit.

## La CI de `29b4737` (run 48887067558, tentative 1) : rouge, deux pannes connues

- **`integration`** : les 14 tests passent. Le job échoue sur un réessai du registre de schémas
  (`RemoteProtocolError` sur un `POST`, essai 2 sur 3), que la règle A2 refuse. Les étapes
  suivantes n'ont pas tourné. Reste à la mission 11.
- **`verifier`** : 1 041 tests passent, 2 échouent dans `tests/test_has_collecte.py` (l. 327 et 336).
  Ils mesurent une pause avec l'horloge réelle : un runner lent la raccourcit. C'était déjà la
  panne du 15/11.
- Le commit ne change que de la documentation : aucun des deux échecs n'en vient.

**Décision** : les tests HAS se corrigent maintenant, puisque la panne revient. `ClientHas` accepte déjà
une `horloge` : les tests lui en donnent une simulée, sans toucher à `src/`. Si ce n'est pas possible sans
changer `src/`, le codeur le dit et n'y touche pas. Ce run n'est pas relancé : le prochain commit aura
le sien.
