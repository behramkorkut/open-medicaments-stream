# Mission 12 — L'API en lecture, puis le serveur MCP

**À :** Claude Opus 5.6 (codeur, session neuve) · **De :** ingénieur en chef (IeC)
**Réf. :** PRD v1.3 §4 (Lots 3 et 6), §6.5, §6.7, §6.10, §7.3 à §7.5, §9 · ADR 0003, 0006, 0009 à 0013 ·
`docs/rapports/mission-11/points-a-trancher.md` (F) · `CLAUDE.md` · `docs/agents/processus.md`
**Statut :** ordre rédigé le 01/01/2027, §0 à rendre

**Branche :** `mission-12-api-et-mcp`, dans `pharmaflux-codeur/` (préparée par beko avec
`preparer-mission.sh`). Trois paliers. **Aucun push** de ta part, et aucun commit de palier avant
l'accord écrit de l'IeC.

Lis, dans l'ordre :
1. `CLAUDE.md` et `docs/agents/processus.md` ;
2. le PRD v1.3, aux paragraphes cités ;
3. les ADR 0003 (ligne disparue), 0006 (événements), 0009 et 0010 (silver, gold), 0011 et 0013 (index) ;
4. le point F du §0 de la mission 11 : ses constats de mémoire servent encore, pas ce qui touche à
   l'assistant ;
5. cet ordre.

Tes commits portent `Commis-par: codeur` et
`Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`. Si ta session tourne sur un autre modèle,
dis-le avant ton premier commit. Le relecteur sera Claude Opus 5.5. Pas d'ultracode.

## Constat

- **La chaîne tourne seule sur le VPS-1**, version `f3d8cf6` depuis le 01/01/2027. Elle détecte les
  changements de la BDPM chaque heure et tient l'historique depuis le 24/10/2026.
- **Personne ne peut s'en servir sans la ligne de commande.** Ni logiciel ni agent n'y a accès.
- **Ce que la plateforme apporte, la source ne le publie pas** : ce qui a changé, quand, et ce que l'on
  savait à une date. La fiche d'un médicament, seule, est déjà publique.
- **beko envisage de monétiser le service.** L'API serait le produit, le serveur MCP un canal d'accès
  pour les agents. La demande reste à vérifier : cette mission construit les deux en local, sans rien
  vendre ni héberger.

## Ce qui est déjà tranché (pas de §0 là-dessus)

- **L'API d'abord, le MCP ensuite**, sur **une seule couche de lecture**. Une règle (prudence, dates,
  sources, limites) s'écrit une fois, dans cette couche. Ni l'API ni le MCP ne la réécrit.
- **Lecture seule.** Rien n'écrit dans l'archive, le dérivé, le silver ou l'index.
- **Aucun LLM.** Aucun appel à l'API Claude, aucun point d'entrée « question à l'assistant ». Budget :
  0 $. Le code de l'assistant (missions 08 et 09) reste tel quel.
- **En local seulement** : l'API écoute sur `127.0.0.1`, le MCP parle par `stdio`. Ni hébergement, ni
  nom de domaine, ni compte, ni clé, ni quota, ni paiement.
- **Rien ne change au calcul** : événements, contrats, silver, gold, format de l'index.
- **Aucun accès au VPS.** Rien ne tourne en continu sur le Mac.
- **Les changements et l'historique passent avant la fiche** : si le temps manque, c'est la recherche
  libre qui attend.

## Les exigences de la couche de lecture

1. **Chaque valeur rendue porte sa source** : le fichier, la date de la source et depuis quand la
   valeur est observée. Une page de la HAS garde son lien et ses trois dates.
2. **Chaque réponse porte l'instant des données** qu'elle a lues. Des données anciennes se voient.
3. **La prudence des ADR passe telle quelle.** « Aucun signalement » n'est jamais « disponible ». Une
   ligne disparue n'est jamais « remise à disposition » (ADR 0003). Une valeur illisible reste dite
   illisible.
4. **L'historique a un début.** Une date antérieure à la première observation de l'entité, ou
   postérieure à la dernière, donne un refus qui cite la fenêtre connue, jamais une réponse vide.
5. **L'état initial n'est pas un changement.** Il se compte à part, et ne sort pas dans les changements.
6. **Les données ne sont pas altérées**, comme les licences le demandent. Une troncature se dit, avec
   la taille d'origine.
