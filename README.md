# Tesla Dashcam: Sort & Decrypt

Batch-decrypt encrypted Tesla dashcam clips locally, and automatically sort the footage into
named events with Claude Code.

[English](#english) · [Français](#français)

> 🇫🇷 **La version française de ce document se trouve plus bas : [aller à la version française](#français).**

---

## English

### Overview

A Tesla records six cameras onto a USB drive. Each press of the dashcam button saves about ten
minutes of footage, so a drive quickly fills up with hundreds of gigabytes that nobody has time
to watch. Since firmware 2026.20, the car can also encrypt these files. They then no longer play
on a computer, and the car decrypts them one clip at a time.

This project contains two independent tools:

| Tool | What it does | Needs |
|---|---|---|
| **Decrypt** ([`outils/dechiffrer.py`](outils/dechiffrer.py)) | Decrypts a whole drive in one command, in about the time it takes to copy it | Python and a Tesla account |
| **Sort** ([`PROMPT.md`](PROMPT.md) and the scripts in [`outils/`](outils/)) | Reviews the footage, keeps only real events, keeps only the cameras that show them, and files each event in a folder named after what happened | [Claude Code](https://claude.com/claude-code) |

You can use the decryption tool on its own.

### Requirements

- Linux, Python 3.10 or later, and `ffmpeg`
- The Python packages `cryptography` (decryption) and `pillow` (sorting)

On Ubuntu or Debian:

```bash
sudo apt install python3-cryptography python3-pil ffmpeg
git clone https://github.com/sanaggar/tesla-dashcam-sort-and-decrypt.git
cd tesla-dashcam-sort-and-decrypt
```

### Decrypting clips

You will use a **terminal** (the command-line window: on Ubuntu, press `Ctrl+Alt+T`) and
**Google Chrome**. Allow about 2 minutes of setup, then one to two hours of processing for a
full drive.

**Step 1: dry run.** Plug the USB drive into the computer. In the terminal, from the project
folder, run:

```bash
python3 -I outils/dechiffrer.py /media/$USER/TESLADRIVE/TeslaCam ~/TeslaCam_decrypted --test
```

This only reads the drive: nothing is sent and nothing is written. It shows how many encrypted
videos it found and their total size. If the drive has another name, find it with
`ls /media/$USER` and replace `TESLADRIVE`. Check that the computer has at least that much
free space with `df -h ~`.

**Step 2: get your token.** Tesla keeps the decryption keys and gives them only to the owner of
the car. The token is a temporary pass, valid for a few hours, that proves you are that owner.
It works like a password: keep it to yourself.

1. In Chrome, go to https://dashcam.tesla.com and sign in with your Tesla account.
2. Press **F12**. A developer panel opens, usually on the right.
3. At the top of that panel, click the **Network** tab.
4. On the web page, click **Browse files** and choose **one** video from the drive
   (in `TeslaCam/EncryptedClips/SavedClips/…`).
5. A line named **batch** appears in the Network list. Click it.
6. In the **Headers** tab that opens, scroll to **Request Headers** and find the
   `authorization` line. Select its whole value (a very long text starting with `Bearer`)
   and copy it with `Ctrl+C`.

**Step 3: decrypt.** Back in the terminal, run:

```bash
python3 -I outils/dechiffrer.py /media/$USER/TESLADRIVE/TeslaCam ~/TeslaCam_decrypted
```

1. When the tool asks for the token, click inside the terminal, paste it with
   `Ctrl+Shift+V` (or right-click, then **Paste**), and press `Enter` **once**.
   **Nothing appears while you paste.** This is normal: the input is hidden so the token is
   never shown on screen or saved in the terminal history.
2. The tool shows what the token allows and how long it remains valid. If the token could
   also control the car, it stops and asks for confirmation.
3. A progress bar shows the remaining time. Keep the drive plugged in and the computer awake.

The decrypted videos are in `~/TeslaCam_decrypted`, organised as on the drive. If the run
stops, or if the token expires, get a new token and run the same command again: finished
files are skipped. The full French guide is in [`DECHIFFRER.md`](DECHIFFRER.md).

To stop encryption of future recordings, go to **Controls > Safety > Encrypt Dashcam
Recordings** in the car.

### Sorting footage

Open Claude Code in the project folder and type:

> Read PROMPT.md and run the sort.

The result goes in a `Tri/` folder:

- `evenements/<date>_<event_name>/` ("events"): one folder per event, holding only the relevant
  cameras and minutes, plus a `description.txt` that says what happens, when, and on which
  camera. Uncertain cases are kept too, with a name starting with `doute_` ("doubt").
- `a_supprimer/` ("to delete"): everything else, with a `note.txt` that explains why.
  Nothing is deleted without your approval.

The review is done in two passes:

1. Contact sheets of the six cameras over the 2½ minutes before each button press.
2. For sequences where nothing was found, the front camera over the whole video. The button is
   often pressed late, sometimes several minutes after the event.

The prompt and the review instructions are written in French. Claude Code follows them and
replies in the language you use.

### Security and privacy

**The decryption tool sends nothing to anyone but Tesla.** It contacts a single address,
`https://dashcam.tesla.com`, which is fixed in the code. There is no analytics, no telemetry
and no third-party server. You can check this in [`outils/dechiffrer.py`](outils/dechiffrer.py):
it is one short file with no dependency other than Python's `cryptography` package.

| Data | Where it goes |
|---|---|
| Your videos | Nowhere. They are decrypted on your computer. |
| Your token | Only to Tesla, to ask for the keys. Never displayed or written to disk, and not kept in the terminal history. |
| Each clip's identifier and ownership details (VIN, key ID, timestamp, wrapped key, public key) | Only to Tesla. They are already in each file's header and Tesla needs them to return the key. |
| Your Tesla password | Never requested. You sign in on Tesla's own website. |

Other safeguards:
- The USB drive is only read. Decrypted copies are written to a separate folder.
- Before using the token, the tool decodes it locally and shows what it allows. If it could
  control the car, the tool asks for confirmation.
- A wrong key is detected from the MP4 header, and an interrupted run leaves no partial file.

**Sorting is different.** It relies on Claude Code, which sends still images extracted from
your videos (contact sheets) to Anthropic so that Claude can analyse them. Do not use the
sorting step on footage you do not want to share with that service. The decryption tool does
not involve Claude at all.

### Limitations

- Only `.mp4` videos are decrypted. The small `event.json` and `thumb.png` files use an
  undocumented variant of the format and are copied as they are. The event time can be read
  from the folder name.
- Tested on Linux only.
- This is an unofficial project, not affiliated with Tesla. Use it only on your own recordings.

### Credits and license

The encryption format was documented by
[crstian19/tesla-dashcam-decrypt-go](https://github.com/crstian19/tesla-dashcam-decrypt-go) and
[XGxF3/tesla-dashcam-decrypt](https://github.com/XGxF3/tesla-dashcam-decrypt), both MIT. The
decryption tool here is an independent Python implementation, checked against the reference
file from crstian19's test suite.

Released under the MIT license. See [`LICENSE`](LICENSE).

---

## Français

### Présentation

Une Tesla enregistre six caméras sur une clé USB. Chaque appui sur le bouton de la caméra
embarquée sauvegarde une dizaine de minutes de vidéo : la clé se remplit vite de centaines de
gigaoctets que personne n'a le temps de regarder. Depuis le firmware 2026.20, la voiture peut
aussi chiffrer ces fichiers. Ils ne se lisent alors plus sur un ordinateur, et la voiture ne les
déchiffre qu'un par un.

Ce projet contient deux outils indépendants :

| Outil | Ce qu'il fait | Nécessite |
|---|---|---|
| **Déchiffrement** ([`outils/dechiffrer.py`](outils/dechiffrer.py)) | Déchiffre toute une clé en une seule commande, à peu près en la durée d'une copie | Python et un compte Tesla |
| **Tri** ([`PROMPT.md`](PROMPT.md) et les scripts de [`outils/`](outils/)) | Regarde les vidéos, ne garde que les vrais événements et les caméras qui les montrent, et range chaque événement dans un dossier nommé d'après ce qui s'est passé | [Claude Code](https://claude.com/claude-code) |

L'outil de déchiffrement s'utilise seul.

### Prérequis

- Linux, Python 3.10 ou plus récent, et `ffmpeg`
- Les paquets Python `cryptography` (déchiffrement) et `pillow` (tri)

Sous Ubuntu ou Debian :

```bash
sudo apt install python3-cryptography python3-pil ffmpeg
git clone https://github.com/sanaggar/tesla-dashcam-sort-and-decrypt.git
cd tesla-dashcam-sort-and-decrypt
```

### Déchiffrer les clips

Il faut un **terminal** (la fenêtre de commandes : sous Ubuntu, `Ctrl+Alt+T`) et **Google
Chrome**. Comptez 2 minutes de préparation, puis une à deux heures de traitement pour une clé
pleine.

**Étape 1 : essai à blanc.** Branchez la clé USB sur l'ordinateur. Dans le terminal, depuis le
dossier du projet, lancez :

```bash
python3 -I outils/dechiffrer.py /media/$USER/TESLADRIVE/TeslaCam ~/TeslaCam_dechiffre --test
```

Cette commande lit seulement la clé : rien n'est envoyé ni écrit. Elle affiche le nombre de
vidéos chiffrées trouvées et leur taille totale. Si la clé porte un autre nom, retrouvez-le avec
`ls /media/$USER` et remplacez `TESLADRIVE`. Vérifiez que l'ordinateur a au moins autant de
place libre avec `df -h ~`.

**Étape 2 : récupérer votre jeton.** Tesla conserve les clés de déchiffrement et ne les donne
qu'au propriétaire de la voiture. Le jeton est un laissez-passer temporaire, valable quelques
heures, qui prouve que vous êtes ce propriétaire. Il se traite comme un mot de passe : ne le
communiquez à personne.

1. Dans Chrome, allez sur https://dashcam.tesla.com et connectez-vous avec votre compte Tesla.
2. Appuyez sur **F12**. Un panneau de développement s'ouvre, en général à droite.
3. En haut de ce panneau, cliquez sur l'onglet **Network** (ou **Réseau**).
4. Sur la page, cliquez sur **Parcourir les fichiers** et choisissez **une seule** vidéo de la
   clé (dans `TeslaCam/EncryptedClips/SavedClips/…`).
5. Une ligne nommée **batch** apparaît dans la liste Network. Cliquez dessus.
6. Dans l'onglet **Headers** (**En-têtes**) qui s'ouvre, descendez jusqu'à **Request Headers**
   et trouvez la ligne `authorization`. Sélectionnez toute sa valeur (un très long texte qui
   commence par `Bearer`) et copiez-la avec `Ctrl+C`.

**Étape 3 : déchiffrer.** De retour dans le terminal, lancez :

```bash
python3 -I outils/dechiffrer.py /media/$USER/TESLADRIVE/TeslaCam ~/TeslaCam_dechiffre
```

1. Quand l'outil demande le jeton, cliquez dans le terminal, collez-le avec `Ctrl+Maj+V`
   (ou clic droit, puis **Coller**) et appuyez **une seule fois** sur `Entrée`.
   **Rien ne s'affiche pendant le collage.** C'est normal : la saisie est masquée, pour que le
   jeton n'apparaisse jamais à l'écran ni dans l'historique du terminal.
2. L'outil affiche ce que le jeton autorise et combien de temps il reste valable. Si le jeton
   permet aussi de commander la voiture, il s'arrête et demande confirmation.
3. Une barre de progression indique le temps restant. Gardez la clé branchée et l'ordinateur
   allumé.

Les vidéos déchiffrées se trouvent dans `~/TeslaCam_dechiffre`, organisées comme sur la clé. Si
le traitement s'arrête ou si le jeton expire, récupérez un nouveau jeton et relancez la même
commande : les fichiers déjà faits sont sautés. La notice complète est dans
[`DECHIFFRER.md`](DECHIFFRER.md).

Pour ne plus chiffrer les prochains enregistrements, dans la voiture : **Contrôles > Sécurité >
Chiffrer les enregistrements de la caméra embarquée**.

### Trier les vidéos

Ouvrez Claude Code dans le dossier du projet et écrivez :

> Lis PROMPT.md et fais le tri.

Le résultat est rangé dans un dossier `Tri/` :

- `evenements/<date>_<nom_de_l_evenement>/` : un dossier par événement, avec seulement les
  caméras et les minutes utiles, plus un `description.txt` qui indique ce qui se passe, à quelle
  heure et sur quelle caméra. Les cas incertains sont gardés aussi, avec un nom qui commence par
  `doute_`.
- `a_supprimer/` : tout le reste, avec un `note.txt` qui explique pourquoi. Rien n'est effacé
  sans votre accord.

L'analyse se fait en deux passes :

1. Des planches d'images des six caméras sur les 2 min 30 qui précèdent chaque appui.
2. Pour les séquences sans résultat, la caméra avant sur toute la vidéo. Le bouton est souvent
   appuyé tard, parfois plusieurs minutes après l'événement.

### Sécurité et confidentialité

**L'outil de déchiffrement n'envoie rien à personne d'autre que Tesla.** Il ne contacte qu'une
seule adresse, `https://dashcam.tesla.com`, fixée dans le code. Il n'y a ni statistiques
d'utilisation, ni télémétrie, ni serveur tiers. C'est vérifiable dans
[`outils/dechiffrer.py`](outils/dechiffrer.py) : un seul fichier court, sans autre dépendance
que le paquet Python `cryptography`.

| Donnée | Où elle va |
|---|---|
| Vos vidéos | Nulle part. Elles sont déchiffrées sur votre ordinateur. |
| Votre jeton | Uniquement chez Tesla, pour demander les clés. Jamais affiché, jamais écrit sur le disque, et absent de l'historique du terminal. |
| L'identifiant et les informations de propriété de chaque clip (VIN, numéro de clé, horodatage, clé emballée, clé publique) | Uniquement chez Tesla. Elles figurent déjà dans l'en-tête de chaque fichier, et Tesla en a besoin pour renvoyer la clé. |
| Votre mot de passe Tesla | Jamais demandé. La connexion se fait sur le site de Tesla. |

Autres garanties :
- La clé USB est seulement lue. Les copies déchiffrées sont écrites dans un autre dossier.
- Avant de se servir du jeton, l'outil le décode sur place et affiche ce qu'il autorise. S'il
  permet de commander la voiture, l'outil demande confirmation.
- Une mauvaise clé est détectée grâce à l'en-tête MP4, et une interruption ne laisse aucun
  fichier à moitié écrit.

**Le tri fonctionne autrement.** Il repose sur Claude Code, qui envoie à Anthropic des images
extraites de vos vidéos (planches d'images) pour que Claude les analyse. N'utilisez pas l'étape
de tri sur des vidéos que vous ne souhaitez pas partager avec ce service. L'outil de
déchiffrement, lui, n'utilise pas du tout Claude.

### Limites

- Seules les vidéos `.mp4` sont déchiffrées. Les petits fichiers `event.json` et `thumb.png`
  utilisent une variante non documentée du format et sont copiés tels quels. L'heure de
  l'événement se lit dans le nom du dossier.
- Testé uniquement sous Linux.
- Projet non officiel, sans lien avec Tesla. À utiliser uniquement sur ses propres enregistrements.

### Crédits et licence

Le format de chiffrement a été documenté par
[crstian19/tesla-dashcam-decrypt-go](https://github.com/crstian19/tesla-dashcam-decrypt-go) et
[XGxF3/tesla-dashcam-decrypt](https://github.com/XGxF3/tesla-dashcam-decrypt), tous deux sous
licence MIT. L'outil de déchiffrement de ce dépôt est une implémentation indépendante en Python,
vérifiée sur le fichier de référence des tests de crstian19.

Publié sous licence MIT. Voir [`LICENSE`](LICENSE).
