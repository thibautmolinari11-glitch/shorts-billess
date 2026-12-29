#!/bin/sh
# Dépose sortie/short.mp4 seul sur la branche « video » (toujours remplacée, pour garder un dépôt léger) et affiche son lien public.
set -e
cd "$(dirname "$0")"; NOM="short-$(date -u +%Y%m%d-%H%M%S).mp4"; B=$(git hash-object -w sortie/short.mp4)
A=$(printf '100644 blob %s\t%s\n' "$B" "$NOM" | git mktree); C=$(git commit-tree "$A" -m "Vidéo $NOM")
git push -q -f origin "$C:refs/heads/video"
echo "https://raw.githubusercontent.com/thibautmolinari11-glitch/shorts-billess/$C/$NOM"