7. **Toute réponse est bornée** : un nombre maximal de lignes, et une suite qu'on peut demander.
8. **Un échec est clair** : ce qui manque et la commande à lancer, sans trace Python ni chemin du poste.
9. **« Ceci n'est pas un dispositif médical »** et l'absence de conseil médical se lisent dans la
   documentation de l'API et dans les instructions du serveur MCP.

## §0 — Points à trancher avant de coder

Réponds dans `docs/rapports/mission-12/points-a-trancher.md` : tes constats (lus ou mesurés), ton avis,
ce qui reste une hypothèse. Commite, signale-le à l'IeC dans
`docs/conversations/mission-12/conversation-Mission12-palier00.md`, puis arrête-toi.

**A. Les lectures, et où chacune lit.** Pour chaque ligne, dis la source, la durée et le résident
mesurés sur le jeu de démo, et la forme de la réponse.

| Lecture | Ce qu'elle rend |
|---|---|
| changements | créations, modifications, suppressions sur une période, filtrées par entité et par une **liste de médicaments** ; l'avant et l'après |
| historique d'un médicament | ses versions successives, avec leurs dates de validité |
| état à une date | ce que l'on savait d'un médicament à un instant |
| fiche | l'état courant d'un médicament, par section |
| alternatives | les spécialités du même groupe générique, sans jamais dire qu'une substitution convient |
| recherche d'un médicament | les CIS qui correspondent à un nom, un CIS ou un CIP13 |
| fraîcheur | par source, la dernière version et le dernier relevé ; l'instant du silver et de l'index |

- La mission 11 a mesuré 406 Mio pour une fiche par le gold, et 136 à 157 Mio pour l'état d'un CIS par
  le silver. Une fiche lue dans les fragments de l'index est-elle assez structurée pour une API ?
- Les changements : les fichiers d'événements tels quels, ou le silver ? Que coûte une période de
  plusieurs mois ?
- Que se passe-t-il si la chaîne écrit pendant une lecture ? Comment une réponse reste-t-elle d'un seul
  instant quand elle lit deux sources ?

**B. La recherche libre dans les avis de la HAS.** La voie lexicale seule évite de charger le modèle :
suffit-elle ? La livrer maintenant, ou plus tard ? Si une question libre entre, les règles du refus
médical (`assistant/regles.py`) s'appliquent-elles, et comment ?

**C. Le contrat de l'API.** Chemins sous `/v1`, noms français sans accents, identifiants en chaînes,
instants en UTC, pagination, codes d'erreur. Propose un fichier OpenAPI **committé**, et un test qui
échoue si le code s'en écarte : c'est la promesse faite à un client.

**D. Le serveur MCP.**
- **Son accès aux données** : il importe la couche de lecture, ou il appelle l'API par HTTP ? Compare la
  mémoire, le démarrage, et ce qui reste à faire le jour d'un hébergement.
- **Ses outils** : peu, nommés et décrits pour qu'un agent choisisse le bon, annotés en lecture seule,
  avec une sortie structurée. Donne la liste, leurs paramètres et leur borne de taille.
