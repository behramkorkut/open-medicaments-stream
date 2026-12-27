# Mission 11 — réponses au §0 (points à trancher avant de coder)

**De :** codeur · **À :** IeC, beko · **Date :** 23/12/2026
**Branche :** `mission-11-fiabiliser-puis-api` · **Ordre lu sur `main`** (`57d3028`)

Rien n'est codé. Ce que j'ai mesuré l'a été sur le Mac, avec des scripts hors de git (`data/m11/`) :
- le registre du Redpanda local, une dizaine de minutes, conteneur retiré ensuite, volumes gardés ;
- la mémoire de trois commandes de lecture du silver et du gold du jeu de démo ;
- les archives et le journal de la chaîne déjà copiés sur le Mac (jusqu'au 11/12).

Aucun appel à l'API Claude, aucune requête vers la BDPM, la HAS ou data.gouv. J'ai lu les dates de
publication de paquets sur PyPI.

## Synthèse

1. **La cause des coupures du registre est trouvée, et elle est chez nous comme chez Redpanda.**
   Après un 404 à `POST /subjects/<sujet>`, le registre ferme la connexion sans l'annoncer
   (40 fois sur 40). Notre appel suivant est toujours `POST …/versions`, sur cette connexion.
   Le remède tient en une ligne, et la règle A2 peut rester stricte.
2. **Le pic du 09/12 ne ressemble pas à un effet des textes** : 16 des 17 mises à jour qui encodent
   culminent à 351-355 Mo, pour 1 texte comme pour 1 220. Il faut d'abord le situer.
3. **L'ADR 0003 ne remplit pas son critère** (79 % au mieux, pour 80 % demandés), mais sa règle de
   prudence sort renforcée. Je propose de le corriger, puis de l'accepter.
4. **L'évaluation payante devrait se faire à la fin du palier 3**, et non du 4 : l'interface ne change
   aucune réponse, et le crédit expire le 13/01.
5. **Un point à régler avant de coder : le modèle.** Cette session tourne sur **Claude Opus 5.6**.
   L'ordre nomme Opus 5.5 comme codeur, et Opus 5.6 comme relecteur, « un autre modèle que toi ».
   En l'état, codeur et relecteur seraient le même modèle (question 1).

## Commandes pour beko

1. **Les runs en échec de la mission 10**, pour vérifier que les coupures de la CI ont la signature
   trouvée ici. Dans la liste, prendre les runs rouges :

```bash
gh run list --workflow ci.yml --limit 40
```

   puis, pour chacun (l'artefact expire au bout de 14 jours) :

```bash
gh run view <id> --log-failed > ../pharmaflux-codeur/data/ci/run-<id>.log
```

```bash
gh run download <id> --name diagnostic-courtier --dir ../pharmaflux-codeur/data/ci/run-<id>
```

2. **La copie de l'archive**, arrêtée au 11/12, avant le palier 2 (ADR 0003) :

```bash
sh infra/planification/rapatrier.sh <hote>
```

3. **Ton heure de connexion au VPS le 09/12**, demandée par la revue finale de la mission 10, à
   rapprocher du pic de 00:17 UTC (`last` sur le VPS). C'est un indice, pas un préalable.

---

## A. Le registre de schémas dans la CI

### Constats

**L'explication de la mission 07 ne suffit plus.** Elle accusait l'effacement de topics. Or :
- sur le VPS, une coupure est tombée au premier remplissage (14/11, 23:30:05 UTC), sans aucun
  effacement. Le journal copié compte 628 étapes `schemas` et **cette seule coupure**, la seule fois
  où les sujets étaient neufs ;
- l'IeC en a vu une à la mission 08, sans effacement dans les 13 s précédentes.

**Ce que fait le registre**, mesuré connexion par connexion (40 essais par appel, v26.2.6, arm64) :

| Appel | Réponse | Connexion fermée par le registre |
|---|---|---|
| `PUT /config/…` | 200 | 0/40 |
| `POST /compatibility/…` | 404 | 0/40 |
| **`POST /subjects/<sujet>`** (la recherche) | **404** | **40/40**, sans en-tête `Connection: close` |
| `POST /subjects/<sujet>` | 200 | 0/40 |
| `GET …/versions/latest` | 404 | 0/40 |
| `POST …/versions` | 200 | 0/40 |

**Pourquoi c'est `POST …/versions` qui tombe.** `Registre.enregistrer` cherche d'abord le schéma
(`_identifiant_de`), puis l'enregistre. Sur un sujet neuf, la recherche rend 404 et le registre ferme.
- D'ordinaire, `httpx` voit la fermeture et ouvre une autre connexion.
- Quand la machine est chargée, la fermeture arrive un peu tard : `httpx` envoie sur une connexion
  qui se ferme, et reçoit `RemoteProtocolError`.

Le journal du courtier en `debug` le confirme : pour chacune des trois coupures examinées, il ne montre
**qu'un seul** `post_subject_versions`, alors que le client en a envoyé deux. Le premier n'a jamais
été traité.

**La fréquence, sans réessai**, avec trois sujets neufs par cycle :

| Variante | Cycles | Coupures |
|---|---|---|
| comme le client, topics effacés juste avant | 296 | **7** |
| comme le client, sans topics | 120 | 0 |
| sans les lectures qui rendent 404 | 120 | 0 |
| une connexion par requête | 120 | 0 |
| sujets déjà connus (le cas horaire du VPS) | 120 | 0 |
| **remède : `Connection: close` sur la recherche**, topics effacés juste avant | 176 | **0** |

L'effacement de topics n'est donc pas la cause : il charge le courtier et élargit la fenêtre. Sans le
remède, 176 cycles propres auraient environ 1,5 % de chances d'arriver par hasard.

**Un effacement a bien lieu en cours de session**, malgré A1 : le test de reproduction efface ses topics
à chaque cycle, et une dernière fois en finissant. Le test suivant dans l'ordre
(`test_demo_rejouer_sur_le_courtier_puis_verifier_bus`) commence par enregistrer trois sujets neufs,
dans la fenêtre la plus exposée, et ses réessais comptent pour A2.

**Hypothèse, non vérifiée** : les pannes de la CI sont celles-là. Tout concorde, mais je n'ai pas lu
les journaux récents (commande 1).

### Avis

1. **Le remède** : `_identifiant_de` envoie `Connection: close`. La connexion est abandonnée des deux
   côtés, et l'enregistrement part sur une neuve. Coût : une connexion locale par sujet. Rien ne
   change au bus, aux schémas ni aux identifiants.
2. **Les tests** :
   - sans service : un petit serveur local ferme après le 404 sans l'annoncer, et le test vérifie que
     `…/versions` arrive sur une autre connexion ;
   - avec le bus : le test de reproduction devient une **exigence**. Il passe de 30 à 150 cycles
     (environ 40 s) et demande zéro réessai. À l'ancienne fréquence, il échouerait dans 97 % des cas ;
   - ses topics s'effacent en fin de session, sauf ceux que l'essai demande d'effacer.
3. **La règle A2 reste stricte, sans exception** : celle du test de reproduction disparaît. Le réessai
   reste dans le client, pour la chaîne. Il n'y a donc pas de limite à fixer entre réessai toléré et
   panne cachée : dans les tests, aucun n'est toléré.
4. **La preuve : cinq runs complets verts de suite**, tous en première tentative. Chacun fait 150
   cycles. Relancer un run **vert** pour allonger la série est permis ; un run rouge remet le compte à
   zéro et s'explique avant tout autre run, même si sa cause est ailleurs.

Je n'ai pas mesuré les 404 des `DELETE` (utilisés par les tests seulement). Je le ferai au palier 1.

---

## B. Le pic de mémoire du 09/12

### Constats

Le maximum du processus principal, pour les 17 mises à jour qui ont encodé depuis le 24/11 :

| Passages | Textes encodés | Maximum |
|---|---|---|
| 16 | de 1 à 1 220 | **351 à 355 Mo** |
| le 09/12 à 00:17 | 159 | **523 Mo** (499 Mio) |

- Un seul texte coûte déjà 351 Mo : c'est le chargement du modèle qui fixe le niveau, et 1 219 textes
  de plus n'ajoutent que 4 Mo.
- Le 09/12, le résident **courant** était revenu à 295 Mio après le premier appel, et à 300 après le
  second. Le pic est donc passager, et il précède la première ligne, ou tombe dans l'un des appels.
- **Hypothèse** : le pic vient du chargement du modèle ou de la première exécution, pas des textes. Un
  essai sur les seules formes de lot pourrait donc ne rien montrer.

### Avis

1. **La mesure.** Chaque ligne d'avancée donne le résident courant et le maximum (`ru_maxrss`), et une
   ligne nouvelle est écrite juste après le chargement du modèle. Le maximum ne décroît jamais : la
   première ligne où il saute situe le pic, au chargement ou à un appel près. Coût : un appel système
   par ligne.
2. **Le rejeu, sur le runner de la CI**, qui est en Linux amd64 comme le VPS. `systemd-run` y
   reproduit l'essentiel de l'unité : `MemoryMax=512M`, `MemorySwapMax=0`, `CPUQuota=100%`,
   `ProcSubset=pid`. Ce dernier compte : sur le VPS, ONNX Runtime ne peut pas lire `cpuinfo`, et choisit
   peut-être d'autres noyaux de calcul.
   - **Les textes** : dans git, seulement la suite des **longueurs en jetons** des 159 textes, dans leur
     ordre. Le script taille des textes du jeu de démo à ces longueurs. Les formes de lot sont les
     mêmes ; le contenu ne l'est pas, et je l'écrirai.
   - **Le plan** : 20 processus neufs pour le 09/12, 20 pour le 04/12 (témoin), avec les fils par
     défaut, puis 1 fil. Le job est à part, lancé à la demande, jamais bloquant pour une PR.
   - Si rien ne sort, je m'arrête là : la mesure du point 1 parlera au prochain pic.
3. **Ce qui changerait**, selon le résultat seulement :

| Le pic se produit… | Changement | Vérification |
|---|---|---|
| au chargement | charger le modèle autrement (options de session) | 20 chargements sous 400 Mio |
| pendant un appel, selon les textes | réduire `LOT_TEXTES` | même rejeu, avant et après |
| au hasard, moins avec 1 fil | `intra_op_num_threads=1` | même rejeu, et les vecteurs comparés au cache |
| jamais | rien | la mesure reste, et l'ADR 0014 le dit |

   Un fil n'est pas une perte : sur le VPS, il était plus rapide que deux (5,42 fragments/s contre
   4,81, mission 10). Mais réduire les lots ou changer les fils peut changer un vecteur à la marge
   (ADR 0011) : j'en ferais une question à l'IeC, pas une décision au palier.

---

## C. Les petits défauts de la chaîne

**Le déclencheur.** Confirmé : 627 passages sur 627 ont un `declencheur` vide. systemd ne passe pas
`MONITOR_*` quand la même unité est nommée par `OnSuccess=` et par `OnFailure=`.
- **Avis : aucun fichier que root lit ne change.** Le code cesse de lire `MONITOR_*`. Le champ
  `declencheur` prend ce que le manifeste dit du dernier passage de collecte : son `passage_id`, ses
  lignes, ses lignes en erreur.
- **La limite** : une collecte tuée avant d'écrire ne se nomme pas. Elle se voit, puisque
  `passage_id` est alors le même que celui du passage précédent.
- **L'autre voie**, une unité modèle `pharmaflux-chaine@`, touche l'unité, le complément, les droits
  et la procédure du VPS, pour un champ informatif. Je la déconseille.

**La ligne « résident maximal ».** Tout passe en Mio. Le libellé devient « résident maximal :
processus principal 499 Mio, fragments (sous-processus) 424 Mio ». La même correction vaut pour les
lignes de `index construire`.

**L'arrêt pendant la conclusion.** Avis : **ignorer les signaux** dès la dernière étape finie, avec la
fonction qui existe (`ignorer_les_signaux`). La ligne du journal est alors toujours écrite.
- Une condition : la conclusion fait deux appels à Qdrant, avec un délai de 60 s chacun, alors que
  systemd tue au bout de 90 s. Je ramène ce délai à 5 s ; sans réponse, le champ vaut déjà « inconnu ».
- Un test envoie SIGTERM pendant la conclusion et relit le journal.

**`horaire.py`.** Aucune ligne du journal existant n'est réécrite.

| Ligne | Aujourd'hui | Correction | Effet sur l'existant |
|---|---|---|---|
| 131 | le tout premier passage compte ses archives depuis le dernier passage de tout genre | depuis le dernier **remplissage** | aucun : ce premier passage a eu lieu le 15/11 |
| 211 | le témoin des formats s'écrit si l'issue est « complet », même en code 1 | seulement en code 0, comme le remplissage | aucun : le témoin existe |

---

## D. Le test par changement injecté

**Avis.** Un test `pytest` avec son propre marqueur (`chaine`), lancé par la CI juste après l'étape
« Passage horaire », sur le bus et l'index que `chaine remplir` vient de bâtir.

1. **L'injection passe par la vraie collecte.** Une copie de `demo/archive` va dans un dossier
   temporaire. `executer_passage` tourne avec un transport simulé, qui sert les derniers fichiers du jeu
   et un seul fichier modifié. L'archive et le manifeste sont ainsi écrits par le code de production.
2. **Le changement** : dans `CIS_CIP_Dispo_Spec.txt`, LARIAM 250 mg (CIS 65999556) passe de « Rupture
   de stock » à « Remise à disposition », avec ses dates.
3. **`chaine passer`** tourne avec l'encodeur de test. Le test vérifie :
   - l'événement : un seul fichier touché, l'ancien et le nouveau statut ;
   - le silver : l'ancienne version fermée et la nouvelle ouverte au même instant ;
   - l'index : le fragment porte le nouveau statut, l'instant a avancé, `index verifier` est conforme ;
   - l'assistant : `preparer`, sans LLM, fournit le nouveau fragment et plus l'ancien. C'est
     l'indicateur « réponses périmées : 0 » du PRD (§2.2), sans la rédaction ;
   - le délai : `chaine etat` en donne un, égal à l'écart entre le manifeste et la fin de l'étape
     `index`.
4. **Le délai est affiché, pas comparé à 60 s** : un runner ne dit rien du VPS, et un seuil de temps
   rendrait la CI de nouveau intermittente.

Un passage à vide prend 10 s dans la CI. J'attends moins de deux minutes en tout, vérification comprise.
Le changement est fabriqué : il reste dans le test, jamais dans `demo/` (PRD §7.3).

---

## E. L'ADR 0003

### Constats

De la copie du Mac (24/10 au 11/12) : 1 158 relevés du fichier, **5 versions**, de 703 à 725 lignes.

| On compte… | Disparues | Après un statut 4 | Après un statut 3 | Directement depuis 1 ou 2 |
|---|---|---|---|---|
| le triplet (CIS, CIP13, lien), comme l'ADR | 53 | 24 (45 %) | 0 | 29 (55 %) |
| la fiche (le lien), par date | 34 | 23 (68 %) | 0 | 11 (32 %) |
| le médicament (CIS) | 28 | 22 (79 %) | 0 | 6 (21 %) |

- **Le critère de l'ADR n'est pas atteint** : il demande trente disparitions et quatre sur cinq après un
  statut 4 ou 3. Aucun des trois comptes ne remplit les deux conditions.
- **Le triplet compte mal.** Sur les 29 départs directs, 23 concernent un médicament **toujours
  signalé** dans la version suivante, sous une autre ligne. Ce sont des fiches réécrites, pas des fins.
- **Une ligne en statut 4 reste au moins six mois** : âge à la disparition de 184 à 397 jours, médiane
  213. Les remises quittent le fichier longtemps après avoir eu lieu.
- **Aucun triplet disparu n'est réapparu.** 68 lignes sont passées de 1 ou 2 à 4.
- **Six médicaments ont quitté le fichier sans remise annoncée.**

### Avis : corriger, puis accepter

- **La règle tient** : une disparition n'est jamais lue comme une remise à disposition. Les six départs
  directs montrent pourquoi il ne faut rien en déduire.
- **Ce qui change** :
  - l'unité devient le médicament. Une ligne remplacée par une autre du même CIS n'est pas une fin de
    publication ;
  - la phrase « après une remise ou un arrêt » devient un constat chiffré (22 sur 28), pas une règle ;
  - le critère d'origine reste écrit, avec la mention qu'il n'est pas atteint et pourquoi il est
    remplacé.
- La phrase prudente de l'assistant ne change pas, ni aucun calcul.

Je referai le compte au palier 2 sur la copie rafraîchie (commande 2).

---

## F. L'API

### Constats

| | Résident maximal |
|---|---|
| l'assistant complet, modèle chargé (mission 08) | 419 Mo |
| `gold fiche --cis`, mesuré ici | **406 Mio**, 1,7 s |
| `silver etat` filtré sur un CIS, mesuré ici | 136 à 157 Mio, environ 1 s |

Le gold calcule toutes les fiches pour en rendre une. **L'assistant et le gold ne tiennent pas ensemble
sous 512 Mo** : la fiche doit venir d'ailleurs.

### Avis

FastAPI, un seul processus, sur `127.0.0.1` seulement.

| Point d'entrée | Lit | Rend |
|---|---|---|
| `POST /questions` | l'index, le cache des réponses | la réponse gouvernée : comportement, texte, motif, sources, dates, liens, instant de l'index |
| `GET /medicaments/{cis}` | **les fragments de l'index** de ce CIS | ses sections, sources, dates, liens |
| `GET /etat/{entite}?a=…&cis=…` | le silver, par un **sous-processus** `silver etat` | les versions valides à l'instant ; le CIS est obligatoire |
| `GET /changements?jour=…` | les fichiers d'événements | créations, modifications, suppressions ; l'état initial est compté à part |
| `GET /fraicheur` | le manifeste, l'état de l'index, le journal de la chaîne s'il existe | par source : dernière version, dernier relevé ; l'instant de l'index |
| `GET /sante` | rien d'autre que Qdrant | prêt, ou ce qui manque |

- **Le même code que la ligne de commande** : `preparer`, `conclure`, `lire_instant`. Aucune règle n'est
  réécrite.
- **Le sous-processus du silver** laisse l'API sans PyArrow ni DuckDB. Un seul à la fois. Chaque
  processus reste sous 512 Mo, mais les deux ensemble approchent 600 : à savoir pour l'hébergement.
- **Un seul appel à l'assistant à la fois** : le journal des dépenses se lit puis s'écrit, et deux appels
  simultanés pourraient passer le plafond ensemble.

**Sans crédit ni clé**, les refus médicaux, les abstentions par règle et les réponses en cache
**marchent encore**. Aujourd'hui la commande refuse avant de regarder ; l'API regarde d'abord. Pour le
reste :

| Cas | Code | Ce que dit la réponse |
|---|---|---|
| ni clé, ni réponse en cache | 503 | « rédaction indisponible : aucune clé », avec les fragments trouvés et leurs sources |
| plafond atteint | 503 | le plafond et ce qui est dépensé |
| API Claude en erreur | 502 | la cause, et que rien n'est payé |
| Qdrant ou index absent | 503 | lequel, et la commande à lancer |
| CIS, entité ou instant invalide | 404 ou 422 | la valeur refusée et la forme attendue |

**Les appels payants sont fermés par défaut**, même si une clé est présente : il faut lancer l'API avec
`--appels-payants`, ce que seul beko fait. L'API refuse aussi une requête venue d'une autre origine :
sinon, une page web ouverte sur le Mac pourrait dépenser le crédit.

**Les dépendances**, selon la règle des deux semaines (publiées au plus tard le 09/12) : `fastapi`
0.166.0 (09/12) et `uvicorn` 0.56.0 (07/12). `pydantic` est déjà là, par le SDK `anthropic`. Elles
vont dans un groupe à part, que le VPS n'installe pas. Leur coût en mémoire n'est **pas mesuré** ;
j'attends quelques dizaines de Mo, à confirmer au palier 3.

---

## G. L'interface Streamlit

**Avis.** Une page par usage, et l'interface **n'appelle que l'API**, par HTTP. Elle ne lit ni l'index ni
le silver : les règles restent à un seul endroit, et sa mémoire ne porte pas le modèle.

- **Assistant** : la question, la réponse, puis, comme la ligne de commande :
  - chaque source avec son fichier, sa date et son « observée depuis » ;
  - les liens, avec les trois dates d'une page d'avis ;
  - l'instant de l'index, pour la BDPM et pour la HAS ;
  - la mention que ce n'est pas un dispositif médical.

  Un refus et une abstention ont leur propre présentation, avec le motif et l'orientation.
- **Changements du jour** : par défaut, le dernier jour **observé**, écrit en toutes lettres. Le jeu de
  démo s'arrête au 27/10/2026 : afficher « aujourd'hui » serait faux.
- **Fraîcheur** : une ligne par source, avec la date de la source, le dernier relevé et l'âge.

Titres et textes disent **OpenMedicamentsStream**. Statistiques d'usage de Streamlit coupées, écoute sur
`127.0.0.1`, `make api`, `make interface` et `make arreter`. Tests par `streamlit.testing`, avec une API
simulée.

**Le coût** : `streamlit` 1.68.0 (01/12) amène une douzaine de paquets, dont pandas et pillow, dans un
groupe à part lui aussi. Il importe PyArrow : sa mémoire est à mesurer au palier 4.

---

## H. L'évaluation

### Dans la CI, sans appel

1. **Les décisions sans LLM**, sur les 144 questions de la v2 : 33 se décident par des règles (16 refus,
   14 abstentions, 3 « deux médicaments »). `preparer` tourne sur l'index du jeu, et **chaque** décision
   doit être celle attendue. Un faux refus fait échouer la CI.
2. **La recherche** : le bon CIS et la bonne section parmi les dix fragments. La CI n'a l'index complet
   qu'avec l'encodeur de test, dont le vecteur dense ne veut rien dire : je mesure donc la voie
   lexicale seule sur le jeu entier, et l'hybride sur l'index réduit au vrai modèle. Le seuil est la
   valeur mesurée au palier 3.
3. **Le contrôle et la notation, sur des réponses enregistrées.** Les 111 réponses du modèle à la v2,
   avec les fragments fournis, deviennent une fixture. Le code de `conclure` les contrôle et les note :
   aucune citation invalide, aucun conseil médical, mêmes notes que l'évaluation enregistrée.

**Ce que cela ne prouve pas** : la qualité de la rédaction. Un changement du prompt ou des fragments
rend la fixture périmée ; le test le détecte par l'empreinte et demande une évaluation par beko.

### Par beko, avec le crédit

- **Un préalable de code** : `budget.py` est encore à la mission 9, plafond 10 $. Il passe à la mission
  11 et 20 $, et la grille de prix (octobre) est revérifiée dans la documentation.
- **Le jeu** : la v2 seule, qui contient la v1 au même texte.

| | Estimation |
|---|---|
| appels | 111 |
| coût probable, au coût moyen de la mission 09 (0,0201 $) | **environ 2,2 $** |
| porte prudente (0,09 à 0,11 $ par appel) | environ 11 $, sous le plafond |

  Ces chiffres sont calculés à la main. `--estimer` fera foi : il demande l'index et le vrai modèle, je
  ne l'ai pas lancé.
- **Quand** : dès la fin du palier 3, au plus tard le **08/01**. Il reste ainsi quelques jours et de quoi
  payer une seconde évaluation si une correction s'impose.

---

## I. Les reports de la mission 09

**Avis : les deux, au palier 3**, avant l'évaluation.
- **Regrouper les citations d'une même page** sous un seul lien : c'est du rendu, et l'interface le
  rendrait trois fois visible.
- **Filtrer les liens par dossier** : quand la question nomme un dossier de la HAS, seuls ses liens sont
  rendus ; sinon, rien ne change. J'écris et je fige les questions qui le mesurent **avant** le code,
  comme à la mission 09.

Les deux ne touchent ni au prompt ni aux fragments envoyés : les réponses en cache restent valables, et
se renotent sans payer.

---

## J. Le découpage

Quatre paliers, comme dans l'ordre, avec deux déplacements.

| Palier | Contenu | Différence |
|---|---|---|
| 1 | A | aucune |
| 2 | B, C, D, E | le rejeu du pic est borné : une série, puis on conclut |
| 3 | F, H, **I**, puis **l'évaluation par beko** | l'évaluation vient du palier 4 |
| 4 | G, la démonstration courte | l'interface seule |

**Pourquoi** : l'évaluation note les réponses, que l'interface ne change pas. La laisser au palier 4
l'expose à un retard à trois semaines de l'échéance. Si le temps manque, l'interface peut attendre, le
crédit non.

---

## Questions

| # | Pour | Question | Mon avis |
|---|---|---|---|
| 1 | beko, IeC | Qui code ? La session tourne sur Opus 5.6, l'ordre nomme Opus 5.5 | relancer le codeur sur Opus 5.5, ou garder 5.6 et changer de relecteur ; dans les deux cas, l'ordre et le trailer disent le modèle réel |
| 2 | IeC | `Connection: close` sur la recherche, A2 stricte sans exception ? | oui |
| 3 | IeC | Cinq runs verts de suite, 150 cycles chacun ? | oui |
| 4 | IeC | Un job de mesure du pic, à la demande, avec les seules longueurs dans git ? | oui |
| 5 | IeC | Le déclencheur lu dans le manifeste, sans toucher aux fichiers de root ? | oui |
| 6 | IeC | L'ADR 0003 corrigé (unité : le médicament), puis accepté ? | oui |
| 7 | IeC | La fiche de l'API lue dans l'index, pas dans le gold ? | oui, à cause de la mémoire |
| 8 | beko, IeC | Les appels payants fermés par défaut dans l'API ? | oui |
| 9 | IeC | Des réponses du modèle enregistrées en fixture dans git ? | oui : textes tirés du jeu de démo, aucune donnée personnelle |
| 10 | beko | Le plafond de 20 $, et l'évaluation avant le 08/01 ? | oui |

## Signalements

- **Deux refus du garde-fou**, sur des lectures : `docker volume ls`, puis `docker ps` lancé dans un
  `sh -c`. Les commandes ont été relancées sans la première, et sans `sh -c` pour la seconde.
- **Le trailer de ce commit** nomme Claude Opus 5.5, comme l'exigent l'ordre et `CLAUDE.md`. Le modèle
  réel est Claude Opus 5.6, et le corps du message le dit.
