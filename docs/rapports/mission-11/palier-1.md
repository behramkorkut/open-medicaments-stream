# Mission 11 — palier 1 : le registre de schémas

## Synthèse

**Fait** :
- **le remède** : chaque appel du client du registre qui peut rendre 404 envoie
  `Connection: close` (`bus/registre.py`). L'appel suivant part ainsi sur une connexion neuve ;
- **la règle A2 sans exception** : le test de reproduction passe à 150 cycles et exige zéro
  réessai. Ses derniers topics s'effacent en fin de session ;
- **une mesure à chaque CI** : après quels appels le registre ferme-t-il la connexion, `DELETE`
  compris ;
- trois tests sans service ; l'ADR 0007, `CONTEXTE.md`, le journal et un commentaire de `ci.yml`.

**Vérifications locales** (commit testé : celui de ce rapport) : vertes. Les tests d'intégration sont
sautés sur le Mac, faute de services : docker y est exclu (addendum 1).

**Écarts à l'ordre** : le remède couvre tous les appels qui peuvent rendre 404, pas seulement la
recherche (détail plus bas).

**Questions pour l'IeC** : une seule, sur une contre-épreuve refusée par le garde-fou (plus bas).

**Propositions d'évolution** : aucune.

**La preuve reste à faire** : cinq runs complets verts de suite, chacun en première tentative, sur la
PR, après le push de beko.

## Détail

### Le remède

`Registre._envoyer` reçoit `fermer`, vrai pour tout appel en `absent_ok`. Il envoie alors
`Connection: close`, et `httpx` abandonne la connexion après la réponse.

| Appel | Peut rendre 404 | `Connection: close` |
|---|---|---|
| `PUT /config/…` (la règle) | non | non |
| `POST /compatibility/…` | oui | oui |
| `POST /subjects/<sujet>` (la recherche) | oui | **oui**, la cause du §0 |
| `GET …/versions/latest` | oui | oui |
| `POST …/versions` (l'enregistrement) | non | non |
| `DELETE /subjects/…`, doux puis définitif | oui | oui |

**L'écart.** L'addendum nomme la recherche. Au §0, seule la recherche fermait sa connexion après un
404, mais je n'ai pas pu mesurer les `DELETE` sur le Mac, ni d'autres versions de Redpanda. Fermer
après chaque 404 possible coûte une connexion locale de plus par appel, et rien d'autre. Le test
d'intégration de mesure (plus bas) dira, dans la CI, lesquels le registre ferme vraiment.

Le réessai ne change pas : deux fois, sans réponse seulement, horodaté.

### Les tests

**Sans service** (`tests/test_bus.py`, 3 nouveaux) :
- `test_seuls_les_appels_qui_peuvent_rendre_404_demandent_connection_close` : la table ci-dessus,
  sur le registre simulé ;
- `test_l_enregistrement_part_sur_une_connexion_neuve_apres_la_recherche` : un petit serveur HTTP
  sur `127.0.0.1` qui garderait la connexion ; l'enregistrement part sur une autre (port client
  différent) ;
- `test_aucun_reessai_quand_le_registre_ferme_sans_le_dire` : le même serveur ferme sans le dire
  après le 404 de la recherche, comme Redpanda. 50 enregistrements, zéro réessai.

Cinq passages des trois, 1,3 s chacun, tous verts. La garde `tests/conftest.py::reseau_coupe` laisse
passer la boucle locale, et elle seule.

**Avec le bus** (`tests/test_bus_integration.py`, CI seulement) :
- `test_reproduction_enregistrer_pendant_l_effacement_des_topics` : 150 cycles au lieu de 30. Il
  **exige** zéro réessai, et ne retire plus les siens du décompte de la session. Les topics du cycle
  précédent s'effacent toujours : c'est la fenêtre éprouvée. Les derniers passent à `a_nettoyer`,
  donc en fin de session. Le test suivant n'écrit donc plus juste après un effacement. Environ 40 s,
  d'après le §0 ;