- **La version du protocole** : d'après le journal officiel, la révision 2026-07-28 supprime les
  sessions et l'échange initial. Lis la spécification et le guide de migration officiels, et cite-les.
  Quelle révision ton SDK parle-t-il, et les clients de beko (Claude Code, l'application Claude) la
  comprennent-ils ? Ne réponds pas de mémoire.
- **Le texte rendu à un agent est de la donnée.** Un avis ou un libellé pourrait contenir une phrase qui
  ressemble à une consigne. Comment la réponse le marque-t-elle, et que ne peut-on pas garantir ?

**E. La sécurité locale.** Une page web ouverte sur le Mac ne doit pas pouvoir lire l'API : en-tête
`Host` vérifié, aucune origine tierce permise. Aucune requête n'est journalisée avec son texte. Quoi
d'autre ?

**F. Les dépendances.** `fastapi`, `uvicorn` et le SDK `mcp` officiel, dans des groupes à part que le VPS
n'installe pas. Versions publiées depuis deux semaines au moins, transitifs compris. `uv.lock` ne bouge
pas pour les paquets déjà verrouillés. Leur coût en mémoire se mesure. Un paquet nouveau se télécharge
chez beko : donne la commande à l'IeC et attends l'accord.

**G. Les actions de la CI.** GitHub annonce le retrait de Node.js 20 de ses runners depuis le 23/09/2026.
Notre CI passe pourtant. Pour `checkout`, `cache`, `upload-artifact` et `setup-uv` : la version qui
déclare Node.js 24, lue dans le dépôt officiel de l'action, son empreinte, et ce qui change pour nous.

**H. Les tests**, sans réseau, et leur durée dans la CI (limites : 15 et 30 minutes).

**I. Le découpage en paliers**, et ce que tu proposes de différent.

## Décisions (sous réserve du §0)

1. **Un paquet `lecture`** dans `src/pharmaflux/`, qui ne connaît ni HTTP ni MCP.
2. **L'API** : `pharmaflux api`, `GET` seulement. **Le MCP** : `pharmaflux mcp`, par `stdio`.
3. **Les deux rendent les mêmes valeurs** pour la même lecture, et un test le prouve.
4. **Chaque processus reste sous 512 Mo** résidents ; un sous-processus se compte à part et se dit.
5. **Un ADR 0015** écrit ces choix : la couche commune, le contrat, le transport, ce qui reste à faire
   avant un hébergement.

## Paliers

1. **Le rangement, puis la couche de lecture** (A, G).
   - Les actions de la CI ; la conversion de `ru_maxrss` en Mio écrite une seule fois ;
     `GENRE_REMPLISSAGE` défini une seule fois.
   - La couche de lecture et ses tests, sur le jeu de démo.
2. **L'API** (B si retenu, C, E, F).
   - Les chemins, le fichier OpenAPI, les erreurs, `make api`, les mesures de mémoire et de durée.
3. **Le serveur MCP** (D).
   - Les outils, leurs tests par un vrai client du SDK, l'égalité avec l'API, l'ADR 0015.
   - La page `docs/api-et-mcp.md` : lancer, brancher un client, des exemples, les limites.
   - **La démonstration par beko** : beko branche le serveur à son client Claude et pose trois questions
     que tu prépares. L'une demande un conseil médical. Tu cites ce qui t'est rapporté, sans en faire une
     mesure : ce que dit l'agent dépend de son modèle, pas de notre code.

À chaque palier : rapport, signal à l'IeC, **contrôle à blanc**, puis un seul commit sur son accord.
Ensuite : relecture, `pr.md`, revue finale, fusion par beko.

**La mission est close** quand :
- l'API et le MCP répondent sur le jeu de démo, chacun sous 512 Mo ;
- chaque réponse porte ses sources, leurs dates et l'instant des données, ce qu'un test vérifie ;
- le changement de LARIAM 250 mg, injecté par le test de la mission 11, se lit par les deux ;
- un test prouve qu'aucune lecture n'écrit, et qu'une origine tierce est refusée ;
- la démonstration de beko est faite, et la CI de la PR est verte sans relance.

**Aucun dépôt sur le VPS dans cette mission** : le rangement n'y change aucun comportement, et partira
avec le prochain dépôt.

## Vérifications locales (à chaque palier, consignées dans le rapport)

| Vérification | Commande |
|---|---|
| lint | `uv run ruff check .` et `uv run ruff format --check .` |
| types | `uv run mypy src` |
| tests ciblés | les fichiers touchés, sans services ; la suite complète se lit dans la CI |
| aucune requête réseau dans les tests | la garde `tests/conftest.py::reseau_coupe`, citée ; une exception pour l'hôte local se justifie |
| `Makefile` | `make -n <cible>` pour chaque cible nouvelle ou modifiée |
| crochets git | `sh infra/git-hooks/test-crochets.sh` |
| YAML de la CI | si un workflow est touché |
| mémoire et durée | le résident maximal, en Mio, et la durée de chaque lecture |

**Le Mac de beko chauffe vite.** Ni suite complète ni vrai modèle sans le dire avant, avec la durée
attendue.

## Hors périmètre

- L'hébergement, l'authentification, les clés, les quotas, le paiement, les conditions d'utilisation.
- Les alertes et les notifications. La liste de médicaments suivis est un filtre, pas un abonnement.
- L'interface Streamlit, l'assistant et son évaluation, les reports de la mission 09.
- Les dépenses (Lot 4) et l'observabilité (Lot 5).
- Toute requête vers la HAS, la BDPM ou data.gouv, tout accès au VPS, tout ce qui touche à Alamel.

## Ce que beko décidera après la mission

Ces points ne bloquent pas le code local. Ils se tranchent **avant toute ouverture au public** :
- la demande : quelques échanges avec des acheteurs possibles ;
- les licences de la BDPM et de la HAS pour un usage commercial, lues à la source ;
- la qualification de dispositif médical, avec un avis compétent ;
- l'hébergement et l'authentification, sur le VPS partagé avec Alamel ou ailleurs.
