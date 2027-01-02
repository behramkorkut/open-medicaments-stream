# Mission 12 — L'API en lecture, puis le serveur MCP

**À :** Claude Opus 5.6 (codeur, session neuve) · **De :** ingénieur en chef (IeC)
**Réf. :** PRD v1.3 §4 (Lots 3 et 6), §6.5, §6.7, §6.10, §7.3 à §7.5, §9 · ADR 0003, 0006, 0009 à 0013 ·
`docs/rapports/mission-11/points-a-trancher.md` (F) · `CLAUDE.md` · `docs/agents/processus.md`
**Statut :** ordre rédigé le 01/01/2027, §0 rendu (`463a6e2`), tranché par l'addendum 1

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

---

## Addendum 1 — le §0 tranché (01/01/2027)

Le §0 (`463a6e2`) est accepté sur presque tout, et ses mesures changent la mission en mieux. Ce qui suit
fait foi là où il diffère de l'ordre ou du §0. Les questions 1 et 7 concernent aussi beko : il les valide
en committant cet addendum.

### Ce que l'IeC a vérifié

- **Les quatre empreintes du G** : égales à celles de `git ls-remote`. Les quatre `action.yml` déclarent
  `node24`, et `prune-cache` vaut bien `false` par défaut.
- **Le recul de la source** : les sept fichiers du 10/11 à 16:17 UTC affichaient tous le 08/01/2026, et ceux
  du 20/11 ont les empreintes de ceux du 03/11.
- **Le protocole** : les citations du journal, des versions, des outils et de Claude Code sont exactes. La
  documentation du SDK dit qu'un serveur sert les deux époques en HTTP. **Pour `stdio`, elle ne le dit
  pas** : c'est le test qui le prouvera.
- **Les dépendances** : dates exactes, mais `starlette` 1.10.0 est refusée (voir F).

### Les dix questions

| # | Décision |
|---|---|
| 1 | Oui : tout montrer, avec les comptes et l'avertissement. Il s'étend à l'état et à la fiche |
| 2 | Oui, mais seul un relevé du contenu **retenu** compte |
| 3, 4, 5 | Oui |
| 6 | Le principe oui, la règle proposée non : elle laisse passer trois cas (ci-dessous) |
| 7 | Oui : la recherche libre dans les avis attend une autre mission |
| 8 | Oui : le MCP importe la couche, six outils, 16 000 caractères |
| 9 | Les groupes oui, les versions non : elles se fixent à l'ouverture du palier |
| 10 | Empreintes confirmées. Un push seul ne lance aucune CI : il faut une PR en brouillon |

### L'instant servi (question 6)

Comparer la date du dernier fichier d'événements à celle de la table ne suffit pas :

1. **Une archive sans événements.** La collecte écrit le manifeste avant que la chaîne démarre. Entre les
   deux, ou si l'étape `evenements` échoue, aucun fichier n'est « plus récent », alors que l'état est périmé.
2. **Une table appliquée à moitié.** Le silver s'écrit par lots de 10 000. Les 31 142 événements du SMR du
   03/11 font quatre commits **du même instant** : après le premier, la table paraît à jour.
3. **Un relevé coupé en deux.** Les fichiers d'une même collecte ont des instants différents, de 15:17:05 à
   15:17:28 le 03/11. S'arrêter « juste avant » le SMR montrerait les spécialités d'après et le SMR d'avant.

**La règle à tenir** :
- L'unité est le **passage de collecte**. Il est complet quand chacune de ses archives a un verdict, et que
  **chaque** événement des archives retenues est dans sa table. Il se vérifie par un compte ou par les
  positions, pas par une date.
- L'instant servi s'arrête **avant le début du premier passage incomplet**, et la réponse dit pourquoi.
- **Les tables s'ouvrent d'abord**, puis se lisent les événements, l'état et le manifeste. Ce qui s'écrit
  entre-temps est alors vu comme un retard, jamais manqué.
- Un événement resté dans la file des échecs fige donc l'instant. C'est voulu : l'avertissement le dit.
- Une archive **en attente** (garde-fou de volume) ne fige pas les autres entités : elle arrête la fenêtre
  de la sienne, avec un avertissement.

La méthode est à toi. Les tests couvrent les trois cas, l'archive en attente et l'événement en échec. Si la
règle coûte trop cher en durée ou en mémoire, tu le mesures et tu me le dis avant de la réduire.

### La fenêtre connue (question 2)

- **Un relevé ne prouve que le contenu qu'il a vu.** Sur deux mois, 33 archives des informations importantes
  étaient vides et ont été écartées. Un relevé « inchangé » derrière l'une d'elles ne confirme pas l'état
  servi. La fenêtre d'une entité va donc jusqu'au dernier relevé **de son dernier contenu retenu**.
- Un instant pris pendant une période écartée rend la valeur gardée, avec un avertissement.
- **Une lecture de plusieurs entités** a pour fenêtre leur intersection.
- **Un CIS connu mais absent à l'instant demandé** rend un 200 qui le dit, pas un 404 : tu l'appelles
  toi-même un fait. Le 404 reste au CIS jamais vu.

