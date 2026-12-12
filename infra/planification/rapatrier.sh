#!/bin/sh
# Rapatrie l'archive Pharmaflux du VPS vers ce poste, en tirage (rsync par SSH).
#
# Usage : sh infra/planification/rapatrier.sh [--simuler] <hote> [destination]
#   <hote>        nom SSH du VPS : un alias de ~/.ssh/config ou utilisateur@hote.
#                 Aucune adresse n'est écrite dans le dépôt.
#   destination   racine locale de la copie. Défaut : $PHARMAFLUX_DATA, sinon
#                 ~/pharmaflux-data (la racine que « pharmaflux etat » lit).
#   --simuler     montre ce qui serait copié, sans rien écrire.
#
# Source distante : $PHARMAFLUX_VPS_DATA, sinon /home/pharmaflux/pharmaflux-data
# (le chemin posé dans pharmaflux-collecte.service).
#
# Jamais de --delete : l'archive ne fait que grandir, et une copie ne doit
# pouvoir supprimer ni un fichier distant ni un fichier local. Les fichiers
# temporaires d'une écriture en cours (.<nom>.partiel-<pid>) ne sont pas copiés.
# Un transfert coupé laisse son morceau dans un dossier .rsync-partiel/ à côté
# du fichier, jamais sous le nom définitif : la copie ne contient aucune
# archive tronquée qui aurait l'air bonne, et le transfert suivant reprend là.
#
# Un seul écrivain par famille : le VPS pour la BDPM et Open Medic, ce poste pour
# les avis de la HAS. bronze/has/ et manifeste/has-pages.jsonl ne sont donc jamais
# rapatriés : la copie du VPS, plus ancienne, écraserait celle d'ici.
#
# Le retard se lit avant et après la copie : le dernier passage de la collecte
# connu ici, et celui du VPS (une connexion SSH de plus à chaque fois).

set -eu

usage() {
    echo "usage : $0 [--simuler] <hote> [destination]" >&2
    exit 2
}

simulation=""
if [ "${1:-}" = "--simuler" ] || [ "${1:-}" = "-n" ]; then
    simulation="-n"
    shift
fi
if [ $# -lt 1 ] || [ $# -gt 2 ]; then
    usage
fi

hote="$1"
case "$hote" in
    -*) usage ;;
esac
destination="${2:-${PHARMAFLUX_DATA:-$HOME/pharmaflux-data}}"
source_distante="${PHARMAFLUX_VPS_DATA:-/home/pharmaflux/pharmaflux-data}"

# Le dernier passage nommé par les lignes de manifeste lues sur l'entrée, en clair.
# Rien si aucune n'est lisible. LC_ALL=C : une ligne coupée au milieu d'un
# caractère accentué n'arrête pas sed.
# Forme attendue, celle qu'écrit collecte/manifeste.py : « passage_id » en
# première clé, une espace après les deux-points, AAAAMMJJTHHMMSSZ. Si elle
# change, la date s'affiche « introuvable » : ce motif est à revoir.
dernier_passage() {
    LC_ALL=C sed -n 's/^{"passage_id": "\([0-9]\{4\}\)\([0-9][0-9]\)\([0-9][0-9]\)T\([0-9][0-9]\)\([0-9][0-9]\)\([0-9][0-9]\)Z".*/\1-\2-\3 \4:\5:\6 UTC/p' |
        tail -n 1
}

# Une date absente (première copie, VPS muet) se dit et n'arrête rien : le code de
# sortie d'un tube est celui de sa dernière commande.
afficher_retard() {
    ici="$(tail -n 20 "$destination/manifeste/collecte.jsonl" 2>/dev/null | dernier_passage)"
    # shellcheck disable=SC2029  # voulu : le chemin distant est connu d'ici
    vps="$(ssh "$hote" "tail -n 20 '$source_distante/manifeste/collecte.jsonl'" </dev/null | dernier_passage)"
    echo "dernier passage, $1 : copie ${ici:-introuvable} ; VPS ${vps:-introuvable}"
}

if [ -z "$simulation" ]; then
    mkdir -p "$destination"
fi

echo "rapatriement ${simulation:+(simulation) }: $hote:$source_distante/ -> $destination/"
afficher_retard "avant la copie"
# -a : droits, dates et arborescence conservés ; --partial-dir : une coupure
# reprend où elle s'était arrêtée, le morceau attend dans .rsync-partiel/ ;
# les .gz sont déjà compressés, pas de -z. Le « / » de tête ancre les deux
# exclusions de la HAS à la racine de la source.
# shellcheck disable=SC2086  # $simulation est vide ou un seul mot
rsync -a -v --partial-dir=.rsync-partiel $simulation \
    --exclude '.*.partiel-*' \
    --exclude '/bronze/has/' \
    --exclude '/manifeste/has-pages.jsonl' \
    "$hote:$source_distante/" "$destination/"

if [ -n "$simulation" ]; then
    echo "simulation : rien n'est écrit, la copie reste où elle en était"
else
    afficher_retard "après la copie"
    echo "copie à jour dans $destination ; état : uv run pharmaflux etat --racine \"$destination\""
fi
