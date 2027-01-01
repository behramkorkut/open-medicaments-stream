# Mission 12 — réponses au §0 (points à trancher avant de coder)

**De :** codeur · **À :** IeC, beko · **Date :** 01/01/2027
**Branche :** `mission-12-api-et-mcp` · **Ordre lu sur `main`** (`57763a6`)
**Modèle de la session :** Claude Opus 5.6, celui que nomme l'ordre

Rien n'est codé. J'ai mesuré sur le Mac, avec des scripts hors de git (`data/m12/`), sur deux silver :
- **le jeu de démo** (`data/demo`, du 24 au 27/10/2026) ;
- **deux mois** (du 24/10 au 24/12/2026), bâtis pour ce §0 depuis la copie de l'archive, lue seulement.

Aucun appel à l'API Claude, aucune requête vers la BDPM, la HAS ou data.gouv, aucun accès au VPS. Les
pages officielles du D, du F et du G ont été lues le 01/01/2027 par des sous-agents : leurs citations sont
à relire à la source avant d'entrer dans l'ADR 0015.

## Synthèse

1. **Tout se lit dans le silver, avec le code du gold, sans passer par l'index.** Un filtre sur le CIS
   suffit : la fiche coûte **180 Mio et 124 ms**, contre 406 Mio à la mission 11. Sur 120 CIS, elle est
   égale à celle du gold entier, sans un écart.
2. **83 % des changements de deux mois n'apprennent rien.** Sur 63 631, 31 088 ne sont qu'une ponctuation
   finale, et 21 634 viennent d'un **recul de la source** : du 10 au 20/11, la BDPM a servi des fichiers
   datés du 08/01/2026. C'est le point le plus important pour un produit (question 1).
3. **La « dernière observation » doit être le dernier relevé, pas le dernier changement** (question 2).
   Sinon, l'état du MITM serait refusé pour toute date après le 24/10, alors qu'il est vérifié chaque
   heure.
4. **Le MCP importe la couche de lecture.** Six outils, 16 000 caractères par réponse. Le SDK officiel
   parle la révision 2026-07-28 et les précédentes.
5. **La recherche libre dans les avis attend** une autre mission (B).
6. **Trois paliers, comme dans l'ordre.** Un push après le palier 1 serait utile : sans lui, les actions de
   la CI ne sont essayées qu'à la PR (question 10).

---

## A. Les lectures

### Ce que chacune coûte

Un processus neuf par mesure, sauf les deux marquées d'un astérisque. L'import coûte 0,4 s et 100 Mio,
l'ouverture de l'entrepôt 0,1 s.

| Lecture | Source | Démo | Deux mois |
|---|---|---|---|
| changements, toutes entités | silver | 32 ms, 130 Mio (10 versions) | 215 ms, 182 Mio (64 799 versions) |
| changements d'un CIS | silver | 32 ms, 133 Mio | 162 ms, 150 Mio |
| historique d'un CIS | silver | 61 ms, 173 Mio | 152 ms, 168 Mio |
| état d'un CIS à une date | silver | 67 ms, 175 Mio | 138 ms, 173 Mio * |
| fiche | silver filtré, puis `gold/vues.py` | 124 ms, 180 Mio | 165 ms, 175 Mio |
| alternatives (le plus gros groupe, 36 puis 37 CIS) | idem | 111 ms, 186 Mio | 211 ms, 182 Mio |
| recherche par nom | silver, une colonne | 12 ms, 123 Mio | 13 ms, 126 Mio |
| recherche par CIP13 | silver | 9 ms, 139 Mio | 41 ms, 173 Mio * |
| fraîcheur | le manifeste de la collecte | 8 ms (781 lignes) | 319 ms (17 802 lignes) |

- **Un seul processus qui enchaîne douze lectures** plafonne à **206 Mio** (deux mois).
- **Quatre lectures lourdes en même temps** montent à 402 Mio, contre 227 pour une seule, sans aller plus
  vite. Je propose **une lecture à la fois**, sous un verrou en mémoire.

### La fiche : pas par l'index

Un fragment de l'index est un texte suivi, avec ses sources en métadonnée. Il ne rend ni un prix, ni un taux
comme une valeur, il ne connaît que l'état courant, et il demande Qdrant. **Il n'est pas assez structuré.**

