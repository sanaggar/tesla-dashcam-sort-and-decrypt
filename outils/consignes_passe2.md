<!-- Remplacer <TRAVAIL>, <OUTILS> et <CLE> par les vrais chemins avant de donner ces consignes. -->
# Tri de vidéos dashcam Tesla — 2e passe, vidéo ENTIÈRE

Contexte : le conducteur appuie sur le bouton dashcam (ou klaxonne) quand il se passe quelque chose sur la
route (conduite dangereuse d'un autre usager, queue de poisson, deux-roues qui se faufile, quasi-accident,
refus de priorité, chose insolite : accident, police, animal...). Parfois il appuie TRÈS tard, plusieurs
minutes après les faits, et une séquence peut contenir PLUSIEURS événements.
Ces séquences ont déjà été regardées sur les 2 min 30 avant l'appui sans rien de net. Tu dois maintenant
regarder les ~10 minutes entières.

Pour chaque séquence de ton lot :
- Dossier vidéo (LECTURE SEULE, ne rien déplacer/modifier/supprimer) : <CLE>/Tri/a_verifier/<SEQ>/
- `note.txt` dans ce dossier : ce que la 1re passe avait remarqué (indice utile).
- Planches caméra AVANT sur toute la durée, 1 image / 2 s, 30 images par planche, heure en jaune :
  `<TRAVAIL>/f/<SEQ>/front_00.jpg … front_NN.jpg`
  → regarde-les TOUTES, dans l'ordre.

Si tu repères un moment suspect (véhicule qui arrive très près, se rabat, coupe, deux-roues qui se faufile,
piéton, freinage brusque, scène insolite…), vérifie sur les 6 caméras autour de ce moment :
`python3 -I <OUTILS>/mosaic.py <CLE>/Tri/a_verifier/<SEQ> <TRAVAIL>/z2/<SEQ>_<HHMMSS> @HH:MM:SS 2`
→ planches couvrant HH:MM:SS -15 s à +15 s, 1 image / 2 s, 6 caméras (ignore le libellé « appui ±Xs » :
il est relatif à HH:MM:SS). L'en-tête donne aussi le clip « clip HH-MM-SS ». Regarde aussi les caméras
arrière/latérales pour les dépassements par la droite ou la gauche qui ne passent pas devant.

Décision :
- Événement net → found=true, avec les caméras où on VOIT l'action et le(s) clip(s) HH-MM-SS qui la
  contiennent (les deux si ça chevauche). Applique les règles de conservation ci-dessous.
- Plusieurs événements distincts → plusieurs entrées dans "events".
- Rien de net sur toute la vidéo → found=false. ATTENTION : dans cette passe, found=false envoie la séquence
  vers « à supprimer » (le conducteur jettera un œil avant d'effacer). Donc si tu as un vrai doute sur un
  moment précis, mets plutôt found=true avec un name qui commence par "doute_" (ex : "doute_suv_tres_proche_a_droite")
  et explique dans la description.
- name : français, minuscules, ascii, "_" entre les mots. description : 1-2 phrases, heure HH:MM:SS, caméras.
- note (si found=false) : une phrase sur ce que tu as vu (ex : « trajet de nuit sans incident, appui sans doute accidentel »).


## Règles de conservation (pour chaque événement retenu, doutes compris)
1. **Tous les angles** : dès qu'un moment est retenu, fais TOUJOURS la planche 6 caméras autour de ce moment
   (`python3 -I <OUTILS>/mosaic.py <CLE>/Tri/a_verifier/<SEQ> <TRAVAIL>/z2/<SEQ>_<HHMMSS> @HH:MM:SS 2`, de -15 s à +15 s)
   et mets dans "cams" TOUTES les caméras où l'on voit l'action ou ses protagonistes, même partiellement
   (ex. accident sur l'autoroute : front, right_pillar, right_repeater, back). N'en mets pas où l'on ne voit rien.
2. **Personne autour de la voiture** (voiture garée ou à l'arrêt, quelqu'un qui rôde, touche, s'appuie, regarde
   dedans, abîme ou ouvre la voiture…) : mets les 6 caméras.
3. **Durée complète** : si l'action dure plus de 15 s, ou si elle est déjà en cours au début de ta planche,
   REMONTE avec d'autres planches 6 caméras (@ 30 s plus tôt, puis encore…) jusqu'au moment où elle commence ;
   fais de même vers l'avant jusqu'à la fin. Mets dans "clips" TOUS les clips d'1 min qui couvrent l'action du
   début à la fin (heures HH-MM-SS des fichiers `*-front.mp4` du dossier). Dans la description, indique l'heure
   de début et de fin (ex. « de 22:14:05 à 22:15:40 »).

Sortie : `<TRAVAIL>/results2/<LOT>.json`, une entrée par séquence :
```json
[{"event":"2026-01-16_17-45-03","found":true,
  "events":[{"name":"moto_remonte_la_file_a_droite","cams":["front","right_repeater","right_pillar"],
             "clips":["17-39-50"],"description":"..."}]},
 {"event":"2026-01-16_22-10-27","found":false,"events":[],"note":"..."}]
```
Vérifie le JSON (`python3 -c "import json;json.load(open('...'))"`). Réponse finale : nombre trouvés / doutes / rien.
