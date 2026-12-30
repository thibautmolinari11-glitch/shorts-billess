# shorts-billess
Moteur de billes et génération automatique de Shorts.

- `moteur/index.html` : le moteur (réglages, aperçu, export MP4)
- `moteur/sable.mp3` : le son de sable, enregistré par le propriétaire de la chaîne
- `generer.py` : crée une nouvelle vidéo dans `sortie/` ; seules la forme et la couleur changent
- `deposer.sh` : place la vidéo sur la branche `video` et affiche son lien public
- `journal.json` : vidéos déjà envoyées, pour éviter les répétitions
