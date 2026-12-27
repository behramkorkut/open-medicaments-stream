# Mission 11 — conclusion sur le pic de mémoire du 09/12 (B)

## Synthèse

- **Le pic ne se reproduit pas.** Sur 80 processus neufs, le maximum va de 392 à 394 Mio. Aucun
  n'a été tué, et le pic du 09/12 était de 499 Mio.
- **Décision : ni la taille des lots ni le nombre de fils ne changent.** C'est la ligne « jamais »
  de la table du §0 B. La mesure du palier 2 reste dans le code.
- **La cause du 09/12 reste inconnue.** Le rejeu écarte, sur le runner, un pic qui viendrait à
  chaque fois des formes de lot de ce jour-là. Il n'écarte ni un pic rare, ni une cause propre au
  VPS, ni une cause hors du chargement et de l'encodage.
- **Si le pic revient**, le journal du VPS dira à quel moment, une fois la mission déposée.

**Rejeu** : run 52012694812, sur `4a1fc1c`, le 26/12/2026. **Questions pour l'IeC** : aucune.

## 1. Les mesures

Chaque ligne du tableau compte 20 processus neufs, sous les limites de l'unité du VPS (512 Mio sans
échange, un cœur de quota, `/proc` réduit). Le maximum est `ru_maxrss`, en Mio.

| Jeu | Fils | Avant le chargement | Après le chargement | Après le dernier appel | Tués |
|---|---|---|---|---|---|
| 09/12 (159 textes, 2 appels) | défaut | 171-172 | 392-394 | 392-394 | 0 |
| 04/12, témoin (294 textes, 6 appels) | défaut | 171-172 | 392-394 | 392-394 | 0 |
| 09/12 | 1 | 188-190 | 392-394 | 392-394 | 0 |
| 04/12, témoin | 1 | 189-190 | 393-394 | 393-394 | 0 |

- **Le maximum est atteint dès la fin du chargement.** Dans les 80 processus, aucun appel à
  l'encodeur ne l'élève, même d'un Mio.
- **Le 09/12 ne se distingue pas du témoin**, et un fil ne se distingue pas du réglage par défaut.
- Avec un fil, le niveau d'avant le chargement est plus haut de 17 Mio environ : le script importe
  alors ONNX Runtime plus tôt. Cela ne dit rien des fils.

## 2. La décision

| Changement envisagé | Décision | Pourquoi |
|---|---|---|
| charger le modèle autrement | non | 80 chargements entre 392 et 394 Mio, sans pic |
| réduire `LOT_TEXTES` | non | aucun appel n'élève le maximum |
| `intra_op_num_threads=1` | non | même maximum avec un fil |

Les deux derniers pourraient aussi changer un vecteur à la marge (ADR 0011). Sans effet mesuré,
rien ne le justifie.

## 3. Les limites

**Ce que « jamais » veut dire.** Un pic systématique, dû aux formes de lot, serait sorti 40 fois
sur 40. Un pic rare peut passer entre les mailles. Sur le VPS, il est venu 1 fois sur 17 mises à
jour. À cette fréquence, supposée constante et la même sur le runner :
- 40 processus sans pic (ceux du réglage par défaut) arriveraient encore 9 fois sur 100 ;
- 80 processus sans pic, moins d'une fois sur 100.

Une seule occurrence fixe très mal cette fréquence. Ces chiffres donnent un ordre de grandeur, pas
une preuve.

**Le runner n'est pas le VPS.**
- **Mesuré** : le maximum est de 392 à 394 Mio ici, contre 351 à 355 Mo sur le VPS pour les 16
  autres mises à jour, soit 335 à 339 Mio. Le runner est donc plus haut d'environ 55 Mio, alors
  que le script ne lit ni l'entrepôt, ni le cache, ni Qdrant.
- **Supposé, non vérifié** : l'écart viendrait du processeur (ONNX Runtime choisit ses noyaux de
  calcul et prépare les poids selon lui), du nombre de cœurs vus, ou de ce que le script garde en
  mémoire (les mots du jeu de démo). Rien ici ne les départage.
- **La conséquence** : ces 393 Mio ne prédisent pas le niveau du VPS.

**Le rejeu ne couvre qu'une partie de l'étape.** Il charge le modèle et encode. Il ne lit pas les
fragments, n'ouvre pas le cache et n'écrit pas dans Qdrant. Or les 499 Mio du 09/12 sont le maximum
du processus sur toute sa vie : ils n'ont jamais été situés.

**Les textes n'ont que les longueurs du 09/12**, pas leur contenu. Les formes de lot sont les mêmes.
Que la mémoire dépende des formes et non du contenu est une supposition raisonnable, non mesurée.

**Les appels sont masqués par le chargement.** Le maximum ne décroît jamais : on sait qu'aucun appel
ne dépasse 394 Mio, pas combien chacun prend.

## 4. Si le pic revient : quoi lire sur le VPS

Ces lignes n'existent qu'avec le code de cette mission, donc après son dépôt. beko les lit, puisque
le compte du codeur est fermé :

```bash
ssh vps1 'sudo journalctl --namespace=pharmaflux -u pharmaflux-chaine.service --since "AAAA-MM-JJ HH:MM" --until "AAAA-MM-JJ HH:MM" --no-pager | grep -E "mise à jour|résident maximal"'
```

**Le seuil** : « résident maximal : processus principal » au-dessus de 450 Mio. Puis on cherche la
**première** ligne où « maximum » saute :

| Le maximum saute à la ligne… | Le pic est… | Ce qu'on en ferait |
|---|---|---|
| « mise à jour, modèle chargé » | au chargement, ou avant lui (lecture de l'état et des premiers fragments) | étudier les options de session |
| « mise à jour, encodage » | dans l'appel qui précède cette ligne | relever les longueurs de ces textes, les rejouer, puis étudier `LOT_TEXTES` |
| « mise à jour, écriture » | dans l'écriture, modèle rendu | étudier `LOT_POINTS` et la lecture du cache |
| « résident maximal » seulement | après la dernière ligne d'avancée | étudier la fin de l'étape |

- **Si le processus est tué**, « résident maximal » manque. La dernière ligne d'avancée dit alors ce
  qui était déjà fait.
- **À noter aussi** : le « résident » courant de la même ligne (un pic passager redescend, une fuite
  non), si le passage suivant réussit sur les mêmes textes, et ce qui tournait alors sur la machine.
- **Le rejeu reste disponible** : `rejeu-pic.yml`, avec de nouvelles longueurs dans
  `infra/index/pic-0912-longueurs.json`.
- Tout changement des lots ou des fils reste une question à l'IeC (addendum 1).

## Vérifications

Les 80 lignes de l'artefact `rejeu-pic.jsonl` ont été relues par un script, et non reprises du
résumé du run : 20 par jeu et par réglage, aucune en erreur. L'artefact est hors de git
(`data/m11/rejeu-pic/`), et GitHub le garde 30 jours ; le tableau ci-dessus en est la trace. Je n'ai
pas lu le journal du run, réservé à beko et à l'IeC. Aucun code ne change dans ce commit.
