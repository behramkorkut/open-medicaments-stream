# Mission 10 — observation de la chaîne en service

> Tenu pendant l'observation, du 15/11 au 11/12/2026. Les sections sont dans l'ordre où elles ont
> été écrites ; chacune porte sa période.

## Synthèse

**La chaîne tourne seule depuis le 15/11 à 19:17 UTC.** Au 11/12 à 21:18 UTC : 627 passages horaires
et 28 vérifications, celle de la mise en service comprise. Cinq passages ont échoué, tous le 20/11 ; les autres sont complets.

- **Première observation, jusqu'au 24/11 à 14:31:48 UTC** (`f35d797`, puis `b855b19`) : 212 passages
  et 11 vérifications, dont celle de la mise en service et celle d'après le dépôt du 24/11 (14:25:24).
  - Le redémarrage du 16/11 est rattrapé sans geste.
  - Le 20/11, le lot de la semaine (5 200 CIS) fait tuer l'étape `index` cinq fois, à 512 Mio. Le
    sixième passage finit seul (`incident-index-20-11.md`). Le palier 4 borne les lots.
- **Seconde observation, du 24/11 à 14:31:48 au 11/12** (`b855b19`) : 415 passages et
  17 vérifications, tous complets, aucune mort.
  - **La preuve demandée** : le lot du 01/12, 1 478 CIS, passe en une fois, avec l'étape `index` à
    429 Mio.
  - **La réserve** : le 09/12, l'étape `index` monte à 499 Mio pour 104 CIS, à 13 Mio du plafond.
    La cause n'est pas trouvée (`pic-index-09-12.md`). L'IeC reporte la suite à la mission 11.
- **La fraîcheur** : 22 passages porteurs, un délai médian de 60,5 s et un maximum de 18 253 s
  (20/11). La cible de 60 s n'est pas tenue.
- **La mémoire** : 1 662,5 Mio au plus en additionnant les pics, sous les 2 Go permis.
- **Le Mac est au repos.**

## Le premier passage horaire (15/11)

Parti à 19:17:29 UTC, à la fin de la collecte de 19:17 : complet, code 0, 33,0 s. Aucun
processus tué, aucun signalement, aucune collection orpheline. Le témoin des formats est écrit
(`par: passage`, commit `f35d797`).

| étape | code | durée | résident | pic du groupe |
|---|---|---|---|---|
| `evenements --reprendre` | 0 | 9,6 s | 107 Mo | 125 Mo |
| `schemas enregistrer` | 0 | 1,0 s | 59 Mo | 125 Mo |
| `publier --reprendre` | 0 | 2,0 s | 64 Mo | 317 Mo |
| `silver consommer` | 0 | 2,9 s | 190 Mo | 467 Mo |
| `index mettre-a-jour` | 0 | 17,3 s | 414 Mo | 512 Mo |

Pour l'étape `index`, le détail du résident est le suivant : encodage 351 Mo, et sous-processus des
fragments 434 Mo. Le passage a rattrapé deux jours, du 13/11 00:17 au 15/11 00:17 :
- 4 CIS touchés ;
- 2 fragments remplacés, 2 retirés, 11 inchangés ;
- 2 fragments encodés, pour 75 603 au total.

Le passage à vide dure 33 s, sous la minute : pas de court-circuit.

**De 404 à 434 Mo : deux unités, et `mettre-a-jour` au lieu de `construire`.**
- **Les unités.** Le journal compte en Mio (`resident_mo`, 2²⁰ octets ; `chaine/etapes.py`).
  La ligne « résident maximal » de la commande `index` compte en Mo décimaux (10⁶ octets ;
  `cli.py`, `_resident_max`). Les deux mesurent le même processus, celui des fragments : le
  `wait4` de l'étape rend le plus gros résident de l'arbre.
  - 386 Mio = 404 Mo, au remplissage ;
  - 414 Mio = 434 Mo, à ce passage ;
  - 432 Mio = 453 Mo, le plus haut du 15/11 au 19/11.
- **Le seuil d'alerte de 450 Mo se lit en Mio**, comme tout le journal. Du 15/11 au 19/11, il n'a
  pas été franchi : 432 Mio au plus. Il l'a été ensuite, le 20/11 (514-515 Mio, cinq morts) et le
  09/12 (499 Mio, sans mort). La ligne de la commande, au-dessus de 450 à plusieurs passages,
  n'est pas un franchissement.
