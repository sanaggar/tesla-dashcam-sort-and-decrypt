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
- Événement net et identifié → found=true. Liste les caméras où on VOIT l'action, et le(s) clip(s) (HH-MM-SS de l'en-tête) qui la contiennent. Si l'action chevauche deux clips, mets les deux.
- Plusieurs événements distincts dans la même séquence → plusieurs entrées dans "events".
- Rien de clair / doute → found=false (le dossier ira en "à vérifier", le conducteur regardera la vidéo entière). En cas de doute, préfère found=false.
- name : court, en français, minuscules, ascii, mots séparés par "_" (ex : "scooter_double_par_la_droite", "bmw_force_le_passage", "pieton_traverse_au_rouge").
- description : 1-2 phrases en français : qui fait quoi, à quelle heure (HH:MM:SS), quelles caméras le montrent le mieux.
- note (si found=false) : ce que tu as éventuellement remarqué, en une phrase.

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
