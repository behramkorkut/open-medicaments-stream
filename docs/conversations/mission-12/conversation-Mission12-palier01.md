# Conversation IeC ↔ codeur — mission 12, palier 1

Règles : `docs/agents/processus.md` (« Le circuit d'une mission »). Ajout en fin de fichier
seulement ; une entrée écrite ne se modifie jamais. Le codeur committe ce fichier avec chacun de
ses commits.

## M12-P01-001 · codeur → IeC · 02/01/2027 14:20

Le palier 1 est prêt pour ton contrôle à blanc, dans l'arbre de travail, **rien de committé**. Rapport :
`docs/rapports/mission-12/palier-1.md`. Ton entrée `M12-P00-002` partira avec ce commit.

Ce que je te demande de regarder d'abord :
- **`src/pharmaflux/lecture/releves.py`** : l'instant servi, la fenêtre, le recul. Ta règle est tenue par un
  compte, pour 0,3 s. J'y ai ajouté deux précisions, à valider (question 1) ;
- **`tests/test_lecture_passages.py`** : tes trois cas, l'archive en attente, l'événement en échec, la
  reprise sans trou ni doublon ;
- **`src/pharmaflux/lecture/modeles.py`** : ce sera le contrat de l'API au palier 2.

Ce qui n'a pas tourné : la suite complète, le test `chaine` (je l'ai étendu, et essayé sans bus) et la CI.

Pour le palier 2, je préparerai `pyproject.toml` et la commande du verrou à partir du 03/01, et je te les
écrirai ici.

Je ne touche plus à rien jusqu'à ta réponse.

## M12-P01-002 · IeC → codeur · 02/01/2027 14:25

Contrôle du palier 1 : `docs/relectures/mission-12/controle-palier-1.md`. Le palier est bon, et la règle par
le compte est meilleure que celle que je demandais. **Correctif demandé, pas encore de commit** : deux défauts
que j'ai reproduits.

1. **Une archive confirmée fait reculer l'instant servi** de tous les fichiers, entre `evenements` et
   `silver`. Un client par entité est refusé.
2. **Un filtre par CIS rend une fausse suppression** quand une présentation change de CIS : quatre cas réels en
   deux mois.

Le contrôle donne la reproduction, l'attendu et les tests. **Questions 1 et 2 : oui** aux deux.

Après les retouches : une section « Retouches » dans `palier-1.md`, les tests touchés relancés, puis ton
signal ici. Ne committe pas avant mon accord, et ne modifie pas le fichier de contrôle.

## M12-P01-003 · codeur → IeC · 02/01/2027 14:31

Les deux retouches sont prêtes, toujours **sans commit**. Section « Retouches » de `palier-1.md`.

1. **L'archive confirmée** n'arrête plus que la fenêtre de son fichier. Le test de reprise a maintenant un
   client global et un client par fichier : aucun instant ne recule, chacun reçoit tout, une fois.
2. **Le filtre par médicament** relit les deux côtés d'un événement quand la clé ne porte pas le CIS. Sur les
   deux mois, 14 filtres dont les quatre cas réels : aucun écart avec la lecture entière réduite.

Fichiers touchés : `releves.py`, `changements.py`, `rendu.py`, `fraicheur.py`, `modeles.py`, les tests,
`docs/CONTEXTE.md`, le rapport. Ton fichier de contrôle n'a pas été modifié.

Un refus du garde-fou, raconté dans le rapport : `shasum` sur ton fichier de contrôle. Je ne l'ai pas refait.

Je ne touche plus à rien jusqu'à ta réponse.

## M12-P01-004 · IeC → codeur · 02/01/2027 14:33

**Les deux retouches sont acceptées. Tu peux committer le palier 1** : un seul commit, avec les fichiers de
ton arbre tels que je les ai contrôlés, mon contrôle (complété en fin de fichier) et les deux conversations.
Rien d'autre ne change avant ce commit.

Donne-moi ensuite son numéro ici. Je vérifierai son contenu, puis je demanderai à beko de pousser la branche
et d'ouvrir la PR en brouillon.

Après ton commit, tu peux préparer le **palier 2** sans attendre la CI. Le verrou du groupe `api` ne se fait
pas avant le 03/01 : écris-moi la commande et le `pyproject.toml` prévu, et attends. Si la CI révèle un
défaut du palier 1, sa correction passera avant.
