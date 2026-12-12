# Mission 10 — contrôle du palier 4 (IeC)

**Commit contrôlé** : `b855b19787695a8b3663f8ccd6600991e055c3ad` · **Date** : 24/11/2026

**Verdict : accepté, sans retouche.** L'écart du rapport est accepté tel quel (plus bas). Le
dépôt peut se faire dès que la CI de la PR est verte.

## Ce que l'IeC a vérifié

**Le code** (`index/construction.py`, `cli.py`), lu ligne à ligne contre l'addendum 3 :
- `vise` est écrit d'abord, et l'instant à la fin, comme avant.
- `_encoder_d_abord` lit les fragments en flux. Il passe par `vecteurs_de` par lots de
  `LOT_TEXTES`, et chaque lot est validé au cache avant le suivant.
- `encodeur.liberer()` est appelé avant la première écriture.
- `_remplacer` ne reçoit plus l'encodeur. `_du_cache` refuse un texte absent du cache, ce qui
  donne `IndexRefuse`, donc le code 2. Le modèle ne peut donc pas se recharger pendant
  l'écriture.
- Les écritures et les retraits partent par requêtes de `LOT_POINTS` points au plus. Les
  retraits viennent après toutes les écritures du lot : un CIS n'est jamais vide.
- Ce qui reste en mémoire est borné par 256 textes, 256 CIS ou 256 points. Seuls les ensembles
  de codes CIS grandissent avec le lot de la BDPM.
- **La ligne d'avancée** porte le résident courant (`/proc/self/statm`). La chaîne en garde les
  12 dernières (`LIGNES_GARDEES`).

**Ce qui part sur le VPS.** `git diff --stat f35d797 b855b19 -- src` ne touche que
`index/construction.py` et `cli.py`.
- `uv.lock` et `pyproject.toml` ne changent pas : `uv sync` ne télécharge rien de neuf.
- Rien du format de l'index ne change, et le témoin des formats reste valable.
- Aucune unité ne change, ni aucun fichier que root lit.

**Les tests**, relancés par l'IeC sur `b855b19` : `test_index_maj_bornes.py`,
`test_index_maj.py` et `test_index_tranches.py`.
- 24 passent, aucun n'est sauté, en 177 s. Le test `modele` a chargé e5.
- `ruff check` est propre sur `construction.py` et sur le test neuf, et `mypy src` aussi
  (101 fichiers).
- Les tests neufs vérifient ce que demande l'addendum 3 :
  - aucun encodage après la première écriture, et le modèle rendu avant ;
  - des appels et des requêtes bornés, sur un lot de test plus grand que les bornes ;
  - une coupure avant chaque requête d'écriture, puis avant chaque retrait, suivie de la
    reprise, rend l'index de la reconstruction ;
  - une mort pendant l'encodage ne perd que le lot en cours ;
  - le vrai modèle, conforme au cosinus de 0,99.

**`incident-index-20-11.md`** : les deux corrections demandées sont faites. L'heure de lecture
est 13:27 UTC, et la synthèse est alignée sur la section 2.

## L'écart : le vrai modèle sur tout le jeu de démo

**Accepté, sans l'étape de CI de 25 minutes.**
- La logique est couverte sur le jeu entier : `test_index_tranches` donne le même index final
  que la reconstruction, et `index verifier` est conforme à chaque tranche.
- Le vrai modèle est couvert par le test `modele`, qui tourne dans la CI. Là,
  `PHARMAFLUX_MODELE_EXIGE` fait d'un test sauté un échec.
- `construire` et `verifier` ne changent pas : le verdict de la CI sur le jeu de démo reste
  le même.
- La condition de la question 4 vise le vrai index. Elle se vérifie sur le VPS : la vérification
  d'après le dépôt, puis celle de 03:40 chaque nuit, réencodent un échantillon avec e5 et
  exigent un cosinus de 0,99.

## Deux remarques, sans retouche

- **Chaque passage horaire porte une ligne d'avancée**, même sans CIS touché :
  « mise à jour, encodage : CIS 0/0 ; … ». Dans `passages.jsonl`, c'est attendu et ce n'est pas
  une erreur. L'observation le dit.
- **Quand le nombre de fragments est un multiple de 256**, la dernière ligne d'encodage est
  écrite deux fois. C'est sans effet.

## Le dépôt, et la suite

1. **beko pousse** :
   - `main` avec l'addendum 3 (`3e8ae36`, pas encore sur `origin`) ;
   - la branche (`392dfcd`, `b855b19`).
2. **La CI de la PR passe au vert**, dont l'étape « Le vrai modèle ». Si elle est rouge, on lit
   son journal avant toute relance.
3. **Le codeur dépose `b855b19`** par l'étape 4a, hors de la minute `:17` :
   - le code, `uv sync`, la bascule sous le verrou, les droits et la version ;
   - le dépôt n'attend pas les relevés de beko du 25/11 : le correctif borne l'encodage comme
     l'écriture, quoi que dise la ligne « Killed process » ;
   - `eecc9f3` se retire seulement après une vérification conforme sur `b855b19`, par son
     chemin exact. `f35d797` reste sur le disque.
4. **beko lance la vérification** d'après le dépôt, et colle `Result` et `ExecMainStatus`.
   L'IeC lit `chaine etat`. Si la vérification est conforme, la seconde observation commence.
   Sinon, l'IeC décide du retour à `f35d797`.
5. **Pendant la seconde observation**, le codeur lit et ne lance rien. La clôture est celle de
   l'addendum 3.
6. **Les relevés du 25/11** ferment la première observation. Si la ligne « Killed process »
   contredit l'analyse, le codeur le dit, et l'IeC décide si un autre palier est nécessaire.
7. **Le commit de l'observation** porte ce contrôle et celui du palier 3, tels quels.
