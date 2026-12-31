# Mission 11 — le dépôt sur le VPS (beko)

Liste de l'IeC, écrite le 31/12/2026. Elle met bout à bout deux procédures existantes, pour ce dépôt
précis : `infra/agents/vps/README.md` (le compte) et `infra/vps/README.md` (le code). En cas de doute,
ces deux fichiers font foi.

- **Ce qui est déposé** : `f3d8cf6`, le sommet de `main`, CI verte (run 52036073365).
- **Ce qui change** : du code Python dans `src/`. Aucun format, aucune dépendance, aucun fichier que root
  lit : ni remplissage à refaire, ni unité à réinstaller.
- **Qui** : beko seul, dans **Terminal.app**, pas dans le panneau de l'application Claude. Aucune
  session d'agent ne touche au VPS.
- **Quand** : commence peu après `:20`, pour finir la partie C avant le passage de `:17` suivant. Évite
  03:00 à 04:00 UTC (la sauvegarde d'Alamel à 03:15, les vérifications à 03:40).
- **Le compte se referme le jour même**, que le dépôt ait réussi ou non : la partie E se fait toujours.

Deux fenêtres : **MAC** (dans `pharmaflux/`) et **VPS** (`ssh vps1`). Garde les deux ouvertes jusqu'à la
fin : des variables y sont posées. Ne colle jamais à l'IeC une adresse, un nom d'hôte ni le nom du
compte.

## A. Rouvrir le compte, avec une clé neuve

**A1. MAC.** L'ancienne clé doit avoir disparu :

```bash
ls ~/.ssh/pharmaflux_codeur_ed25519
```

Attendu : « No such file or directory ». Si elle existe, arrête-toi et dis-le à l'IeC.

```bash
ssh-keygen -t ed25519 -N '' -C pharmaflux-codeur -f ~/.ssh/pharmaflux_codeur_ed25519
```

**A2. VPS.** Le nom du compte, retrouvé par son numéro, et la liste polkit, qui doit être vide :

```bash
CODEUR=$(getent passwd 2101 | cut -d: -f1); echo "compte : ${CODEUR:?introuvable}"
```

```bash
sudo grep 'var unites' /etc/polkit-1/rules.d/60-pharmaflux-codeur.rules
```

Attendu : un nom de compte, puis `var unites = [];`. Sinon, arrête-toi.

**A3. MAC.** La clé neuve remplace l'ancienne sur le VPS :

```bash
printf 'restrict %s\n' "$(cat ~/.ssh/pharmaflux_codeur_ed25519.pub)" | ssh vps1 'sudo tee "/etc/ssh/authorized_keys.d/$(getent passwd 2101 | cut -d: -f1)" > /dev/null'
```

**A4. VPS.** Une seule ligne, qui commence par `restrict ssh-ed25519`, puis la réouverture :

```bash
sudo cut -c1-20 "/etc/ssh/authorized_keys.d/$CODEUR"
```

```bash
sudo usermod --expiredate '' "$CODEUR" && sudo chown -R "$CODEUR":pharmaflux-chaine /srv/pharmaflux/code
```

**A5. MAC.** L'alias. Relève l'hôte et le port :

```bash
ssh -G vps1 | grep -E '^(hostname|port) '
```

Puis colle ce bloc dans `~/.ssh/config`, juste sous celui de `vps1`, en remplaçant les trois marques
(si `vps1` a un `HostKeyAlias`, recopie aussi cette ligne) :

```
Host pharmaflux-vps
    HostName <hote>
    Port <port>
    User <nom du compte, vu en A2>
    IdentityFile ~/.ssh/pharmaflux_codeur_ed25519
    IdentitiesOnly yes
    IdentityAgent none
    ForwardAgent no
    ClearAllForwardings yes
    RequestTTY no
    PermitLocalCommand no
    ControlMaster no
    ControlPath none
    BatchMode yes
    StrictHostKeyChecking yes
```

**A6. MAC.** Les essais :

```bash
ssh pharmaflux-vps 'id; umask'
```

```bash
ssh pharmaflux-vps sudo -n true; echo "sudo -> $?"
```

```bash
ssh -l ubuntu pharmaflux-vps true; echo "clé du codeur sur ubuntu -> $?"
```

Attendu : le premier affiche le compte et `0027`. **Les deux autres doivent échouer** (code non nul). Si
l'un rend 0, passe tout de suite à la partie E.

## B. Vérifier ce qui va changer (MAC)

```bash
NEUF=f3d8cf6d6834682e30c293e7717539890a0210d7
```

```bash
ANCIEN=$(ssh pharmaflux-vps 'cat /srv/pharmaflux/code/courante/VERSION'); echo "en service : ${ANCIEN:?illisible}"
```

`ANCIEN` sert aussi au retour en arrière.

```bash
git diff --stat "$ANCIEN" "$NEUF" -- src
```

```bash
git diff --stat "$ANCIEN" "$NEUF" -- infra/vps infra/planification uv.lock
```

Attendu : sept fichiers dans `src/`, et **rien** pour la seconde commande. Sinon, arrête-toi et colle les
deux sorties à l'IeC.

## C. Déposer et basculer (MAC)

**C1. Le code, puis son environnement.** La version en service n'est pas touchée :

```bash
git archive --prefix="versions/$NEUF/" "$NEUF" | ssh pharmaflux-vps 'tar -x -C /srv/pharmaflux/code'
```

```bash
ssh pharmaflux-vps "env UV_PYTHON_INSTALL_DIR=/srv/pharmaflux/code/python UV_LINK_MODE=copy uv sync --directory /srv/pharmaflux/code/versions/$NEUF --frozen --no-dev --no-editable --compile-bytecode 2>&1 | tail -5"
```

**C2. Les droits, avant la bascule :**

```bash
ssh pharmaflux-vps 'find /srv/pharmaflux/code ! -group pharmaflux-chaine | head -5; find /srv/pharmaflux/code -type d ! -perm -2000 | head -5; echo "rien attendu au-dessus"'
```

```bash
ssh pharmaflux-vps "/srv/pharmaflux/code/versions/$NEUF/.venv/bin/pharmaflux --version; cat /srv/pharmaflux/code/versions/$NEUF/VERSION"
```

Attendu : aucun chemin au-dessus de la phrase, puis la version et le commit `f3d8cf6…` entier. Sinon,
ne bascule pas : la chaîne continue sur l'ancienne version, et tu colles la sortie à l'IeC.

**C3. La bascule**, hors de la minute `:17` :

```bash
ssh pharmaflux-vps "ln -sfn versions/$NEUF /srv/pharmaflux/code/courante.neuf && flock -n /srv/pharmaflux/derive/chaine/verrou mv -T /srv/pharmaflux/code/courante.neuf /srv/pharmaflux/code/courante"; echo "bascule -> $?"
```

Attendu : `bascule -> 0`. Le code 1 veut dire qu'un passage tourne : attends quelques minutes et
relance la même commande.

```bash
ssh pharmaflux-vps 'cat /srv/pharmaflux/code/courante/VERSION; readlink -f /srv/pharmaflux/code/courante/.venv/bin/python'
```

Attendu : `f3d8cf6…`, et un Python sous `/srv/pharmaflux/code/python/`.

## D. Vérifier (VPS)

**D1. La vérification**, environ quatre minutes, hors de la minute `:17` :

```bash
sudo systemctl start pharmaflux-verification.service; systemctl show pharmaflux-verification.service -p Result -p ExecMainStatus
```

Attendu : `Result=success` et `ExecMainStatus=0`.

**D2. L'état de la chaîne :**

```bash
sudo -u pharmaflux-chaine env PHARMAFLUX_DATA=/home/pharmaflux/pharmaflux-data PHARMAFLUX_DERIVE=/srv/pharmaflux/derive /srv/pharmaflux/code/courante/.venv/bin/pharmaflux chaine etat
```

Attendu : `à jour`, et « code » au nouveau commit. « Dérivé bâti par » garde l'ancien : c'est normal.

**Si D1 ou D2 échoue**, reviens en arrière depuis le MAC, puis colle les sorties à l'IeC :

```bash
ssh pharmaflux-vps "ln -sfn versions/$ANCIEN /srv/pharmaflux/code/courante.neuf && flock -n /srv/pharmaflux/derive/chaine/verrou mv -T /srv/pharmaflux/code/courante.neuf /srv/pharmaflux/code/courante"; echo "retour -> $?"
```

## E. Refermer le compte, dans tous les cas

**E1. VPS :**

```bash
echo "compte : ${CODEUR:?relance A2}" && sudo usermod --expiredate 1 "$CODEUR"; sudo pkill -u "${CODEUR:?relance A2}"; sudo chown -R root:pharmaflux-chaine /srv/pharmaflux/code
```

**E2. MAC.** L'accès doit être refusé, **avant** d'effacer la clé :

```bash
ssh pharmaflux-vps true; echo "accès fermé -> $?"
```

Attendu : un code non nul (255). S'il rend 0, le compte est encore ouvert : reprends E1.

**E3. MAC.** Efface la clé, puis retire à la main le bloc `pharmaflux-vps` de `~/.ssh/config` :

```bash
rm ~/.ssh/pharmaflux_codeur_ed25519 ~/.ssh/pharmaflux_codeur_ed25519.pub
```

## F. Le premier passage horaire (VPS), après le `:17` suivant

Vers `:30`, la dernière ligne du journal des passages :

```bash
sudo tail -1 /srv/pharmaflux/derive/chaine/passages.jsonl | python3 -c 'import json,sys; p=json.load(sys.stdin); print({c: p.get(c) for c in ("genre","debut","issue","code","declencheur")})'
```

Attendu : `genre` à `passage`, `issue` à `complet`, `code` à 0, et surtout **`declencheur` rempli** : il
était toujours vide avant la mission 11. Ce passage prouve aussi que la chaîne tourne, compte fermé.

## À coller à l'IeC

Les sorties de **B** (les deux comparaisons), **C3**, **D1**, **D2**, **E2** et **F**. Si elles sont conformes,
la mission 11 est close.
