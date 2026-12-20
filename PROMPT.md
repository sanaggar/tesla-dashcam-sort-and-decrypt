# Prompt — Tri automatique de ma dashcam Tesla

> **Mode d'emploi :** branche la clé USB, ouvre une nouvelle session Claude Code dans ce dossier,
> puis colle tout le texte sous la ligne ci-dessous (ou écris simplement :
> « Lis PROMPT.md et fais le tri »).

---

Ma clé USB Tesla (dashcam) est branchée sur cet ordinateur. Trouve-la : c'est le volume qui contient
un dossier `TeslaCam` (Linux : `/media/$USER/…` ou `/run/media/$USER/…` ; macOS : `/Volumes/…` ;
Windows : une lettre de lecteur comme `E:\`). S'il y a plusieurs clés, demande-moi laquelle.
Je veux que tu regardes les vidéos, que tu gardes seulement celles qui montrent un événement, et que
tu ranges tout. Les outils et consignes déjà au point sont dans le dossier `outils/` à côté de ce fichier.

## Ce que je veux

- **Périmètre :** uniquement `TeslaCam/SavedClips/` (les appuis sur le bouton ou le klaxon).
  Ne touche pas à `SentryClips`, `RecentClips`, `EncryptedClips`, ni au fichier `-README_fr.txt` de Tesla.
- Chaque dossier de `SavedClips/<AAAA-MM-JJ_HH-MM-SS>/` contient ~10 clips d'1 min × 6 caméras
  (`front`, `back`, `left_repeater`, `right_repeater`, `left_pillar`, `right_pillar`), plus
  `event.json` et `thumb.png`. Le bouton est souvent appuyé **tard** (parfois plusieurs minutes après),
  et une séquence peut contenir **plusieurs** événements.
- **Résultat attendu sur la clé, dans `Tri/` :**
  - `Tri/evenements/<date>_<nom_de_l_evenement>/` : un dossier par événement (ex : `2026-01-15_scooter_double_par_la_droite`),
    avec **seulement les caméras qui montrent l'action** et seulement les clips concernés, plus `event.json`,
    `thumb.png` et un `description.txt` (qui fait quoi, à quelle heure, quelles caméras, séquence d'origine).
    Pour chaque événement : vérifie les 6 caméras et garde **tous les angles** où l'action se voit ;
    si quelqu'un **rôde ou agit autour de la voiture**, garde les 6 caméras ; si l'action dure **plus de 15 s**,
    remonte jusqu'à son début et va jusqu'à sa fin, et garde **tous les clips** qui la couvrent.
    Si j'ai appuyé plusieurs fois pendant une même scène, ou si un événement suit juste un autre,
    regroupe-les dans **un seul dossier**.
    Les cas douteux vont aussi ici, avec un nom qui commence par `doute_`.
  - `Tri/a_supprimer/<séquence>/` : tout le reste (caméras/clips inutiles des événements gardés, et les
    séquences où il n'y a rien, avec un `note.txt` qui dit pourquoi).
- **Ne supprime jamais rien définitivement** sans que je l'aie dit explicitement. Je vérifie `a_supprimer` avant.
- Les fichiers sont seulement **déplacés** (même clé = instantané). Si un même fichier sert à deux
  événements, le deuxième reçoit une copie (vérifie la place libre avant : `df -h`).
- Si les vidéos sont chiffrées (ffprobe dit « moov atom not found », ou elles sont dans `EncryptedClips`),
  arrête-toi et dis-le moi : il faut d'abord les déchiffrer, soit avec `outils/dechiffrer.py`
  (voir le README, c'est moi qui fournis le jeton), soit dans la voiture
  (Caméra embarquée → sélectionner les clips → cadenas). Ne manipule jamais mon jeton Tesla toi-même.

## Méthode (celle qui a marché)

Copie d'abord `outils/*` dans ton scratchpad. Dans les deux fichiers de consignes, remplace
`<TRAVAIL>` (ton scratchpad), `<OUTILS>` (où sont les scripts) et `<CLE>` (racine de la clé).
Les scripts de rangement lisent des variables d'environnement : `TRI_TRAVAIL` (obligatoire,
= ton scratchpad), `TRI_CLE` (racine de la clé), et au besoin `TRI_SOURCE` / `TRI_DEST`.
Si les vidéos ont été déchiffrées (dossier `TeslaCam_decrypted`, dans mon dossier personnel par défaut,
ou à la racine d'un disque externe si je l'ai choisi ; voir le README), cherche-le à ces endroits,
demande-moi lequel utiliser s'il y en a plusieurs, et travaille sur ce dossier-là :
`TRI_SOURCE=<sortie>/EncryptedClips/SavedClips` et `TRI_DEST=<sortie>/Tri`.
Prérequis : ffmpeg/ffprobe et Python PIL. Adapte le nombre de tâches parallèles au nombre de cœurs du processeur.
Sous Windows ou macOS, adapte les commandes au système (chemins, `python` ou `python3`).
Si le shell est zsh, il ne découpe pas les variables non quotées : utilise des tableaux.

**Passe 1 — les 2 min 30 avant l'appui (rapide, trouve ~30 % des événements)**
1. Pour chaque séquence : `python3 -I mosaic.py <SC>/<SEQ> <S>/m/<SEQ>` → planches 6 caméras,
   une image toutes les 5 s, en parallèle (xargs -P).
2. Découpe en lots de ~10 séquences et confie chaque lot à un sous-agent `general-purpose`
   (plusieurs en parallèle) avec : « Lis d'abord les consignes : <S>/consignes_passe1.md. Ton lot s'appelle lot_XX ;
   ses séquences sont listées dans <S>/lots/lot_XX. Écris <S>/results/lot_XX.json. Lecture seule sur la clé. »
3. Vérifie que les résultats couvrent toutes les séquences, une fois chacune.
4. `python3 -I ranger.py --dry` puis, si 0 problème, `python3 -I ranger.py` :
   trouvé → `Tri/evenements/…` + reste dans `Tri/a_supprimer/<SEQ>` ; rien → `Tri/a_verifier/<SEQ>`.

**Passe 2 — la vidéo entière pour tout ce qui est dans `a_verifier`**
1. `python3 -I frontstrip.py <T>/a_verifier/<SEQ> <S>/f/<SEQ>` → caméra avant sur toute la durée,
   1 image / 2 s, 30 images par planche.
2. Lots de 5 séquences, un sous-agent par lot, avec `consignes_passe2.md` → `<S>/results2/lot2_XX.json`.
   Les sous-agents zooment sur les 6 caméras autour d'un moment suspect avec
   `mosaic.py <dossier> <sortie> @HH:MM:SS 2`.
3. Vérifie la couverture, puis `ranger2.py --dry` puis `ranger2.py` :
   trouvé (y compris `doute_…`) → `Tri/evenements/` ; rien → toute la séquence dans `Tri/a_supprimer/` avec `note.txt`.
4. Supprime le dossier `a_verifier` vide.

**Regroupement final**
1. `python3 -I completer.py --dry` puis `python3 -I completer.py` (variables `TRI_TRAVAIL` et `TRI_DEST`) :
   pour chaque événement, va chercher tous les clips/caméras listés, même s'ils sont dans le dossier
   d'une séquence voisine ou dans `a_supprimer` (une scène peut être à cheval sur plusieurs dossiers).
2. `python3 -I fusionner.py --dry` puis `python3 -I fusionner.py` : fusionne en un seul dossier les
   événements qui partagent un clip ou qui se suivent à moins d'1 min (plusieurs appuis pendant une
   même scène qui dure, ou un événement juste après un autre). Les descriptions sont mises bout à bout ;
   les fichiers en double vont dans `Tri/a_supprimer/_doublons/` (rien n'est effacé).

**Pendant le travail :** montre-moi une barre de progression (planches / analyse / rangement) et
donne-moi régulièrement le compte d'événements trouvés et de doutes.

**À la fin :** un tableau récapitulatif (nombre de dossiers et taille de `evenements` et `a_supprimer`,
événements nets vs doutes, place libre sur la clé), quelques exemples marquants, et demande-moi si je veux
vider `a_supprimer` (sans le faire tant que je n'ai pas dit oui).

Si un dossier `Tri/` existe déjà sur la clé (tri précédent), ne le mélange pas : demande-moi si on le
complète ou si on crée `Tri_<date du jour>/`.

Réponds-moi dans la langue dans laquelle je t'écris.