Le coût du gold venait de ce qu'il calcule toutes les fiches. Ses vues sont des fonctions des entités : en
leur donnant les lignes d'un seul CIS, le même code rend la même fiche. Vérifié sur les deux silver, 120 CIS
chacun (60 au hasard, 60 signalés par l'ANSM) : fiche, disponibilité et alternatives, **aucun écart** avec
le gold entier. Ce contrôle devient un test.

Deux conséquences :
- **la fiche et l'« état à une date » sont une seule lecture**, avec un instant facultatif. Je propose de les
  fusionner ;
- **la page de la HAS** se lit dans l'archive (une page : 9 ms). La fiche rend son titre, son lien et ses
  trois dates, pas son texte.

**La source de chaque ligne.** Le gold ne garde qu'une provenance par fichier et par CIS, la plus récente.
L'exigence 1 demande mieux. La couche de lecture rattache chaque ligne rendue à sa version du silver (date
de la source, observée depuis), sans toucher au gold. La réponse porte une table `sources`, et chaque ligne
y renvoie par un numéro.

### Les changements : le silver, pas les fichiers

Une modification ferme une version et en ouvre une autre avec le même identifiant d'événement. Le silver
redonne donc les événements. Vérifié sur les deux mois : **63 631 événements des deux côtés, mêmes
identifiants, mêmes types, mêmes valeurs avant et après.** Les fichiers se lisent aussi vite (0,8 s pour
85 Mo), mais ce serait une seconde source à garder cohérente.

Compter toute la période prend 640 ms, rendre une page de cent 58 ms.

### Ce que contiennent deux mois de changements

| Origine | Événements | Part |
|---|---|---|
| libellés SMR du 03/11, identiques à la ponctuation finale près (un « ; » retiré, par exemple) | 31 088 | 49 % |
| **le recul de la source** : 10 817 événements le 10/11, et les 10 817 inverses le 20/11 | 21 634 | 34 % |
| le reste | 10 909 | 17 % |

**Le recul.** Sept fichiers sur onze ont changé le 10/11 à 16:17 UTC. La page de la BDPM affichait alors le
**08/01/2026** (lu pour les spécialités et le SMR). Le 20/11 à 10:17, les sept sont revenus, **à l'octet
près**, à leur version du 03/11. Un client qui demande « qu'est-ce qui a changé en novembre ? » recevrait
d'abord cela.

**Mon avis : ne rien cacher, mais le dire.** Ce sont des faits de la source, et le calcul ne change pas.
- Chaque réponse s'ouvre sur les **comptes de toute la période**, par jour, entité et type.
- Une date de source antérieure à celle de la version précédente du fichier donne un avertissement
  factuel : « la source est revenue à une version datée du 08/01/2026 ». La règle ne compare que deux dates
  publiées.
- Chaque changement porte `champs_modifies`. Une ligne retirée et une ligne ajoutée au même instant, de
  même clé, sont signalées comme **rapprochées**, avec les colonnes qui diffèrent. Le type ne change pas.
- **Aucun filtre automatique du bruit** dans cette mission.

**La disponibilité demande un mot de plus.** Un retrait de ligne n'y est souvent qu'une réécriture (ADR
0003). Chaque retrait dit si le médicament reste signalé, et jamais « remis à disposition ».

### Un instant, même pendant une écriture

- **Table par table, c'est acquis.** Une table ouverte garde son état : pendant qu'un autre processus
  retirait 499 de ses 703 lignes, la même table ouverte en relisait 703.
- **Entre les tables, non.** La chaîne écrit les entités l'une après l'autre. Une lecture au milieu
  verrait les prix d'après et la disponibilité d'avant.
- **Prendre le verrou de la chaîne est exclu** : elle sort sans rien faire quand il est tenu, et une lecture
  lui ferait sauter une heure.
- **Ma proposition** : les fichiers d'événements sont écrits avant le silver. Si l'un d'eux, non vide, est
  plus récent que ce que sa table a appliqué, le silver est en retard. L'instant servi s'arrête alors
  juste avant, et la réponse le dit. Aucun verrou, aucune écriture.
- Les tables s'ouvrent une fois, et se rouvrent quand le catalogue change.

### La fenêtre connue (exigence 4)

Je propose, par entité : **du premier relevé archivé au dernier relevé réussi du manifeste**, borné par
l'instant servi ci-dessus. Un relevé « inchangé » prouve que la valeur tient encore.

| Cas | Réponse |
|---|---|
| instant hors de la fenêtre | refus, avec la fenêtre |
| CIS jamais vu | refus « inconnu » |
| CIS connu, mais absent à cet instant | « absent du fichier à cet instant », avec sa première et sa dernière observation : c'est un fait |

