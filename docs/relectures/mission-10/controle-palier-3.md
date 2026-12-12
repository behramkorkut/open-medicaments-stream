# Mission 10 — contrôle du palier 3 (IeC)

**Commits contrôlés** : `6372895c367fd1a458a51051077cb3bc2e306169` (le palier) et `3f1c6f6`
(les relevés) · **Date** : 19/11/2026

**Verdict : ce qui est écrit est accepté, avec cinq retouches.**
- Les retouches partent dans le commit de l'observation, qui mettra aussi à jour les chiffres.
- Le palier se clôt avec ce commit et avec le Mac au repos. L'addendum 1 (I) veut le commit de
  l'observation avant le contrôle du palier 3 : ce contrôle porte sur ce qui est déjà écrit,
  pour que les retouches partent avec lui.

## Ce que l'IeC a vérifié

**`3f1c6f6`** commite `releves-apres-redemarrage.md` tel quel : le fichier n'a pas changé
depuis que l'IeC l'a écrit, le 17/11 à 14:16 UTC.

**Les chiffres de l'ADR 0014, du README et du journal**, relus dans `passages.jsonl` et dans
`chaine etat --format json` le 19/11 vers 22 h UTC :
- 99 passages horaires et 6 vérifications, tous complets ;
- 4 passages porteurs, un délai médian de 63 s et un maximum de 115 s ;
- une attente de la fin de la collecte de 24 à 26 s, et de 84 s le 19/11 ;
- `CIS_InfoImportantes` servi vide quatre fois, chaque fois `ecartee`, et chaque retour
  `sans_evenement` ;
- le disque : 22,2 Gio libres sur 37,6.

