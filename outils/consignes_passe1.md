<!-- Remplacer <TRAVAIL>, <OUTILS> et <CLE> par les vrais chemins avant de donner ces consignes. -->
# Tri de vidéos dashcam Tesla — consignes pour un lot

Contexte : le conducteur appuie sur le bouton dashcam (ou klaxonne) quand il se passe quelque chose
sur la route (conduite dangereuse d'un autre usager, queue de poisson, deux-roues qui se faufile,
quasi-accident, chose insolite...). Certains appuis sont accidentels. Chaque événement = un dossier
de ~10 min (clips d'1 min) × 6 caméras : front, back, left_repeater, right_repeater, left_pillar, right_pillar.

Pour chaque événement de ton lot, des mosaïques sont DÉJÀ prêtes dans
`<TRAVAIL>/m/<EVENT>/sheet_00.jpg … sheet_05.jpg` :
2 min 30 avant l'appui, une image toutes les 5 s, 6 instants par planche, 6 caméras par instant
(en-tête jaune : heure, écart avec l'appui "appui -Xs", et le clip "clip HH-MM-SS" d'où vient l'image).
sheet_05 = l'instant de l'appui, sheet_04 = les 30 s avant, etc.

Méthode (économe) :
1. Regarde d'abord sheet_04 et sheet_05 (≈30 dernières secondes), puis sheet_03, puis les plus anciennes si rien.
2. Si un moment est suspect, fais un zoom 1 image / 2 s :
   `python3 -I <OUTILS>/mosaic.py <CLE>/TeslaCam/SavedClips/<EVENT> <TRAVAIL>/z/<EVENT>_<n> <fenetre_s_avant_appui> 2`
   (produit des planches couvrant de -fenetre s jusqu'à +5 s ; garde la fenêtre ≤ 30 s).
3. Ne modifie, ne déplace et ne supprime AUCUN fichier sur la clé. Lecture seule.

Décision par événement :
- Événement net et identifié → found=true. Liste les caméras où on VOIT l'action, et le(s) clip(s) (HH-MM-SS de l'en-tête) qui la contiennent. Si l'action chevauche deux clips, mets les deux. Applique les règles de conservation ci-dessous.
- Plusieurs événements distincts dans la même séquence → plusieurs entrées dans "events".
- Rien de clair / doute → found=false (le dossier ira en "à vérifier", le conducteur regardera la vidéo entière). En cas de doute, préfère found=false.
- name : court, en français, minuscules, ascii, mots séparés par "_" (ex : "scooter_double_par_la_droite", "bmw_force_le_passage", "pieton_traverse_au_rouge").
- description : 1-2 phrases en français : qui fait quoi, à quelle heure (HH:MM:SS), quelles caméras le montrent le mieux.
- note (si found=false) : ce que tu as éventuellement remarqué, en une phrase.


## Règles de conservation (pour chaque événement retenu, doutes compris)
1. **Tous les angles** : dès qu'un moment est retenu, fais TOUJOURS la planche 6 caméras autour de ce moment
   (`python3 -I <OUTILS>/mosaic.py <CLE>/TeslaCam/SavedClips/<SEQ> <TRAVAIL>/z/<SEQ>_<HHMMSS> @HH:MM:SS 2`, de -15 s à +15 s)
   et mets dans "cams" TOUTES les caméras où l'on voit l'action ou ses protagonistes, même partiellement
   (ex. accident sur l'autoroute : front, right_pillar, right_repeater, back). N'en mets pas où l'on ne voit rien.
2. **Personne autour de la voiture** (voiture garée ou à l'arrêt, quelqu'un qui rôde, touche, s'appuie, regarde
   dedans, abîme ou ouvre la voiture…) : mets les 6 caméras.
3. **Durée complète** : si l'action dure plus de 15 s, ou si elle est déjà en cours au début de ta planche,
   REMONTE avec d'autres planches 6 caméras (@ 30 s plus tôt, puis encore…) jusqu'au moment où elle commence ;
   fais de même vers l'avant jusqu'à la fin. Mets dans "clips" TOUS les clips d'1 min qui couvrent l'action du
   début à la fin (heures HH-MM-SS des fichiers `*-front.mp4` du dossier). Dans la description, indique l'heure
   de début et de fin (ex. « de 22:14:05 à 22:15:40 »).

Sortie : écris le fichier JSON `<TRAVAIL>/results/<LOT>.json` :
```json
[{"event":"2026-01-15_08-30-12","found":true,
  "events":[{"name":"scooter_double_par_la_droite","cams":["back","right_repeater","right_pillar","front"],
             "clips":["08-29-41"],"description":"..."}]},
 {"event":"2026-01-15_18-02-40","found":false,"events":[],"note":"..."}]
```
Le fichier doit contenir une entrée pour CHAQUE événement du lot. Vérifie qu'il est du JSON valide
(`python3 -c "import json;json.load(open('...'))"`). Ta réponse finale : juste le nombre d'événements
trouvés / à vérifier.
