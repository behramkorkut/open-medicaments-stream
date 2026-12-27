# Mission 11 — contrôle du palier 1 (IeC)

**Date** : 24/12/2026 · commit contrôlé : `90dcda4`.

**Verdict : accepté, avec un ajout avant le push : la contre-épreuve en test permanent.**

## Ce que l'IeC a vérifié

- **Le remède** (`bus/registre.py`) : chaque appel en `absent_ok` envoie `Connection: close`, et lui
  seul. La règle et l'enregistrement gardent leur connexion. Le réessai ne change pas.
- **La règle A2 sans exception** : `pytest_sessionfinish` n'a plus d'exception. Le test de reproduction
  passe à 150 cycles, exige zéro réessai, et laisse ses derniers topics au nettoyage de fin de session.
- **La mesure dans la CI** (`test_le_registre_ne_ferme_que_les_connexions_que_le_client_abandonne`)
  compte les fermetures appel par appel, `DELETE` compris. Elle exige seulement que la règle et
  l'enregistrement ne soient jamais fermés : c'est juste, puisque ce sont les deux connexions que le
  client garde.
- **Relancé par l'IeC** : `test_bus.py`, 29 passés ; `ruff` et `mypy` conformes.

## L'écart : accepté

`Connection: close` sur tous les appels qui peuvent rendre 404, et non sur la seule recherche. Le
coût est une connexion locale de plus par appel. Le registre est local, et la chaîne fait cinq
appels par sujet : c'est négligeable. La mesure de la CI dira lesquels le registre ferme vraiment.

## La question : la contre-épreuve, oui, maintenant

Un test qui retire `FERMER` (par `monkeypatch`) et vérifie que l'enregistrement repart alors sur la
connexion de la recherche. Ainsi, le test prouve qu'il détecte le défaut. **Ajoute-le avant le push**,
dans un petit commit, pour que la série de cinq runs porte sur le code final.

## Les refus du garde-fou

Deux refus, signalés et non relancés : c'est la bonne conduite. Le `git stash list` n'avait rien à faire
dans une lecture : relis tes commandes avant de les lancer.

## Ce qui suit

1. Le commit de la contre-épreuve, puis ce fichier commité tel quel avec lui.
2. beko pousse, puis la série : **cinq runs complets verts de suite, chacun en première tentative**. Un run
   rouge remet le compte à zéro, et l'IeC lit sa cause avant tout autre run.
3. Le contrôle de la série par l'IeC ouvre le palier 2.