- **L'écart vrai** est de 386 à 414-432 Mio. Il vient de `mettre-a-jour`, non du rattrapage :
  - un passage à vide, sans rien à rattraper, monte aussi à 424 Mio en moyenne (61 passages) ;
  - `construire` calcule les fragments à un seul instant. `mettre-a-jour` calcule aussi les CIS
    touchés entre deux instants (`index/changements.py`) : l'état du silver à `t0` et à `t1`,
    pour les liens vers les avis, et le manifeste HAS en entier ;
  - le résident ne dérive pas au fil des jours (414 le 15/11, 423 en moyenne le 19/11).
- **À proposer pour la mission 11** : une seule unité dans la ligne de la commande (Mio), pour
  qu'on ne lise plus deux chiffres pour un processus.

## Le déclenchement (journal système, relevé par beko)

Le journal système du 15/11, de 19:16 à 19:19 UTC, nom d'hôte retiré :

```text
19:17:29 systemd[1]: pharmaflux-collecte.service: Deactivated successfully.
19:17:29 systemd[1]: pharmaflux-collecte.service: Consumed 2.793s CPU time over 27.780s wall clock time, 104.3M memory peak.
19:17:29 systemd[1]: pharmaflux-collecte.service: Triggering OnSuccess= dependencies.
19:17:29 systemd[1]: pharmaflux-chaine.service: multiple trigger source candidates for exit status propagation (pharmaflux-collecte.service, pharmaflux-collecte.service), skipping.
19:17:29 systemd[1]: Starting pharmaflux-chaine.service - Pharmaflux : passage horaire de la chaîne (de l'archive à l'index)...
19:18:02 systemd[1]: pharmaflux-chaine.service: Consumed 32.225s CPU time over 33.798s wall clock time, 512M memory peak.
```

- La collecte lance bien la chaîne, par `OnSuccess=`.
- La collecte a un pic de 104,3 Mio, déclencheur compris.

## Les écarts

1. **Le déclencheur est `null`.**
   - Selon `systemd.exec`, les variables `MONITOR_*` existent depuis la version 251. Elles ne vont qu'aux
     `ExecStart=` et `ExecStartPre=` d'un service lancé par `OnSuccess=` ou `OnFailure=`. Elles ne sont
     pas passées quand plusieurs services prennent la même unité pour handler.
   - Le complément de la collecte déclare `pharmaflux-chaine.service` deux fois, une par
     `OnSuccess=` et une par `OnFailure=`. systemd compte donc deux déclencheurs, la même collecte
     deux fois : c'est la ligne « multiple trigger source candidates … skipping » ci-dessus. Il ne
     passe alors aucune variable.
   - Rien ne dépend de ce champ dans la chaîne ; il n'est qu'informatif.
   - **Correctif proposé, après l'observation** : à trancher par l'IeC. Deux pistes :
     - ne plus lire `MONITOR_*`, et retirer le champ ;
     - un handler par résultat, par exemple une unité modèle `pharmaflux-chaine@.service`
       lancée en `@succes` ou en `@echec`. Cela touche des fichiers que root lit.

## Les relevés de beko

**Au début de l'observation** (15/11, vers 19:30 UTC) :

| | `docker stats` | `memory.peak` | anon | file | max | oom_kill |
|---|---|---|---|---|---|---|
| Redpanda | 227,1 MiB | 257 257 472 (245,3 Mio) | 220,7 Mio | 9,9 Mio | 0 | 0 |
| Qdrant | 178,6 MiB | 539 193 344 (514,2 Mio) | 47,2 Mio | 327,8 Mio | 5 981 | 0 |

- Le compteur `max` de Qdrant n'a pas bougé depuis le matin : la mise à jour de l'index n'a pas
  poussé Qdrant contre son plafond.
- La somme des pics reste sous 2 Gio : 245,3 + 514,2 + 512 (chaîne) + 104,3 (collecte) =
  1 375,8 Mio.

