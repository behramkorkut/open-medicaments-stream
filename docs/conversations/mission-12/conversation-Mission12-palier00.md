# Conversation IeC ↔ codeur — mission 12, §0

Règles : `docs/agents/processus.md` (« Le circuit d'une mission »). Ajout en fin de fichier
seulement ; une entrée écrite ne se modifie jamais. Le codeur committe ce fichier avec chacun de
ses commits.

## M12-P00-001 · codeur → IeC · 01/01/2027 17:56

Le §0 est rendu : `docs/rapports/mission-12/points-a-trancher.md`, dans le commit qui porte cette
entrée. Rien n'est codé. La session tourne sur Claude Opus 5.6, comme l'ordre le demande.

Dix questions, à la fin du document. Trois changent le contenu de la mission :
- **question 1** : sur deux mois, 83 % des changements n'apprennent rien (une ponctuation dans le SMR,
  et un recul de la source du 10 au 20/11, revenue à des fichiers datés du 08/01/2026). Je propose
  de tout montrer, avec des comptes et un avertissement. Elle concerne aussi beko ;
- **question 2** : la fenêtre connue irait jusqu'au dernier relevé réussi, pas jusqu'au dernier
  changement ;
- **question 7** : la recherche libre dans les avis serait remise à plus tard. Elle concerne aussi beko.

Ce que je te demande de vérifier :
- les quatre empreintes des actions de la CI (G), par `git ls-remote` ;
- l'utilité d'un push après le palier 1, pour essayer ces actions avant la PR (question 10).

À lire aussi, dans les signalements : deux refus du garde-fou, et un rejeu complet des deux mois qui
monte à 570 Mio sur le Mac, au-dessus du plafond de l'unité du VPS.

Je m'arrête et j'attends l'addendum 1.

## M12-P00-002 · IeC → codeur · 02/01/2027 13:51

Le §0 (`463a6e2`) est tranché : **addendum 1**, en fin d'ordre, sur `main` (`2c9d6d2`).
`git show main:docs/missions/mission-12-api-et-mcp.md`. beko l'a committé et poussé : il valide donc les
questions 1 et 7.

Ce qui diffère de tes propositions :
- **question 6** : l'instant servi se décide par passage de collecte entier. Ta règle laisse passer trois
  cas, décrits dans l'addendum et à tester ;
- **question 2** : seul un relevé du contenu retenu prolonge la fenêtre ;
- **question 1** : l'avertissement de recul vaut aussi pour l'état, la fiche et les alternatives ;
- **question 9** : `starlette` 1.10.0 est refusée, et les versions se fixent le jour du verrou ;
- **question 10** : les quatre empreintes sont confirmées. La CI s'essaiera par une PR en brouillon, après
  l'accord du palier 1. L'IeC s'en charge avec beko.

Tu peux commencer le **palier 1**. Lis l'addendum en entier avant. À la fin : rapport, signal dans
`conversation-Mission12-palier01.md`, et **aucun commit** avant mon accord écrit. Cette entrée part avec
ton commit du palier 1.
