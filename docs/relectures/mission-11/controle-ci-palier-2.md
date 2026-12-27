# Mission 11 — contrôle de la CI du palier 2 (IeC)

**Date** : 26/12/2026 · commit testé : `d630b44` · run `51798198035` (PR 12).

**Verdict : rouge, par deux défauts du palier 2. Ce ne sont pas des pannes connues : on ne relance
pas, on corrige.** Le registre n'est pas en cause, et la retouche de B (`d630b44`) est acceptée.

## 1. `verifier` : un test d'avancée instable

`tests/test_index_maj_bornes.py:313` exige que le maximum soit au moins égal au résident. Le run a
donné :

```
mise à jour, modèle chargé : résident 1087 Mio, maximum 1086 Mio
```

Les deux nombres viennent de deux compteurs du noyau, lus à des moments différents. Le résident
est lu dans `/proc` (`resident_courant_mio`). Le maximum vient de `ru_maxrss`, en Kio, arrondi à
part. Sous Linux, le compteur de `/proc` est tenu par processeur et se synchronise en retard. Un
écart d'un Mio dans ce sens est donc possible. **Le test serait intermittent, exactement ce que le
palier 1 vient de supprimer.**

**La correction** : la ligne affiche comme maximum `max(ru_maxrss, résident courant)`, avec la raison
en commentaire. L'inégalité du test devient alors vraie par construction, et le test la garde. Ne
relâche pas le test seul : la ligne lue sur le VPS doit, elle aussi, rester cohérente.

Les 1 087 Mio ne disent rien du VPS. Le test utilise un faux encodeur (`EncodeurCharge`), qui ne
charge aucun modèle. Le chiffre mesure le processus pytest, qui a déjà fait tourner la suite
entière. Ce n'est pas un résultat de B.

## 2. Le test D : la vérification 4d dépend du classement

Les vérifications 4a, 4b et 4c passent : l'événement, le silver et l'index portent bien le
changement. La 4d échoue :

```
AssertionError: Reponse(comportement='abstention', … 'code_cis': '64667202', 'section': 'disponibilite' … 'regle': 'porte_structurelle')
```

L'encodeur de test ne fait pas de sémantique. La recherche ramène donc un autre médicament
(64667202), et la porte structurelle s'abstient. Le test vérifiait le classement d'un encodeur qui
n'en a pas, et non la fraîcheur de ce qui serait fourni au LLM.

**La correction** : la 4d doit prouver la même chose sans dépendre du classement. Ce qui serait fourni
au LLM pour LARIAM 250 mg doit contenir le nouveau fragment et jamais l'ancien. Choisis la voie
dans le code existant de l'assistant : une question que la résolution par nom rattache à ce CIS, ou
l'étape de `preparer` qui suit la recherche, appliquée aux fragments de ce CIS. **Ne retire pas la
4d, et ne l'affaiblis pas en un simple `isinstance`.** Si aucune voie n'existe sans toucher au code
de l'assistant, arrête-toi et pose la question à l'IeC : l'assistant n'est plus développé
(addendum 2).

Le test a duré 12,9 s. Le coût des bascules de jour reste faible pour l'instant.

## Ce qui suit

1. Un commit, avec les deux corrections et ce fichier tel quel.
2. beko pousse. Il faut une CI verte, avec le test D passé. Un rouge se lit avant toute relance.
3. Puis l'étiquette `rejeu-pic`, comme prévu.