**Après le redémarrage** (relevés de beko, 17/11 vers 14:13 UTC ; fichier de l'IeC
`docs/relectures/mission-10/releves-apres-redemarrage.md`, commité tel quel) :
- beko a redémarré le VPS-1 le 16/11 à 19:31 UTC, entre deux passages. Les deux conteneurs sont
  revenus seuls (`healthy`), et les minuteurs de la collecte et de la vérification sont en place.
- Le premier passage après le redémarrage est parti le 16/11 à 20:17:30 UTC. Il est complet, en
  code 0 et en 25,3 s, avec l'étape `index` à 377 Mio. Personne n'a rien relancé : aucun
  `start`, aucun `reset-failed`.

| | `docker stats` | `memory.peak` | anon | file | max | oom_kill |
|---|---|---|---|---|---|---|
| Redpanda | 224,2 MiB | 486 785 024 (464,2 Mio) | 219,7 Mio | 228,3 Mio | 0 | 0 |
| Qdrant | 86,17 MiB | 493 264 896 (470,4 Mio) | 47,2 Mio | 404,7 Mio | 0 | 0 |

- Les compteurs sont repartis de zéro au redémarrage : ces pics comptent depuis le 16/11 à
  19:31 UTC.
- Le résident propre (`anon`) n'a pas bougé : Redpanda 220,7 → 219,7 Mio, Qdrant 47,2 → 47,2 Mio.
- Le pic de Redpanda passe de 245,3 à 464,2 Mio, par le seul cache (`file` 9,9 → 228,3 Mio). Il
  reste loin de son plafond de 1 Gio, `max` à 0. Hypothèse à vérifier : la relecture de ses
  segments au démarrage.
- Qdrant monte à 470,4 Mio, dont 404,7 de cache, sous son plafond de 512. Son `max` est à 0.
- La somme des pics reste sous 2 Gio : 464,2 + 470,4 + 512 (chaîne) + 104,3 (collecte) =
  1 550,9 Mio.

**À la fin** : voir « La fin de la première observation » et « La fin de la seconde observation ».

## Le journal des passages, du 15/11 19:17 au 19/11 21:17 UTC

Lu le 19/11 vers 22:00 UTC (`passages.jsonl` et `chaine etat --format json`, par
`pharmaflux-vps`, en lecture).

- **99 passages horaires**, tous complets, en code 0. Aucun signalement, aucun processus tué
  (`morts_par_memoire` 0 partout).
- **5 vérifications** : celle de la mise en service (18:47 le 15/11) et les quatre de 03:40, du
  16/11 au 19/11. Toutes complètes, en code 0, de 239,8 à 280,3 s.
- Un passage dure de 24,8 à 40,8 s. Le plus long porte trois archives (18/11 00:17).
- L'étape `index` monte de 377 à 432 Mio, sous le seuil de 450. Le groupe touche 512 Mo à
  chaque passage, par le cache.
- `chaine etat`, le 19/11 à 21:17 UTC : `à jour`, dérivé bâti par `f35d797`, formats conformes,
  aucune collection orpheline, aucune erreur, 22,2 Gio libres sur 37,6.

## Les archives arrivées depuis la mise en service

D'après `chaine etat --format json` (`fraicheur.archives`). Le délai court de `fin` dans le
manifeste à la fin de l'étape `index` ; l'attente est celle de la fin de la collecte.

