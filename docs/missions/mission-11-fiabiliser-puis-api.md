# Mission 11 — Fiabiliser la CI et la chaîne, puis l'API et l'interface

**À :** Claude Opus 5.5 (codeur, session neuve, effort medium) · **De :** ingénieur en chef (IeC)
**Réf. :** PRD v1.2 §2.2, §4 (Lot 3), §6.8, §6.10, §7.1, §7.5, §9 · ADR 0003, 0007, 0011, 0012 et
0014 · `docs/rapports/mission-10/pr.md` · `docs/relectures/mission-10/controle-iec-final.md` ·
`CLAUDE.md` · `docs/agents/processus.md`
**Statut :** ordre rédigé le 22/12/2026 — §0 rendu (`7200725`), tranché par l'addendum 1
(24/12/2026, en fin d'ordre), qui déplace l'évaluation payante au palier 3 ; addendum 2 (24/12) :
la mission s'arrête après le palier 2, l'API et le MCP vont à la mission 12 ;
addendum 3 (26/12) : le codeur passe à Claude Opus 5.6, le relecteur à Claude Opus 5.5

**Branche :** `mission-11-fiabiliser-puis-api`, dans `pharmaflux-codeur/` (préparée par beko avec
`preparer-mission.sh`). Quatre paliers, chacun committé en local et contrôlé par l'IeC ; **aucun
push** de ta part.

Tu n'as pas codé les missions précédentes dans cette session. Lis, dans l'ordre :
1. `CLAUDE.md` et `docs/agents/processus.md` ;
2. le PRD v1.2 : §4 (Lot 3), §6.8, §6.10, §7.1, §7.5 et §9 ;
3. les ADR 0007 (le bus), 0011 (l'index), 0012 (l'assistant) et 0014 (la chaîne sur le VPS) ;
4. `docs/rapports/mission-10/pr.md`, `docs/rapports/mission-10/pic-index-09-12.md` et
   `docs/relectures/mission-10/controle-iec-final.md` ;
5. cet ordre.

Tes commits portent les trailers `Commis-par: codeur` et
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Le relecteur sera Claude Opus 5.6 (`claude-opus-5-6`), un autre modèle que toi.
Pas d'ultracode, sauf si l'IeC le demande pour une tâche précise.

## Constat

- **La chaîne tourne seule sur le VPS-1 depuis le 15/11/2026**, de la collecte à l'index. La version
  de `main` y est en service depuis le 12/12 : 255 passages et 11 vérifications sans incident en dix
  jours. La mission 10 est close, et **ton compte sur le VPS est fermé**.
- **Le projet a un nom public** depuis le 22/12 : **OpenMedicamentsStream**. Le nom de code reste
  `pharmaflux` (paquet, commande, services, comptes, topics). Un texte destiné à un lecteur emploie le
  nom public ; le code ne change pas de nom.
- **La CI n'est pas fiable.** Le job `integration` échoue souvent sur une coupure du registre de
  schémas pendant les tests (`POST …/versions`, `RemoteProtocolError`, réussi au 2ᵉ essai). La
  règle A2 de la mission 07 refuse tout réessai pendant ces tests. Sur le dernier commit de la mission
  10, il a fallu quatre tentatives. Une CI qu'on relance jusqu'au vert ne prouve plus rien.
- **La mission 10 a laissé des reports** (`pr.md`, « Reporté à la mission 11 ») :
  1. le pic de 499 Mio de l'étape `index` le 09/12, sans cause trouvée ;
  2. le champ `declencheur` du journal, toujours vide ;
  3. la ligne « résident maximal » des commandes `index`, en Mo quand le journal compte en Mio, et
     dont le chiffre « encodage » est le maximum du processus entier ;
  4. un arrêt pendant la conclusion d'un passage perd sa ligne au journal ;
  5. deux détails de `chaine/horaire.py` (l. 131 et 211) ;
  6. le test qui fait traverser toute la chaîne à un changement injecté.
- **L'ADR 0003** (le sens d'une ligne qui disparaît de la disponibilité) devait être revu avant le
  07/12. Il ne l'a pas été. L'archive compte maintenant des semaines de versions de ce fichier.