Le remplissage (3 h 51 min, dont 3 h 41 min pour l'index) correspond à son journal.

**L'ordre, point par point.**
- **Décision 7** : l'ADR 0014, la ligne « complété par » de l'ADR 0001, l'état du README et son
  schéma, une section de CONTEXTE, et une entrée ajoutée en fin de journal.
- **Addendum 1, E** : le risque de `storage_min_free_bytes` est écrit.
- **Addendum 1, I** : la cible de 60 s n'est pas tenue. Le chiffre est donné, avec ce qui la
  ferait tenir : l'attente de la collecte entière, et le coût fixe de l'étape `index`.
- **Addendum 1, M** : aucun nettoyage de Docker. Voir la retouche 2.

**Les trois sections de `infra/vps/README.md`.**
- `VERSION` porte le commit entier : il est lu sur le VPS (`f35d797…`). Les deux
  `git diff --stat` de « Après la fusion » marchent donc.
- **Le Mac au repos** :
  - les commandes ne nomment que le projet `pharmaflux`, et les conteneurs `alamel-dev-*`
    restent intouchés ;
  - les volumes restent ;
  - la commande 4 de l'addendum (`launchctl`) y est.

## Les deux questions

**1. La mise à jour après la clôture, par le compte du codeur rouvert : acceptée.**

`uv sync` ne tourne jamais en root : il construit le projet et peut lancer du code téléchargé.
La réouverture est déjà écrite (`infra/agents/vps/README.md`, « Pour rouvrir le compte »),
avec une clé neuve, et le compte se referme ensuite. Trois conditions, à écrire dans la section :
- **le dépôt est un geste de beko**, depuis son Mac. Aucune session d'agent n'est nécessaire ;
- **la liste polkit reste vide** pendant la réouverture. La vérification d'après le dépôt est
  lancée par beko (`sudo systemctl start`) ;
- **le compte se referme le jour même**, que le dépôt ait réussi ou non.

**2. Le seuil de 450 : il se lit en Mio.**
- Le plafond `MemoryMax=512M` vaut 512 Mio : systemd compte ses suffixes en base 1024.
- Le journal compte en Mio.
- Le README écrit « Mo » dans la convention de la mission, où Mo = 2²⁰ (`eecc9f3`).
- Le seuil n'a donc jamais été franchi : 432 Mio au plus, soit 18 Mio de marge.

Ta seconde proposition, une seule unité dans la ligne « résident maximal » des commandes
`index`, va à la mission 11. Le seuil reste à 450 Mio.

Ta première proposition, le déclencheur, se tranche après l'observation. Elle va aussi à la
mission 11, puisque la voie `pharmaflux-chaine@` touche des fichiers que root lit.

## La relance d'Alamel

- **Le relevé de l'IeC**, le 19/11 à 21:23 UTC : 2 662 Mio disponibles sur 3 814, 24 Mio
  d'échange utilisé. La pression mémoire est nulle sur 10, 60 et 300 s, et la charge est de 0,34.
- **beko précise** si Alamel tournait encore à ce moment, et ce qu'il a fait le 18/11 entre
  16 et 23 h UTC, par exemple des constructions d'images.
- **Si Alamel tournait le 19/11 au soir**, avec le résident revenu vers 420 Mio et aucune
  pression, la baisse du 18/11 vient du travail fait sur Alamel ce soir-là, et non d'Alamel au
  repos. Ton hypothèse de la pression mémoire reste possible pour cette soirée-là.
- **Dans l'observation**, tu écris ce qui est mesuré, et l'hypothèse avec son statut.

## Les cinq retouches (dans le commit de l'observation)

1. **Alamel.** « Avec Alamel en marche, les passages prennent 2 s de plus » (ADR 0014,
   Conséquences) généralise une soirée. Écris ce qui est mesuré, avec ses heures (le 18/11, de
   16:17 à 23:17 UTC), et ce que beko aura précisé. Même chose dans le journal.
2. **La raison de « aucun nettoyage de Docker »** (`infra/vps/README.md` l. 75-76,
   `docs/CONTEXTE.md` l. 512). « Les conteneurs d'Alamel y sont arrêtés » n'est plus vrai :
   beko les a relancés. La règle tient pour une autre raison, parce que le démon Docker est
   partagé avec Alamel : un nettoyage effacerait ses conteneurs arrêtés (`alamel-minio-init`),
   ses images et ses volumes inutilisés.
3. **Le score d'exposition** (ADR 0014, « Le durcissement ») : « 1,1 à 1,2 pour chaque unité
   installée » inclut la collecte, qui est à 1,3. Écris : les trois unités de la chaîne, 1,1
   hors ligne et 1,2 une fois installées.
4. **Le schéma du README** : la chaîne a cinq étapes. `schemas` manque entre `evenements` et
   `publier`.
5. **Les chiffres de l'observation** (ADR 0014, README, journal) : les chiffres finaux, dans
   le même commit. Le nombre de passages, les passages porteurs, les délais, et le lot du mardi
   ou son absence au 24/11.

## Pour information : le garde-fou depuis `7583a33`

`ssh`, et tout outil qui y mène, est refusé à un sous-agent. Claude Code donne un `agent_id`
au crochet pour chaque appel d'un sous-agent.
- L'IeC l'a vérifié en vrai, sur un sous-agent de sa session.
- Le garde-fou de ta branche est le même depuis la fusion `60654f9`.
- La phrase de l'addendum 1 (M), « le crochet ne voit pas la différence », ne vaut plus.

## La suite

1. **beko** pousse `6372895`. La CI de la PR doit rester verte.
2. **beko** met le Mac au repos, en suivant ta procédure. Il peut le faire dès maintenant, sans
   attendre la fin de l'observation, puis il te donne la sortie.
3. **L'observation continue** : le cinquième passage porteur, le lot du mardi (le 24/11 au
   plus tard), la vérification qui suit, et les relevés de fin de beko.
4. **Le codeur** fait le commit de l'observation avec les cinq retouches, la sortie du Mac au
   repos, et ce fichier tel quel. Puis il s'arrête.
5. **L'IeC** contrôle ce commit, ce qui clôt le palier 3. Viennent ensuite la relecture,
   `pr.md`, la revue finale, la fusion et le VPS sur `main`.