### La recherche d'un médicament

Le tokenizer de l'index (accents, unités) suffit : tous les mots demandés doivent être dans la dénomination.
« Doliprane 1000 mg » donne 5 CIS, « amoxicilline acide clavulanique » 62. Une faute (« dolipran ») ne donne
**rien**, et la réponse le dit : deviner un médicament serait dangereux.

---

## B. La recherche libre dans les avis

**Avis : plus tard.**
- La voie lexicale seule trouve le bon médicament (47 questions sur 47 dans les cinq premiers), mais moins
  bien la bonne section : 39 sur 47 contre 42 pour l'hybride dans les cinq premiers, 42 contre 46 dans les
  dix. Mesures de la mission 08, sur la BDPM. **Sur le texte des avis, elle n'est pas mesurée seule.**
- Elle demanderait Qdrant à l'API, alors que les autres lectures n'en ont pas besoin. C'est aussi elle qui
  exposerait un agent aux textes longs de tiers (D).
- **Si elle entrait**, `refus_medical` s'appliquerait dans la couche de lecture, avant la recherche : une
  question refusée rend le motif et l'orientation, sans passage.

---

## C. Le contrat de l'API

| Chemin (`GET`) | Paramètres |
|---|---|
| `/v1/changements` | `depuis` (obligatoire), `jusqu_a`, `cis` (100 au plus), `entite`, `type`, `limite`, `suite` |
| `/v1/medicaments` | `recherche` (nom, CIS ou CIP13), `limite`, `suite` |
| `/v1/medicaments/{cis}` | `a` (l'état à une date), `sections` |
| `/v1/medicaments/{cis}/historique` | `depuis`, `jusqu_a`, `entite`, `limite`, `suite` |
| `/v1/medicaments/{cis}/alternatives` | `a`, `limite`, `suite` |
| `/v1/fraicheur` | aucun |
| `/v1/openapi.json` | aucun |

- **L'enveloppe** est la même partout : `donnees`, `instant_des_donnees`, `fenetre`, `sources`,
  `avertissements`, `suite`.
- **Les valeurs** : identifiants et prix en chaînes, instants en UTC (`…Z`), dates `AAAA-MM-JJ`.
- **La pagination** : 50 lignes par défaut, 200 au plus. Le curseur fige la borne haute et les filtres : une
  suite demandée après une nouvelle collecte ne saute ni ne répète rien. Un curseur d'une autre requête est
  refusé.
- **Les modèles** sont en `pydantic`, dans la couche de lecture. L'API et le MCP en tirent le même schéma.

| Code | Cas |
|---|---|
| 404 | CIS inconnu, ou absent à cet instant |
| 422 | paramètre, instant ou curseur illisible ; instant hors de la fenêtre |
| 400, 403 | `Host` refusé, origine tierce |
| 503 | silver ou archive absents, avec la commande à lancer |
| 500 | erreur interne : un numéro à retrouver dans le journal, rien d'autre |

Les erreurs suivent la forme `application/problem+json`, avec un `code` stable. Nos refus actuels citent des
chemins : la couche de lecture écrit ses propres messages, et un test cherche le dossier du poste dans
toutes les réponses d'erreur.

**Le fichier** est `docs/api/openapi-v1.json`. Un test le régénère et le compare. Une montée de version de
FastAPI peut aussi le faire bouger : l'écart se lira alors dans la PR, ce qui est voulu.

---

## D. Le serveur MCP

### Son accès aux données : il importe la couche

| | Importer | Appeler l'API |
|---|---|---|
| mémoire | environ 200 Mio par client ouvert, plus le SDK | légère, plus l'API |
| démarrage | seul | il faut lancer l'API d'abord |
| le jour d'un hébergement | le même serveur, servi en HTTP | un saut réseau et une authentification de plus |

Rien ne doit tourner en continu sur le Mac : un MCP qui dépend de l'API serait le plus souvent en panne.
**Le coût** : un client lance un serveur par session, même sans s'en servir. PyArrow ne se charge donc qu'au
premier appel.

### Ses outils

| Outil | Paramètres |
|---|---|
| `chercher_medicament` | `texte` |
| `fiche_medicament` | `cis`, `a`, `sections` |
| `historique_medicament` | `cis`, `entites`, `depuis`, `jusqu_a`, `suite` |
| `lister_changements` | `depuis`, `jusqu_a`, `cis`, `entites`, `types`, `suite` |
| `alternatives_generiques` | `cis`, `a`, `suite` |
| `fraicheur_des_donnees` | aucun |

- **Annotations** : lecture seule, non destructif, idempotent, monde fermé. La spécification demande aux
  clients de ne pas s'y fier : « clients MUST consider tool annotations to be untrusted unless they come
  from trusted servers ». Elles décrivent, elles ne protègent pas.
- **Sortie structurée**, et le même JSON en texte, comme la spécification le recommande.
- **Borne : 16 000 caractères par réponse.** Claude Code avertit au-delà de 10 000 jetons et coupe à 25 000.
  Au ratio prudent de l'ADR 0013 (1,7 caractère par jeton), cela fait 9 400 jetons. La fiche qui
  a le plus de présentations (28 Ko de JSON) se rend par sections, et dit lesquelles restent.
- **Un refus** (date hors fenêtre, CIS inconnu) est une erreur d'outil lisible, avec le même `code` que
  l'API.

### La version du protocole

**La spécification 2026-07-28** est la révision publiée.
- Elle retire les sessions : « Remove protocol-level sessions and the `Mcp-Session-Id` header »
  ([journal](https://modelcontextprotocol.io/specification/2026-07-28/changelog)).
- Elle retire l'échange initial : « There is no negotiation handshake. Every request carries its protocol
  version » ([versions](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning)).
- Le serveur doit répondre à `server/discover`, qui porte aussi les `instructions`.
- En `stdio`, rien d'autre qu'un message MCP ne sort sur la sortie standard. Nos journaux vont sur la sortie
  d'erreur.
- Je n'ai pas trouvé de guide de migration unique pour la spécification. Ceux des SDK existent
  ([Python](https://py.sdk.modelcontextprotocol.io/migration/)).

| Qui | Ce qu'il parle | D'où je le tiens |
|---|---|---|
| SDK `mcp` 2.3.0 | 2026-07-28 et les révisions antérieures : « the client's first request decides which » | `mcp/server/lowlevel/server.py` ; pour `stdio`, déduit du code, pas écrit dans la documentation |
| Claude Code 2.1.352, installé ici | 2026-07-28, et l'échange initial avec les autres serveurs | [sa documentation](https://code.claude.com/docs/en/mcp) (à partir de la 2.1.323) |
| application Claude 20.12914.0, installée ici | **écrit nulle part dans ce que j'ai lu** | inconnu, à constater à la démonstration |

Un serveur qui parle les deux n'a pas à le savoir. Les tests passent donc par les deux voies, en mémoire, et
une fois chacune par un vrai processus `stdio`.

### Le texte rendu est de la donnée

- Les instructions du serveur le disent, et chaque texte d'une source reste dans un champ de `donnees`,
  jamais mêlé à nos phrases (`avertissements`).
- Dans l'état du 24/12, 72 libellés contiennent des caractères invisibles (238 au total, dont 237 traits
  d'union conditionnels), et 15 800 valeurs environ du balisage HTML. Rien n'est retiré. Les caractères
  invisibles sont signalés.
- **Ce qu'on ne peut pas garantir** : qu'un agent n'obéisse pas à une phrase lue dans un libellé, qu'il
  garde nos réserves dans sa réponse, ou qu'il ne tire pas un conseil médical de faits exacts. La page de
  documentation l'écrira.

---

## E. La sécurité locale

- **`Host`** : seulement `127.0.0.1` et `localhost`, sinon 400. C'est ce qui arrête une page qui ferait
  pointer son propre nom vers le Mac.
- **Origine** : un en-tête `Origin` étranger, ou `Sec-Fetch-Site: cross-site`, donne 403. Aucun en-tête CORS.
  Les réponses portent `Cross-Origin-Resource-Policy: same-origin` et `nosniff`.
- **L'adresse d'écoute n'est pas une option.** Seul le port se choisit.
- **Le journal d'accès d'uvicorn est coupé** : il écrirait les paramètres. Le nôtre garde le chemin type, le
  code, la durée et la taille.
- **Les pages `/docs` et `/redoc` sont coupées** : par défaut, elles chargent un script depuis un site tiers.
- Longueurs bornées partout, `GET` seulement, une lecture à la fois.
- **Ce que cela ne couvre pas** : un autre programme du Mac peut lire l'API. Les données sont publiques.

---

## F. Les dépendances

Borne proposée : publié **avant le 18/12/2026 à 00:00 UTC**, soit deux semaines pleines aujourd'hui.

| Groupe | Paquet | Version | Publiée le | Dernière parue |
|---|---|---|---|---|
| `api` | `fastapi` | 0.168.3 | 17/12 | 0.170.9 (31/12) |
| | `uvicorn` | 0.58.0 | 16/12 | la même |
| | `starlette` (transitif) | 1.10.0 | 24/10 | 1.11.2 (19/12) |
| `mcp` | `mcp`, `mcp-types` | 2.3.0 | 02/10 | 2.4.1 (23/12) |
| | `sse-starlette`, `python-multipart` (transitifs) | 4.0.1, 0.0.36 | 15/12, 17/12 | |
| | `pyjwt`, `cryptography`, `cffi`, `pycparser` (transitifs) | à fixer au verrou | à relever | |

- **Rien ne bouge parmi les paquets déjà verrouillés** : `anyio` 4.15.1, `pydantic` 2.14.1, `click` 8.5.0,
  `h11` 0.16.0, `httpx2` 2.13.1, `jsonschema` 4.26.0 et `opentelemetry-api` 1.45.1 satisfont toutes les
  bornes que j'ai lues. À confirmer par la résolution elle-même.
- **`mcp` 2.3.0** contient les correctifs des trois avis de sécurité que j'ai ouverts (corrigés en 2.2.0).
  Sept autres, plus anciens ou propres au HTTP d'après leur titre, sont à relire avant le verrou.
- **Le VPS n'installe rien de plus** : il synchronise avec `--no-dev`. Je propose que `dev` inclue les deux
  groupes : la CI et `mypy` les ont sans changer une commande.
- **`pydantic` devient une dépendance directe**, à la version déjà verrouillée.
- Sans le groupe, `pharmaflux api` dit quoi installer.

**Leur mémoire n'est pas mesurée** : rien n'est téléchargé. La marge est de 300 Mio sous le plafond. Les
commandes pour beko, **à l'ouverture de chaque palier, une fois `pyproject.toml` prêt** et pas avant :

```bash
uv lock
```

```bash
uv sync
```

---

## G. Les actions de la CI

Nos quatre versions déclarent Node.js 20. GitHub l'a retiré le 23/09/2026 et dit que les runners utilisent
Node.js 24 pour les actions JavaScript
([annonce](https://blog.github.com/changelog/2026-09-23-node-20-is-no-longer-available-in-github-actions/)).
Notre CI passe, donc les nôtres y tournent sans doute, mais **aucune page lue ne dit que cela durera**.

| Action | Aujourd'hui | Première en Node.js 24 | Proposée | Empreinte |
|---|---|---|---|---|
| `checkout` | v4.4.0 | v5.0.0 | **v7.0.1** (20/07/2026) | `3d3c42e5aac5ba805825da76410c181273ba90b1` |
| `cache` | v4.3.0 | v5.0.0 | **v6.1.0** (26/06/2026) | `55cc8345863c7cc4c66a329aec7e433d2d1c52a9` |
| `upload-artifact` | v4.6.2 | v6.0.0 | **v7.0.2** (07/10/2026) | `cf430e030ddbb5b0abf93d22962f4752f3646cd9` |
| `setup-uv` | v6.8.0 | v7.0.0 | **v10.4.2** (02/12/2026) | `36300bab3f61b84e19f32b6bd26b7897f3c7e951` |

`node24` est lu dans l'`action.yml` de chaque version proposée. **Les empreintes viennent des pages de
publication** : `git ls-remote` est réservé à l'IeC, à qui je demande de les confirmer.

**Ce qui change pour nous** :
- `setup-uv` : le nettoyage du cache avant sa sauvegarde n'est plus fait par défaut. J'écris
  `prune-cache: true` pour garder le comportement actuel ;
- `checkout` : le jeton n'est plus rangé dans `.git/config`, et les codes de forks sont refusés dans deux
  déclencheurs que nous n'utilisons pas ;
- `cache` et `upload-artifact` : rien, avec nos paramètres.

Les deux workflows sont touchés (`ci.yml`, `rejeu-pic.yml`).

---

## H. Les tests

| Ce qui est prouvé | Où |
|---|---|
| fiche, disponibilité, alternatives égales au gold entier, sur 30 CIS | `verifier` |
| changements du silver égaux aux fichiers d'événements | `verifier` |
| sources, dates et instant sur chaque réponse ; bornes ; refus ; troncatures | `verifier` |
| aucune lecture n'écrit (empreinte de tous les fichiers, avant et après) | `verifier` |
| lecture pendant une écriture, silver en retard sur les événements | `verifier` |
| API : `Host`, origine tierce, erreurs sans chemin, fichier OpenAPI | `verifier`, sans ouvrir de port |
| MCP : les deux voies du protocole, l'égalité avec l'API | `verifier`, en mémoire, plus deux processus `stdio` |
| LARIAM 250 mg, lu par les deux | `integration`, à la suite du test de la mission 11 |

Le silver de démo des tests existe déjà, bâti une fois par session. **Aucune exception à la garde réseau.**
J'attends **moins de deux minutes de plus** dans `verifier` (limite 15, tests à 9 min 14 s à la mission 11)
et moins de 30 s dans `integration` (limite 30, 18 min 40 s). C'est une estimation, à mesurer par palier.

---

## I. Le découpage

Les trois paliers de l'ordre me conviennent. Ce qui change :

| Palier | Contenu | Différence |
|---|---|---|
| 1 | le rangement, la couche de lecture, ses modèles et ses tests | fiche et état à une date fusionnés ; comptes et avertissements des changements |
| 2 | l'API ; verrou du groupe `api` | sans la recherche libre (B) |
| 3 | le MCP ; verrou du groupe `mcp` ; ADR 0015 ; documentation ; démonstration | aucune |

- **Le rangement** : un module `pharmaflux/memoire.py` pour `ru_maxrss` (quatre copies dans `src/`, une dans
  `infra/index/`), et les genres de passage dans `chaine/journal.py`.
- **La fraîcheur** lit l'instant de l'index dans Qdrant s'il répond en deux secondes, sinon « inconnu ».
- **Un push après le palier 1**, si l'IeC le juge utile : c'est le seul moyen d'essayer les quatre actions
  avant la PR, dont la CI doit être verte sans relance.

---

## Questions

| # | Pour | Question | Mon avis |
|---|---|---|---|
| 1 | beko, IeC | Montrer tous les changements, avec les comptes et l'avertissement de recul, sans filtrer le bruit ? | oui |
| 2 | IeC | La fenêtre connue va-t-elle jusqu'au dernier **relevé** réussi ? | oui |
| 3 | IeC | Fiche et état à une date : une seule lecture ? | oui |
| 4 | IeC | La fiche par le silver filtré et le code du gold, sans l'index ? | oui |
| 5 | IeC | La source ligne par ligne, rattachée par la couche de lecture ? | oui |
| 6 | IeC | L'instant servi s'arrête avant le premier événement non appliqué ? | oui |
| 7 | beko, IeC | La recherche libre remise à plus tard ? | oui |
| 8 | IeC | Le MCP importe la couche, avec six outils et 16 000 caractères au plus ? | oui |
| 9 | IeC | Les versions du F, et les groupes `api` et `mcp` inclus dans `dev` ? | oui |
| 10 | IeC | Confirmer les quatre empreintes, et un push après le palier 1 ? | oui |

## Signalements

- **Le recul de la source a aussi touché l'index du VPS** : bâti à la mise en service (15/11), il portait
  les données de janvier jusqu'au rattrapage du lot du 20/11. Ce lot de 5 200 médicaments, qui a fait tuer
  l'étape `index`, était sans doute ce retour en arrière. Le calcul a fait ce qu'il devait.
  Je propose de l'écrire dans `docs/donnees/`, et de décider hors de cette mission s'il faut une alerte à la collecte.
- **Rebâtir depuis l'archive demande plus de mémoire qu'avant.** `pharmaflux evenements` sur les deux mois a
  culminé à **570 Mio** sur le Mac (les présentations seules : 449), contre 118 à 143 Mo à la mission 03.
  Le plafond de l'unité du VPS est à 512 Mio. Les passages horaires ne sont pas concernés ; un
  `chaine remplir` le serait peut-être. Mesuré une fois, pas sous Linux, cause non cherchée.
- **Deux refus du garde-fou** : deux commandes de mesure écrivaient vers un chemin tenu par une variable, qu'il
  ne peut pas juger. Je les ai relancées avec des chemins écrits en entier, sous `data/m12/`.
- **Le Mac** : le rejeu des deux mois (60 s) et la construction de son silver (41 s) ont tourné sans que je
  l'annonce. `data/m12/` pèse 406 Mo. Je le garde pour les mesures des paliers, puis je l'efface.