- **Le Lot 3 n'est pas fini** : l'API, l'interface et l'évaluation de l'assistant dans la CI
  restent à faire (PRD §4, §6.10).
- **beko dispose d'un crédit de 100 $ de l'API Claude jusqu'au 13/01/2027.**

## Ce qui est déjà tranché (pas de §0 là-dessus)

- **L'ordre de la mission** : d'abord la fiabilité (la CI, puis la chaîne), ensuite l'API et
  l'interface. Une API posée sur une CI qui ment ne se contrôle pas.
- **Tu n'as aucun accès au VPS.** Tout se fait sur le Mac et dans la CI. Ce qui change dans le code de
  la chaîne se dépose après la fusion, par beko, selon `infra/vps/README.md`, « Mettre à jour après
  la clôture ». Un fichier que root lit (unité, complément) passe par ta branche, le contrôle de
  l'IeC, puis beko.
- **Rien ne tourne en continu sur le Mac.** Les tests et une démonstration courte (`make up`,
  puis `make down`) sont permis ; aucun service ne reste lancé.
- **Rien ne change au calcul** : ni les événements, ni les contrats, ni le silver, ni le gold, ni le
  format de l'index. Si une correction l'imposait, c'est une question au §0.
- **L'API et l'interface lisent, elles n'écrivent rien** : ni l'archive, ni le dérivé, ni l'index.
  Elles écoutent sur `127.0.0.1` seulement. **Leur hébergement est décidé plus tard** : la mission
  les construit, les teste dans la CI et les montre sur le Mac à la demande.
- **Les appels à l'API Claude** :
  - ils ne partent que du terminal de beko, par les commandes de l'assistant qui comptent chaque appel
    dans le journal local et refusent de dépasser le plafond (PRD §7.5, mission 08) ;
  - **jamais** d'une session d'agent, des tests ou de la CI. La clé ne va ni dans le dépôt, ni dans
    la CI, ni sur le VPS ;
  - **le plafond de la mission est de 20 $**, sur les 100 $ du crédit. beko le confirme dans
    l'addendum ;
  - **toute dépense se fait avant le 13/01/2027**, date d'expiration du crédit.
- **Les mesures de mémoire** : chaque commande nouvelle reste sous **512 Mo** résidents, mesurés.
  L'API et l'interface aussi, pour pouvoir un jour tenir sur le VPS à côté de la chaîne.

## §0 — Points à trancher avant de coder

Réponds dans `docs/rapports/mission-11/points-a-trancher.md` : pour chaque point, tes constats (ce
que tu as lu ou mesuré), ton avis, et ce qui reste une hypothèse. Commite, puis arrête-toi.

**A. Le registre de schémas dans la CI** (priorité).
- La cause : la mission 07 a montré des coupures pendant l'effacement de topics. Est-ce encore le
  cas ? Quels tests effacent des topics pendant la session, alors que la décision A1 voulait un
  nettoyage en fin de session ? Lis les journaux des derniers runs (`gh` est à beko : demande-lui les
  sorties dont tu as besoin).
- Le remède, d'abord sur la cause : supprimer la fenêtre fautive, attendre que le registre soit
  prêt, ou autre chose. Ensuite seulement, si une coupure reste, dis où passe la limite entre un
  réessai qu'on tolère et une nouvelle panne qu'on cacherait.
- La preuve : combien de runs verts de suite, sans relance, te paraissent suffisants ?

**B. Le pic de mémoire du 09/12.**
- Le maximum du résident à chaque ligne d'avancée, à côté du résident courant : comment, et à quel
  coût ?
- Rejouer les deux appels du 09/12 sous Linux, sans le VPS : où (CI, conteneur local, autre),
  avec quels textes ? Les textes de la BDPM ne vont pas dans git hors du jeu de démo.
