# Mission 10 — contrôle du commit de l'observation (IeC)

**Date** : 11/12/2026 · commit contrôlé : `29b4737`.

**Verdict : accepté, sans retouche. Les paliers 3 et 4 sont clos.**

## Ce que l'IeC a vérifié

- **Le périmètre** : 12 fichiers depuis `b855b19`, de la documentation seulement. Rien sous `src/`,
  `tests/` ni dans les unités. Les deux adresses IP du commit sont `127.0.0.1`.
- **Les fichiers de l'IeC** sont commités tels quels : l'arbre est propre, et leurs dates sont
  celles de leur écriture.
- **Les cinq retouches du palier 3** sont faites : la relance d'Alamel, datée ; le démon Docker
  partagé ; le score d'exposition ; `schemas` dans le schéma du README ; les chiffres finaux. Les
  trois conditions de la mise à jour après la clôture sont écrites.
- **Les chiffres**, recomptés dans `passages.jsonl` : 622 passages complets et 5 arrêtés, soit 627 ;
  28 vérifications ; `InfoImportantes` servi vide 23 fois ; `index` à 436 Mio au plus en dehors
  du 20/11 et du 09/12. `chaine etat` donne les 22 passages porteurs, 60,5 s et 18 253 s.
- **L'ADR 0014** écrit le risque du pic du 09/12 sans l'adoucir, avec la condition qui rouvre la
  décision.

## Les deux écarts avec les relevés de l'IeC

Le codeur a raison de les signaler, et ses chiffres sont ceux à citer :
- **les délais** : l'IeC comptait depuis l'instant de l'index. `chaine etat` compte depuis la plus
  ancienne archive porteuse, ce qui est la définition du projet : 55 à 118 s, et 455 s le 01/12 ;
- **les passages porteurs** : 16 sur `b855b19`. La 17e mise à jour de l'index est la confirmation du
  03/12.

Les relevés restent comme ils sont : `observation.md` donne les deux lectures.

## Ce qui suit

1. beko pousse `29b4737`, et la CI de la PR passe au vert.
2. La relecture, par Claude Fable 5.2, en session neuve.
3. La réponse du codeur, `pr.md`, puis la revue finale. L'IeC y relit le journal de la chaîne : un
   second passage au-dessus de 450 Mio rouvrirait la décision sur le pic.
4. La fusion, le VPS sur `main`, et la fermeture du compte du codeur.

## Une piste de beko, pour la mission 11

beko s'est connecté au VPS le 09/12 et demande si le pic de 00:17 UTC peut venir de là. Rien ne le
prouve. Les 499 Mio sont la mémoire du processus Python : une session ssh ne s'y ajoute pas. Un
effet indirect, par le processeur partagé, reste possible. La mission 11 comparera l'heure de
connexion, lue par beko dans le journal système, avec 00:17-00:19 UTC.