| passage | archive | empreinte | nature | attente | délai | dont `index` |
|---|---|---|---|---|---|---|
| 16/11 00:17 | page de téléchargement | `a30d5cf24627` | sans bilan | 30 s | 66 s | 20,0 s |
| 16/11 00:17 | `CIS_CIP_bdpm` | `ac7c48b6fe77` | **porteuse** | 25 s | 61 s | 20,0 s |
| 16/11 00:17 | `CIS_InfoImportantes` | `0ccfbf8f6b6c` | **porteuse** | 5 s | 41 s | 20,0 s |
| 17/11 00:17 | page de téléchargement | `de3224986087` | sans bilan | 30 s | 63 s | 18,3 s |
| 17/11 00:17 | `CIS_CIP_bdpm` | `5ce81e83d922` | **porteuse** | 26 s | 59 s | 18,3 s |
| 17/11 09:17 | `CIS_InfoImportantes` | `e3b0c44298fc` | écartée | 1 s | 30 s | 15,4 s |
| 17/11 10:17 | `CIS_InfoImportantes` | `0ccfbf8f6b6c` | sans événement | 1 s | 28 s | 13,6 s |
| 17/11 14:17 | `CIS_InfoImportantes` | `e3b0c44298fc` | écartée | 2 s | 31 s | 15,0 s |
| 17/11 16:17 | `CIS_InfoImportantes` | `0ccfbf8f6b6c` | sans événement | 1 s | 29 s | 13,5 s |
| 18/11 00:17 | page de téléchargement | `d3b0131dc905` | sans bilan | 29 s | 70 s | 24,3 s |
| 18/11 00:17 | `CIS_CIP_bdpm` | `a187002fde55` | **porteuse** | 24 s | 65 s | 24,3 s |
| 18/11 00:17 | `CIS_InfoImportantes` | `d83a0949d6c0` | **porteuse** | 5 s | 46 s | 24,3 s |
| 19/11 00:18 | page de téléchargement | `acb941308443` | sans bilan | 89 s | 120 s | 16,1 s |
| 19/11 00:18 | `CIS_CIP_bdpm` | `375d32acdcc1` | **porteuse** | 84 s | 115 s | 16,1 s |
| 19/11 08:17 | `CIS_InfoImportantes` | `e3b0c44298fc` | écartée | 1 s | 26 s | 13,2 s |
| 19/11 09:17 | `CIS_InfoImportantes` | `d83a0949d6c0` | sans événement | 1 s | 29 s | 14,7 s |
| 19/11 15:17 | `CIS_InfoImportantes` | `e3b0c44298fc` | écartée | 1 s | 28 s | 14,2 s |
| 19/11 16:17 | `CIS_InfoImportantes` | `d83a0949d6c0` | sans événement | 1 s | 30 s | 14,5 s |

**Le fichier vide, quatre fois.**
- `e3b0c44298fc…` est le SHA-256 de zéro octet : la BDPM a servi `CIS_InfoImportantes` vide, le
  17/11 à 09:17 et 14:17, puis le 19/11 à 08:17 et 15:17.
- Chaque fois, `evenements` l'a **écartée** : c'est le garde-fou de volume de l'ADR 0006, en
  service sur un cas réel. Rien n'est parti sur le bus, ni dans le silver, ni dans l'index.
- Le passage suivant a archivé le fichier revenu, avec l'empreinte d'avant (`0ccfbf8f6b6c`
  le 17/11, `d83a0949d6c0` le 19/11). Il est **sans événement** : le contenu est celui que le
  silver connaît déjà.
- Le passage n'a pas échoué pour autant : un fichier écarté n'est pas un échec de la chaîne.

**Les pages de téléchargement** n'ont pas de bilan d'événements : la collecte les archive pour
trouver les fichiers, `evenements` ne les lit pas.

## La fraîcheur, du 15/11 au 19/11

Les chiffres de toute l'observation sont dans « La fin de la seconde observation ».

**Quatre passages porteurs sur cinq**, sans lot du mardi : le 17/11 n'en a pas eu. Le deuxième
mardi qui suit la mise en service est le 24/11 (addendum 1, question 23).

| passage | archives porteuses | délai | `evenements` | `schemas` | `publier` | `silver` | `index` |
|---|---|---|---|---|---|---|---|
| 16/11 00:17 | 2 | 61 s | 10,4 s | 0,9 s | 1,9 s | 3,4 s | 20,0 s |
| 17/11 00:17 | 1 | 59 s | 9,0 s | 0,9 s | 1,7 s | 2,4 s | 18,3 s |
| 18/11 00:17 | 2 | 65 s | 10,4 s | 0,9 s | 1,7 s | 3,2 s | 24,3 s |
| 19/11 00:18 | 1 | 115 s | 9,1 s | 0,9 s | 1,7 s | 2,9 s | 16,1 s |

Médian 63 s, maximum 115 s. Pas de p95 : il attend vingt valeurs.

Le résident des fragments, par passage porteur : 429, 422, 423 et 409 Mio.