- Ce qui serait changé selon le résultat (taille des lots de textes, nombre de fils d'ONNX Runtime),
  et comment on le vérifierait.

**C. Les petits défauts de la chaîne** (reports 2 à 5).
- Le déclencheur : la piste est un complément de la collecte qui nomme deux fois la chaîne
  (`OnSuccess=` et `OnFailure=`). Quel correctif, et quel fichier que root lit change ?
- La ligne « résident maximal » : une unité, un libellé juste.
- L'arrêt pendant la conclusion : ignorer les signaux, ou protéger la conclusion ?
- `horaire.py` l. 131 et 211 : la correction, et ce qu'elle change dans le journal existant.

**D. Le test par changement injecté.**
- Sur le jeu de démo, dans la CI : un fichier BDPM modifié entre dans l'archive, un passage de la
  chaîne l'emmène jusqu'à l'index, et le test vérifie l'événement, le silver, le fragment et le délai.
- Sans réseau, et dans le temps de la CI.

**E. L'ADR 0003.**
- Ce que montrent les versions de `CIS_CIP_Dispo_Spec.txt` archivées depuis le 24/10 : combien de
  lignes disparues, après quel statut.
- Ton avis : accepter l'ADR, le corriger, ou le garder « proposé » avec une nouvelle date.

**F. L'API.**
- Les points d'entrée (PRD §6.10) : questions à l'assistant, fiche médicament, état à une date, ce
  qui a changé, fraîcheur. Ce que chacun lit, et ce qu'il rend.
- Le comportement sans crédit ni clé : un refus clair, jamais une erreur obscure.
- Les dépendances nouvelles, épinglées, et leur coût en mémoire.

**G. L'interface Streamlit.**
- L'assistant, le journal des changements du jour, la fraîcheur par source.
- Ce qu'elle montre des sources, des dates et de l'instant de l'index, comme l'assistant le rend.

**H. L'évaluation dans la CI, sans appel à l'API.**
- Ce qui s'évalue sans LLM : la recherche, les refus et les abstentions décidés par des règles, la
  vérification des citations sur des réponses enregistrées, ou autre.
- Ce qui reste réservé à l'évaluation par beko, avec le crédit, avant le 13/01 : les questions, le
  coût estimé (`--estimer`), le plafond.

**I. Les reports de la mission 09.** Le filtre des liens par dossier et le regroupement des
citations : dans cette mission, ou plus tard ?

**J. Le découpage en paliers**, et ce que tu proposes de différent.

## Décisions (sous réserve du §0)

1. **La CI devient fiable avant toute autre chose** : la cause du registre traitée, puis une série de
   runs verts sans relance.
2. **La chaîne garde son calcul.** Seuls changent la mesure, les libellés, la conclusion d'un passage
   et le déclencheur. Le dépôt sur le VPS attend la fusion.
3. **Le test par changement injecté tourne dans la CI** à chaque PR.
4. **L'API et l'interface** lisent ce qui existe, avec les règles de l'assistant (ADR 0012). Elles se
   lancent et s'arrêtent par `make`, et la CI les démarre pour ses tests.
5. **L'évaluation par beko**, avec le crédit, se fait au palier 4, avant le 13/01/2027.

## Paliers

1. **La CI fiable** (A).
   - Le remède du registre, ses tests, et la règle A2 revue si le §0 le justifie.
   - Rapport, commit. **beko pousse**, et la preuve se fait sur les runs de la PR, sans relance.
2. **La chaîne** (B, C, D, E).
   - La mesure du pic, les petits défauts, le test par changement injecté, l'ADR 0003.
   - Les fichiers que root lirait, s'il y en a, prêts pour le contrôle de l'IeC.
   - Rapport, commit.
3. **L'API** (F, H).
   - Les points d'entrée, leurs tests, l'évaluation sans appel dans la CI, les mesures de mémoire.
   - Rapport, commit.
4. **L'interface, puis l'évaluation par beko** (G, H).
   - L'interface, ses tests, la démonstration courte sur le Mac.
   - beko lance l'évaluation avec le crédit, sous le plafond. Tu cites ses résultats et son coût.
   - Rapport, commit.

Après le contrôle du palier 4, la suite est celle du circuit : relecture, `pr.md`, revue finale de
l'IeC, fusion par beko, puis le dépôt de la chaîne sur le VPS par beko.

**La mission est close** quand :
- la CI de la PR est verte **sans relance**, sur une série de runs fixée par l'addendum ;
- le test par changement injecté passe dans la CI ;
- l'API et l'interface répondent sur le jeu de démo, sous 512 Mo chacune ;
- l'évaluation de beko est faite sous le plafond, avant le 13/01/2027, ou l'IeC décide sur pièces ;
- après la fusion, la chaîne tourne sur le VPS avec le nouveau code, vérification conforme.

## Vérifications locales (à chaque palier, consignées dans le rapport)

| Vérification | Commande |
|---|---|
| lint | `uv run ruff check .` et `uv run ruff format --check .` |
| types | `uv run mypy src` |
| tests ciblés | les fichiers touchés, sans services ; la suite complète se lit dans la CI |
| aucune requête réseau dans les tests | la garde de session `tests/conftest.py::reseau_coupe`, citée |
| simulation du `Makefile` | `make -n <cible>` pour chaque cible nouvelle ou modifiée |
| crochets git | `sh infra/git-hooks/test-crochets.sh` |
| shellcheck | si un `.sh` est touché |
| YAML de la CI | si `ci.yml` est touché |
| mémoire | le résident maximal de chaque commande nouvelle, en Mio |

**Le Mac de beko chauffe vite.** Ne lance pas la suite complète ni le vrai modèle sans le dire dans
ton message, avec la durée attendue.

## Hors périmètre

- L'hébergement de l'API et de l'interface, tout port ouvert sur Internet, tout nom de domaine.
- Le changement du nom de code `pharmaflux` dans le code, les services ou les topics.
- Les indicateurs de dépense (Lot 4) et l'observabilité (Lot 5).
- Tout accès au VPS, et tout ce qui touche à Alamel.
- Tout appel à l'API Claude depuis ta session, les tests ou la CI.
- Toute requête vers la HAS, la BDPM ou data.gouv depuis ta session, les tests ou la CI.

## Addendum 1 — le §0 tranché (24/12/2026)

Le §0 (`7200725`) est accepté sur presque tout. Ce qui suit fait foi là où il diffère de l'ordre.

### Le modèle

- **Le codeur est Claude Opus 5.5**, comme l'ordre l'écrit. beko a repassé la session sur ce modèle le
  24/12. Le relecteur reste **Claude Opus 5.6**.
- Le §0 a été écrit par Opus 5.6 ; le trailer de `7200725` dit Opus 5.5. On ne réécrit pas
  l'historique : `pr.md` le dira en une ligne.
- **À partir de maintenant, le trailer nomme le modèle réel de la session.** Si le modèle change en
  cours de mission, tu le signales avant ton commit suivant.

### Les refus du garde-fou

Tu as relancé deux lectures refusées (`docker volume ls`, `docker ps` dans un `sh -c`) sous une autre
forme. **Ce n'est pas permis**, même pour une lecture : un refus se signale, puis tu t'arrêtes sur ce
point et tu demandes. `docker` sur le Mac touche aussi le colima où vivent les conteneurs d'Alamel.

### A. Le registre : accepté (questions 2 et 3)

- **Le remède** : `Connection: close` sur la recherche qui peut rendre 404 (`_identifiant_de`), avec le
  test sans service décrit au §0. Mesure aussi les `DELETE` au palier 1, comme tu l'as prévu.
- **La règle A2 reste stricte, sans exception.** Le test de reproduction devient une exigence :
  150 cycles, zéro réessai. Ses topics s'effacent en fin de session.
- **La preuve : cinq runs complets verts de suite, chacun en première tentative.** Relancer un run vert
  pour allonger la série est permis. **Un run rouge remet le compte à zéro**, et sa cause est lue avant
  tout autre run, même si elle est ailleurs.
- L'IeC a lu les quatre échecs du dernier commit de la mission 10 (11-12/12) : chaque fois, c'est
  `POST …/versions` qui tombe, au 2ᵉ essai réussi. Ça concorde avec ta cause. Les journaux plus anciens
  ne sont pas nécessaires : la série de cinq runs fait la preuve.

### B. Le pic du 09/12 : accepté (question 4)

- La mesure : le maximum (`ru_maxrss`) à chaque ligne d'avancée, et une ligne juste après le chargement
  du modèle.
- Le rejeu : un job de la CI **lancé à la demande, jamais bloquant**, sous `systemd-run` avec les
  limites de l'unité. Seules les longueurs en jetons des 159 textes vont dans git ; les textes viennent
  du jeu de démo. Une série, puis tu conclus.
- **Ce qui changerait le calcul** (taille des lots, nombre de fils) reste une question à l'IeC, avec
  le rejeu avant et après et les vecteurs comparés au cache.

### C. Les petits défauts : acceptés (question 5)

- **Le déclencheur** se lit dans le manifeste. Aucun fichier que root lit ne change.
- La ligne « résident maximal » passe en Mio, avec « processus principal » et « fragments ».
- Les signaux sont ignorés dès la dernière étape finie, et le délai des appels à Qdrant de la conclusion
  passe à 5 s. Un test envoie SIGTERM pendant la conclusion.
- `horaire.py` l. 131 et 211 : comme au §0. Aucune ligne du journal existant n'est réécrite.

### D. Le test par changement injecté : accepté

Comme au §0 : la vraie collecte avec un transport simulé, le changement de LARIAM 250 mg, les cinq
vérifications. **Le délai est affiché, jamais comparé à un seuil.** Le changement reste dans le test,
jamais dans `demo/`.

### E. L'ADR 0003 : corriger, puis accepter (question 6)

L'unité devient le médicament (CIS). Le critère d'origine reste écrit, avec la raison de son
remplacement. Tu refais le compte au palier 2, sur la copie rafraîchie par beko. Rien ne change au
calcul ni à la phrase de l'assistant.

### F et G. L'API et l'interface : acceptées (questions 7 et 8)

- La fiche de `GET /medicaments/{cis}` vient des fragments de l'index, et non du gold.
- **Les appels payants sont fermés par défaut** : seule l'option `--appels-payants`, lancée par beko,
  les ouvre. Une requête venue d'une autre origine est refusée. Un seul appel à l'assistant à la fois.
- `fastapi`, `uvicorn` et `streamlit` vont dans un groupe de dépendances à part, épinglé, que le VPS
  n'installe pas. Leur mémoire est mesurée, l'API et l'interface sous 512 Mo chacune.
- L'interface n'appelle que l'API, et dit **OpenMedicamentsStream**.

### H. L'évaluation : acceptée (question 9)

- **Dans la CI, sans appel** : les 33 décisions par règle, la recherche (voie lexicale sur le jeu, hybride
  sur l'index réduit), et le contrôle des 111 réponses enregistrées en fixture. Une fixture périmée se
  détecte par son empreinte.
- **Par beko** : **plafond de 20 $, confirmé par beko le 24/12.** `budget.py` passe à la mission 11 et à
  20 $. La grille de prix est revérifiée dans la documentation d'Anthropic et citée avec sa date.
  `--estimer` fait foi avant tout appel.

### I. Les reports de la mission 09 : acceptés au palier 3

Les questions qui mesurent le filtre des liens sont écrites et figées **avant** le code.

### J. Le découpage : accepté (question 10)

| Palier | Contenu |
|---|---|
| 1 | A |
| 2 | B, C, D, E |
| 3 | F, H, I, puis **l'évaluation par beko, au plus tard le 08/01/2027** |
| 4 | G, la démonstration courte |

Si le temps manque, l'interface attend ; l'évaluation, non.

### Les commandes pour beko

- **Avant le palier 2**, la copie de l'archive, depuis `pharmaflux` (le script corrigé est sur `main`) :
  `sh infra/planification/rapatrier.sh --simuler vps1 ~/pharmaflux-data`, puis sans `--simuler`.
- **Quand tu veux**, l'heure de ta connexion au VPS le 09/12, à rapprocher du pic de 00:17 UTC :
  `ssh vps1 'sudo journalctl -u ssh --since "2026-12-08 23:00" --until "2026-12-09 01:30" --no-pager | grep -i accepted'`.
  Masque l'adresse avant de la coller.

### Ce que tu fais maintenant

Le palier 1. Rapport, commit, puis tu t'arrêtes et tu le dis à l'IeC en une ligne.

## Addendum 2 — la mission s'arrête après le palier 2 (24/12/2026)

### La décision de beko

- **L'assistant IA n'est plus développé.** Ce qui existe (missions 08 et 09) reste dans le dépôt, tel
  quel, avec ses tests. Aucun appel à l'API Claude dans cette mission : **le budget revient à 0 $**, et
  le crédit de beko n'est pas utilisé.
- **La priorité devient un serveur MCP**, en mission 12. L'API en lecture partira avec lui, puisqu'il
  la réutilisera.
- **La mission 11 se limite donc aux paliers 1 et 2** : la CI fiable, puis la chaîne.

### Ce qui tombe

- Les points **F** (l'API), **G** (l'interface), **H** (l'évaluation) et **I** (les reports de la
  mission 09) de l'addendum 1, et les paliers 3 et 4.
- Le plafond de 20 $, la date du 08/01/2027, `budget.py` : rien ne change pour eux.
- Le nom de la branche reste `mission-11-fiabiliser-puis-api` : on ne renomme pas une branche ouverte.

### Le palier 1 : une retouche

Le premier run de la série (51593400718) n'est pas rouge par le registre : `integration` est vert, avec
**zéro réessai sur les 150 cycles**. Mais `verifier` a dépassé sa limite de 10 minutes : ses tests ont
duré 9 min 14 s, puis le job a été coupé à 10 min 8 s, pendant le contrôle du garde-fou.
- **La retouche** : la limite du job `verifier` passe à **15 minutes** dans `ci.yml`. Une limite trop
  juste rendrait la CI de nouveau intermittente, ce que ce palier doit supprimer.
- **La série recommence à zéro** après cette retouche : cinq runs complets verts de suite, chacun en
  première tentative.

### La clôture, révisée

La mission est close quand :
- la CI de la PR a fait sa série de cinq runs verts sans relance ;
- le test par changement injecté passe dans la CI ;
- les points B, C, D et E sont livrés et contrôlés ;
- après la fusion, la chaîne tourne sur le VPS avec le nouveau code, vérification conforme.

Après le contrôle du palier 2 : la relecture (Claude Opus 5.6), `pr.md`, la revue finale, la fusion,
puis le dépôt sur le VPS par beko. Le PRD passera en v1.3 avec l'ordre de la mission 12.

## Addendum 3 — le codeur passe à Claude Opus 5.6 (26/12/2026)

La session du codeur a été rouverte le 26/12 sous Claude Opus 5.6. Le codeur l'a signalé avant tout
commit (`M11-P02-010`), comme l'addendum 1 le demande. beko a décidé de garder ce modèle.

- **Le codeur est Claude Opus 5.6** à partir du commit qui suit `4a1fc1c`. Le trailer devient
  `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`. Les commits précédents ne changent pas.
- **Le relecteur devient Claude Opus 5.5**, à la place de Claude Opus 5.6 (décision de beko). Cela
  remplace ce que disent l'ordre et les addendums 1 et 2. Opus 5.5 a écrit les paliers 1 et 2 : la
  relecture se fait donc en session neuve, sans le contexte du codeur, comme le circuit le prévoit.
- **`pr.md`** dit en une ligne quels modèles ont codé la mission, à partir de quel commit, et quel
  modèle l'a relue.

Le reste de l'ordre et des addendums ne change pas : le palier 2, le budget de 0 $, la clôture.