### Les changements (question 1)

- **L'avertissement de recul vaut aussi pour l'état, la fiche et les alternatives.** Un état du 15/11 mêle
  des spécialités de janvier et des présentations de novembre. Un fichier est en recul **tant que** sa date
  de source est antérieure à la plus récente déjà vue pour lui, et pas seulement au moment du changement.
- **« Observée depuis » se définit** : le début de la dernière observation continue. Après le recul, une
  valeur connue depuis octobre se lit « depuis le 20/11 ». La documentation le dit, l'historique le montre.
- **L'intervalle** est ouvert à gauche, fermé à droite : `depuis` exclu, `jusqu_a` inclus. Un client reprend
  avec l'`instant_des_donnees` de sa réponse précédente, sans trou ni doublon. Un test le prouve.
- **Un filtre par CIS n'oublie pas `liens_ct`**, qui ne porte pas de CIS : passe par ses dossiers, comme la
  fiche.
- **Les comptes de la période** ne sortent que sur la première page.
- Un filtre du bruit de ponctuation serait utile à un client : propose-le dans `pr.md`, ne l'écris pas.

### L'API et la sécurité (C, E) : acceptés, avec trois précisions

- `Sec-Fetch-Site` : seuls `same-origin` et `none` passent. Une autre application ouverte sur un autre port
  de `localhost` envoie `same-site`, et doit être refusée.
- **Une lecture à la fois**, mais l'attente est bornée : au-delà, 503 avec un `code` propre et `Retry-After`.
- Le curseur vient du client : il se valide champ par champ, comme n'importe quel paramètre.

### Le MCP (D) : accepté

- Les deux époques du protocole se testent par un **vrai processus `stdio`**, et pas seulement en mémoire.
- La sortie structurée et sa copie en texte doublent la réponse. Mesure la taille totale, et dis laquelle le
  client compte si sa documentation le dit.
- L'application Claude reste une inconnue, à constater à la démonstration.

### Les dépendances (F, question 9)

- **`starlette` 1.10.0 est refusée.** Quatre avis de décembre la visent, corrigés au plus tard en
  **1.11.2** (19/12) : GHSA-g2cf-gvmv-xqv6, GHSA-r9ph-x68w-rx5r, GHSA-c375-xmjr-3hg8, GHSA-x93w-7jmp-whwp.
  Nos routes n'y sont sans doute pas exposées, mais un projet neuf ne démarre pas sur une version signalée.
- **La borne n'est plus fixe** : la dernière version publiée depuis quatorze jours pleins **le jour du
  verrou**. Pour le groupe `api`, ce jour n'est pas avant le **03/01/2027**, pour que 1.11.2 y entre.
- **`mcp`** : 2.3.0 contient les correctifs des six avis que j'ai lus. 2.4.1 (23/12) aura l'âge à partir du
  07/01. Prends la plus récente permise au palier 3, et relis les avis restants.
- **Le rapport donne pour chaque paquet nouveau** sa version, sa date et les avis connus. Un avis qui vise la
  version retenue se justifie ou fait changer de version.
- `dev` inclut `api` et `mcp`. Deux preuves : `uv export --frozen --no-dev` ne gagne aucun paquet, et
  `pharmaflux` démarre sans eux.
- **Les commandes `uv lock` et `uv sync`** : tu les écris à l'IeC dans la conversation, avec le
  `pyproject.toml` prêt. Il les donne à beko.

### La CI (G, question 10)

- **Après l'accord du palier 1**, l'IeC donnera à beko de quoi pousser la branche et ouvrir une **PR en
  brouillon**. Un push de branche ne lance rien : `ci.yml` n'écoute que `main` et les PR.
- Cela fait deux CI au lieu d'une, contre la règle d'un seul push par mission. C'est une exception pour
  cette mission : quatre actions changent de version majeure.
- **Ce que cette CI n'essaie pas** : `upload-artifact`, lancée seulement en cas d'échec, et `rejeu-pic.yml`,
  lancé par une étiquette. Le rapport le dit.
- « Verte sans relance » s'entend du dernier commit de la PR.

### Le palier 1

Le contenu du I est accepté. S'y ajoutent :
- le récit du recul de la source, dans `docs/donnees/` ;
- des CIS choisis dans le test d'égalité avec le gold, en plus du hasard : un signalé, un hors du
  référentiel, un sans présentation, un du plus gros groupe générique.

### Les signalements

- **Le rejeu complet à 570 Mio** : hors de cette mission. L'unité du remplissage est bien plafonnée à 512 Mo.
  **Aucun `chaine remplir` sur le VPS** avant une mesure sous Linux ; l'IeC le note dans son état.
- **Une alerte à la collecte quand la source recule** : hors de cette mission, notée dans les reports.
- **Les deux refus du garde-fou** : donner le chemin en entier lui a permis de juger, ce n'est pas un
  contournement. La règle reste la même : tu signales d'abord, et tu attends la réponse.
- **Le Mac** : un rejeu de deux mois s'annonce avant, avec sa durée, même à une minute. `data/m12/` s'efface
  en fin de mission.

Tu peux commencer le **palier 1**.