**Ce qui ferait tenir 60 s.** Le délai d'un passage porteur se partage en trois :
1. **L'attente de la fin de la collecte : 24 à 26 s, et 84 s le 19/11.**
   - `CIS_CIP_bdpm` arrive tôt dans le passage de collecte, qui continue ensuite.
   - Le 19/11, la collecte a duré environ 90 s au lieu de 30 : la chaîne est partie à 00:18:35.
     Je n'ai pas le journal de la collecte pour dire pourquoi ; beko peut le lire.
   - C'est le plus gros levier, et il ne dépend pas de la chaîne : il faudrait la déclencher
     archive par archive, ce qui change la collecte, hors du périmètre de la mission.
2. **L'étape `index` : 16 à 24 s**, dont environ 14 s de coût fixe : un passage à vide y
   passe 14,2 s en moyenne. Ce coût vient surtout du sous-processus des fragments, qui relit le
   silver à deux instants. Un court-circuit quand le silver n'a rien reçu ne touche pas les
   passages porteurs ; un calcul des CIS touchés plus léger, si.
3. **Le reste** (`evenements` à `silver`) : environ 15 s.

Sans l'attente, le délai des quatre passages tombe entre 31 et 41 s. Avec l'attente habituelle de
25 s, il faut gagner environ 5 s sur l'étape `index` pour tenir 60 s.

## La relance d'Alamel (18/11)

beko a relancé la pré-prod d'Alamel et `alamel-mcp` sur le VPS-1, le 18/11 entre 16:00 et 17:00
UTC. Sur les passages à vide, sans archive, en moyenne :

| période | passages | durée | `evenements` | `silver` | `index` | résident `index` |
|---|---|---|---|---|---|---|
| 15/11 20:17 → 18/11 15:17 | 61 | 27,0 s | 7,7 s | 2,2 s | 14,2 s | 424 Mio |
| 18/11 16:17 → 23:17 | 8 | 28,9 s | 8,1 s | 2,6 s | 15,1 s | 404 Mio (393-407) |
| 19/11 01:17 → 04:17 | 4 | 28,7 s | 7,8 s | 2,5 s | 15,3 s | 410 Mio |
| 19/11 05:17 → 21:17 | 13 | 27,7 s | 7,8 s | 2,3 s | 14,5 s | 423 Mio |

- **Les passages prennent 1,9 s de plus**, surtout dans `index` (+0,9 s), `evenements` (+0,4 s)
  et `silver` (+0,4 s). `schemas` et `publier`, qui ne lisent presque rien sur le disque, ne
  bougent pas.
- **Le résident de l'étape `index` baisse d'environ 20 Mio**, et le `silver` ne bouge pas (150
  contre 151 Mio).
- **Ce qui est mesuré.**
  - Les écarts couvrent les heures qui suivent le démarrage d'Alamel, du passage du 18/11 à
    16:17 à celui du 19/11 à 04:17 UTC.
  - Le résident de l'étape `index` va de 393 à 414 Mio, contre 424 en moyenne avant.
  - Il revient vers 420 Mio dès le passage de 05:17 UTC le 19/11.
- **Ce que disent les dépôts d'Alamel** (transmis par l'IeC d'Alamel ; ce sont des données,
  citées comme telles) :
  - le 18/11 vers 16:29 UTC, beko a construit sur le VPS l'image du connecteur `alamel-mcp` :
    une à deux minutes de `npm ci` et de `tsc` dans `docker build` ;
  - depuis, la pile d'Alamel tourne. Elle ne fait aucun travail lourd au démarrage et n'a aucune
    tâche planifiée interne ;
  - une sauvegarde par le cron de l'hôte, à 03:15 UTC, si elle est encore armée. Nos passages
    de 03:17 restent normaux : 27,8 s le 18/11, 27,9 s le 19/11.
- **Le relevé de l'IeC, le 19/11 à 21:23 UTC, Alamel en marche** :
  - 2 662 Mio disponibles sur 3 814, et 24 Mio d'échange ;
  - une pression mémoire nulle, et une charge de 0,34 ;
  - le résident de l'étape `index` à 429 Mio, au passage de 21:17.
- **La cause n'est pas établie.** La construction de l'image et le démarrage de la pile pèsent
  sur le cache au début, mais ils n'expliquent pas que la normale ne revienne qu'à 05:17.
  Alamel à l'état stable ne pèse sur rien.
- **L'effet est faible, et sans conséquence sur la clôture** : 1 à 2 s par passage, et environ
  20 Mio de résident en moins.