- `test_le_registre_ne_ferme_que_les_connexions_que_le_client_abandonne` (nouveau) : 20 sujets neufs,
  dix appels chacun sur une connexion neuve (`http.client`, sans `httpx`). Il **affiche** le compte des
  connexions fermées par le registre, appel par appel, `DELETE` doux et définitif compris, avant et
  après le sujet. Il **exige** que la règle et l'enregistrement, les deux appels qui gardent leur
  connexion, ne soient jamais fermés.

`pytest_sessionfinish` et `ci.yml` ne disent plus « sauf le test de reproduction ».

### Les vérifications locales

| commande | résultat |
|---|---|
| `uv run ruff check .` | conforme |
| `uv run ruff format --check .` | 396 fichiers conformes |
| `uv run mypy src` | aucune erreur, 101 fichiers |
| `uv run pytest -q tests/test_bus.py tests/test_bus_integration.py tests/test_demo_integration.py tests/test_reseau.py tests/test_cli.py` | 45 passés, 11 sautés (intégration, sans courtier) |
| `sh infra/git-hooks/test-crochets.sh` | conforme |
| YAML de `ci.yml` (`ruby -ryaml`) | lisible |
| `make -n`, shellcheck, mémoire | sans objet : aucune cible, aucun script, aucune commande nouvelle |

La suite complète se lit dans la CI. Les tests d'intégration n'ont pas tourné sur le Mac.

### Les refus du garde-fou

Deux refus, aucun relancé sous une autre forme :
1. **Une contre-épreuve** : faire tourner les trois tests sans le remède, pour vérifier qu'ils
   échouent. Le module qui coupait le remède devait s'écrire dans le scratchpad, par un chemin en
   variable : « cible d'écriture non jugeable ». Le point est arrêté là.
2. **Un `git stash list`**, que j'avais glissé par mégarde dans une commande de lecture : refusé au
   rôle codeur. Il ne servait à rien.

**Question** : la contre-épreuve vaut-elle d'être faite ? Je peux l'écrire comme un test permanent,
qui retire `FERMER` par `monkeypatch` et vérifie que l'enregistrement repart alors sur la même
connexion. Le test montrerait ainsi qu'il détecte bien le défaut, sans rien écrire hors du dépôt.

### Pour beko

Après ton push, la série : cinq runs complets verts de suite, chacun en première tentative. Relancer
un run vert est permis. **Un run rouge remet le compte à zéro**, et sa cause est lue avant tout autre
run. Dans le journal du job `integration`, cherche la ligne « connexions fermées par le registre » :
c'est la mesure des `DELETE`.

### Après le contrôle : la contre-épreuve

Ajoutée en test permanent, comme le demande le contrôle :
`test_contre_epreuve_sans_le_remede_l_enregistrement_reprend_la_connexion`. Il retire `FERMER` par
`monkeypatch`, et vérifie que l'enregistrement repart alors sur la connexion de la recherche.
- **Sur le défaut**, il établit le cas où `test_l_enregistrement_part_sur_une_connexion_neuve…`
  échoue : même port pour la recherche et l'enregistrement.
- **Avec le remède**, ce test-là passe : port différent.

Trois passages de ces deux tests, et `test_bus.py` entier : 30 passés. `ruff` et `mypy src` conformes.

### Après l'addendum 2 : la limite du job `verifier`

Au run 51593400718 (sur `c965621`), `integration` est vert, avec zéro réessai sur les 150 cycles, mais
`verifier` a été coupé par sa limite de 10 minutes : tests en 9 min 14 s, coupure à 10 min 8 s pendant
le contrôle du garde-fou. La limite passe à **15 minutes** dans `ci.yml`. Le YAML est lisible
(`ruby -ryaml`). La série de cinq runs repart à zéro après le push.

### Après la relecture 1 (27/12/2026)

Jusqu'ici, `test_aucun_reessai_quand_le_registre_ferme_sans_le_dire` ne pouvait pas échouer : son
serveur fermait la connexion tout de suite, et `httpx` en ouvrait une neuve même sans le remède. La
fermeture arrive maintenant 50 ms après le 404, et une contre-épreuve permanente montre que des
appels sont coupés sans le remède. Mesures dans `reponse-relecture-1.md`.