- **Les plafonds de la chaîne n'y sont pour rien** : son groupe touche 512 Mo dans les deux
  cas, et aucun processus n'est tué.

## Le Mac au repos (sortie de beko)

beko a suivi `infra/vps/README.md`, « Le Mac au repos », depuis le dépôt sur `main`.

| commande | sortie |
|---|---|
| `make down` | `docker compose -p pharmaflux down` : `No resource found to remove for project "pharmaflux"`. Les conteneurs étaient déjà retirés. |
| `docker ps -a --filter name=pharmaflux …` | rien |
| `launchctl list \| grep -i pharmaflux` | rien |
| `ls ~/Library/LaunchAgents \| grep -i pharmaflux` | rien |
| `pgrep -fl 'pharmaflux\|redpanda\|qdrant'` | deux lignes, pour une même session de Claude Code (PID 67916 et 67917) : son lanceur et le processus `claude`. Elles sortent parce que la ligne de commande porte `--add-dir=…/pharmaflux`. Aucun processus de Pharmaflux. |
| `docker volume ls --filter name=pharmaflux` | `pharmaflux-qdrant` et `pharmaflux-redpanda` : les volumes restent |

**Aucun conteneur, aucune tâche planifiée et aucun processus de Pharmaflux ne tournent sur le
Mac.** C'est le dernier critère de la clôture.

**La note de la procédure est précisée**, et `pgrep -fl` reste. Une ligne qui porte
`--add-dir=…/pharmaflux` ne compte pas ; un interprète qui lance `…/bin/pharmaflux` compte. Sur
macOS, un script lancé par son shebang porte le nom de l'interprète : `pgrep -l` ne le verrait
pas (vérifié par l'IeC).

## Le palier 4 en service (24/11)

- **La CI de `b855b19`**, exécution `45409153646`, lue par l'IeC :
  - `verifier` : 1043 tests passent et 19 sautent, sans modèle ni services ;
  - `integration` : 14 tests d'intégration passent ;
  - « Le vrai modèle » : 5 tests passent, aucun ne saute, dont `test_index_maj_bornes.py:227`.
- **Le dépôt** :
  - `git archive` et `uv sync`, finis à 14:12:58 UTC ;
  - bascule sous le verrou à 14:13:03 (`bascule -> 0`) ;
  - les deux `find` ne rendent rien ;
  - `VERSION` vaut `b855b19787695a8b3663f8ccd6600991e055c3ad`.
- **Le premier passage sur `b855b19`**, à 14:17:52 : complet, en 31,9 s. L'étape `index` prend
  17,6 s pour 381 Mio, et porte la ligne « mise à jour, encodage : CIS 0/0 ; … ; résident
  118 Mio ».
  - Remarque de l'IeC : chaque passage porte désormais cette ligne, même à vide. C'est attendu.
  - Autre remarque : la dernière ligne d'encodage s'écrit deux fois quand le nombre de fragments
    est un multiple de 256.
- **La vérification d'après le dépôt**, lancée par beko à 14:25:24 : `Result=success`,
  `ExecMainStatus=0`, en 304,5 s.
  - `verifier-bus` : 32,7 s.
  - `silver verifier` : 104 archives sur 104 conformes.
  - `index verifier` : conforme, cosinus compris, en 130,6 s, pour 419 Mio.
- **`chaine etat`** : « à jour ; code b855b19, dérivé bâti par f35d797 », formats conformes. Le
  témoin garde le commit qui a bâti le dérivé, ce qui est attendu puisque le format ne change pas.
- **`eecc9f3` est retiré** à 14:31:48 UTC. Restent `f35d797` et `b855b19`.

## La seconde observation (depuis le 24/11 à 14:31:48 UTC)

- **48 heures sans intervention**, jusqu'au 26/11 à 14:31:48 UTC.
- **La preuve** : un lot d'au moins 1 000 CIS, passé en un seul passage, sans étape tuée, avec un
  résident de l'étape `index` sous 450 Mio, et ses lignes d'avancée dans le journal.
- **Au moins trois passages porteurs** sur `b855b19`.
- **La borne** : le 08/12. Au-delà, l'IeC décide sur pièces.

## La fin de la première observation (relevés de beko, 29/11 vers 22 h UTC)

Fichier de l'IeC, `docs/relectures/mission-10/releves-fin-premiere-observation.md`, commité tel
quel. Les relevés étaient prévus le 25/11 : les compteurs couvrent donc la période jusqu'au
29/11.

**Les cinq morts du 20/11, vues par le noyau**

| mort (noyau) | passage | `anon-rss` | `file-rss` | somme | résident noté par la chaîne |
|---|---|---|---|---|---|
| 10:22:00 | 10:17:31 | 471,8 Mio | 42,3 Mio | 514,1 Mio | 514 Mio |
| 11:35:17 | 11:17:30 | 472,9 Mio | 42,4 Mio | 515,3 Mio | 515 Mio |
| 12:22:27 | 12:17:30 | 472,5 Mio | 42,6 Mio | 515,1 Mio | 515 Mio |
| 13:21:26 | 13:17:30 | 472,4 Mio | 42,5 Mio | 514,9 Mio | 514 Mio |
| 14:22:43 | 14:18:38 | 472,5 Mio | 42,4 Mio | 514,9 Mio | 514 Mio |

- **C'est le plafond de l'unité qui a tué.** Le noyau note `CONSTRAINT_MEMCG`, pour
  `/system.slice/pharmaflux-chaine.service`. Le processus tué est un `python` de l'unité, avec un
  `oom_score_adj` de 500.
- **C'est le processus principal de `index mettre-a-jour`.** Sa mémoire est surtout anonyme.
  `anon-rss` et `file-rss` font ensemble le résident que la chaîne a noté.
- **systemd** l'écrit cinq fois : « The kernel OOM killer killed some processes in this unit »,
  puis « Failed with result 'exit-code' ». C'est le comportement attendu avec
  `OOMPolicy=continue`.
- **Aucune autre mort** du 15/11 à 19:00 UTC jusqu'au 29/11.

**Les conteneurs.** Ils sont `Up 13 days (healthy)`, sans redémarrage depuis le 16/11.

| | `docker stats` | `memory.peak` | anon | file | max | oom_kill |
|---|---|---|---|---|---|---|
| Redpanda | 192,8 MiB | 489 070 592 (466,4 Mio) | 167,6 Mio | 133,6 Mio | 0 | 0 |
| Qdrant | 43,22 MiB | 536 870 912 (512,0 Mio) | 27,0 Mio | 251,0 Mio | 4 523 | 0 |

- **Qdrant a atteint son plafond de 512 Mio**, et son compteur `max` est passé de 0 (17/11) à
  4 523. Le noyau a repris le cache des segments, et Qdrant n'a jamais été tué. Sa mémoire
  anonyme est de 27 Mio.
  - Le compteur ne dit pas de quand date ce plafond. Deux causes sont possibles : le lot du
    20/11, ou les vérifications de chaque nuit.
  - On le relit à la fin de la seconde observation. S'il a grandi sans gros lot, ce sont les
    vérifications.
- **La collecte** monte à 166,6 Mio au plus sur la période (104,3 Mio le 17/11), sous son plafond
  de 256 Mio.
- **La somme des 2 Go, mesurée comme au point B** : 466,4 + 512,0 + 512 (chaîne) + 166,6 (collecte)
  = 1 657,0 Mio, sous 2 048. C'est une borne haute : les quatre pics ne tombent pas au même
  moment.

**La première observation est close** :
- 48 heures sans intervention, redémarrage compris ;
- six passages porteurs, et le lot de la semaine, arrivé le vendredi 20/11 et passé sans geste
  de personne ;
- des vérifications conformes chaque nuit ;
- 1 657,0 Mio au plus, sur les 2 048 permis ;
- le Mac au repos.

**La seconde observation, au 29/11 à 22:00 UTC** (lue par l'IeC) :
- 127 passages et 5 vérifications sur `b855b19`, tous complets ;
- les 48 heures sans intervention atteintes le 26/11 à 14:31:48 UTC ;
- trois passages porteurs (nuits du 25, du 26 et du 29/11, `CIS_CIP_bdpm`), avec un délai de 57 à
  58 s, et l'étape `index` à 435 Mio au plus ;
- aucun lot d'au moins 1 000 CIS. La borne est le 08/12.

## La fin de la seconde observation (11/12)

Fichier de l'IeC, `docs/relectures/mission-10/releves-fin-seconde-observation.md`, commité tel quel.
J'ai relu le journal des passages et `chaine etat --format json` le 11/12 au soir, en lecture.

**Le lot du 01/12, la preuve de l'addendum 3.** Passage de 16:17:32 UTC, complet, en 431,3 s :
- 1 478 CIS touchés, tous par une version ; 5 503 fragments calculés ;
- 1 220 textes encodés, 2 028 points écrits, 129 retirés ;
- étape `index` : 406,1 s et 429 Mio, aucune mort ;
- les lignes d'avancée sont au journal : 295 Mio pendant l'encodage, 207 à 211 Mio pendant
  l'écriture.

Ce lot est plus petit que celui du 20/11 (5 200 CIS) : il ne prouve rien au-delà de sa taille.

**Les passages**, du 24/11 à 14:31:48 au 11/12 à 21:18 UTC :
- 415 passages et 17 vérifications, tous complets, en code 0, sans signalement ;
- un passage dure de 27,8 à 431,3 s, 30,8 s en médiane ; une vérification, de 283,2 à 383,5 s ;
- l'étape `index` reste à 436 Mio au plus, sauf le 09/12 ;
- les 48 heures sans intervention sont atteintes le 26/11 à 14:31:48 UTC.

**Le redémarrage du 09/12.** beko a redémarré le VPS, revenu à 01:25:44 UTC, entre deux passages. Les
conteneurs, le filtre de sortie et les minuteurs sont revenus seuls, et la vérification de 03:40
est conforme.

**La fraîcheur de toute l'observation** (`chaine etat`, délai de la plus ancienne archive porteuse
du passage) : 22 passages porteurs depuis le 15/11, médiane 60,5 s, p95 15 583 s, maximum 18 253 s.
- Le p95 est tiré par le 20/11 : sur 22 valeurs, il n'a pas de sens propre.
- Sur `b855b19`, 16 passages porteurs : médiane 59,5 s, de 55 à 118 s, sauf le lot du 01/12, à
  455 s. La mise à jour du 03/12 à 10:17 n'est pas dans ce compte (point suivant).
- **Le garde-fou de volume a attendu une fois**, le 03/12 : la disponibilité avait perdu 1,4 % de
  ses lignes. Le passage suivant l'a confirmée, pour un délai de 3 665 s relevé par l'IeC. C'est
  le comportement voulu.
- **`CIS_InfoImportantes` servi vide** : 23 fois depuis le 15/11, écarté chaque fois.

**La mémoire** (relevés de beko du 09/12, avant le redémarrage ; compteurs depuis le 16/11) :

| | `docker stats` | `memory.peak` | anon | file | max | oom_kill |
|---|---|---|---|---|---|---|
| Redpanda | 161 MiB | 466,4 Mio | 133,1 Mio | 162,6 Mio | 0 | 0 |
| Qdrant | 27,43 MiB | 512,0 Mio | 17,1 Mio | 76,5 Mio | 4 523 | 0 |

- **Qdrant** : son compteur `max` n'a pas bougé du 29/11 au 09/12. Ni les vérifications de chaque
  nuit ni le lot du 01/12 ne l'ont poussé contre son plafond sur cette période. Il l'a touché entre
  le 17/11 et le 29/11, probablement au lot du 20/11, sans preuve.
- **La somme des pics** : 466,4 + 512 + 512 (chaîne) + 172,1 (collecte) = **1 662,5 Mio**, sous 2 048.
- **Aucune mort** depuis celles du 20/11.

**Le pic du 09/12 à 00:17 UTC.** L'étape `index` monte à 499 Mio, pour 104 CIS et 159 textes encodés.
- C'est le processus principal. Le seuil de 450 Mio est franchi, à 13 Mio du plafond, sans mort.
- La cause n'est pas trouvée, et le pic n'est pas situé dans la vie du processus. L'essai sur le Mac
  a été arrêté avant toute mesure.
- Le détail est dans `pic-index-09-12.md`. **Décision de l'IeC** : report à la mission 11. Elle tombe
  si un second passage dépasse 450 Mio avant la fusion.
