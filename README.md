# Tesla Dashcam: Sort & Decrypt

Batch-decrypt encrypted Tesla dashcam clips on your own computer (Windows, macOS or Linux),
and automatically sort the footage into named events with Claude Code.

**Website with the illustrated guide:** https://sanaggar.github.io/tesla-dashcam-sort-and-decrypt/en/ · [version française](https://sanaggar.github.io/tesla-dashcam-sort-and-decrypt/)

[🇬🇧 English](#english) · [🇫🇷 Français](#français)

> 🇫🇷 **La version française de ce document se trouve plus bas : [aller à la version française](#français).**

---

<a name="english"></a>

## 🇬🇧 English

### Overview

A Tesla records six cameras onto a USB drive. Each press of the dashcam button saves about ten
minutes of footage, so a drive quickly fills up with tens of gigabytes of footage that nobody has time
to watch. Since firmware 2026.20, the car can also encrypt these files. They then no longer play
on a computer, and the car decrypts them only one clip at a time.

This project contains two independent tools:

| Tool | What it does | What you need |
|---|---|---|
| **Decrypt** ([`outils/dechiffrer.py`](outils/dechiffrer.py)) | Decrypts a whole USB drive with one command. | A computer, a web browser (Chrome or Edge) and your Tesla account |
| **Sort** ([`PROMPT.md`](PROMPT.md) and the scripts in [`outils/`](outils/)) | Reviews the footage, keeps only real events and the cameras that show them, and files each event in a folder named after what happened. | [Claude Code](https://claude.com/claude-code) |

The decryption tool works on its own. You do not need Claude Code to use it.

### Decrypting your clips, step by step

**Before you start, you need:**

- a computer running Windows 10 or 11, macOS, or Linux;
- a web browser: Chrome or Edge recommended;
- the email and password of the Tesla account linked to the car;
- the car's USB drive;
- as much free space as the drive's videos, on the computer or an external drive.

The first time, setup takes about 10 minutes. Decrypting then takes from a few minutes to
one or two hours for a large, full drive, and you can leave the computer alone during that time.

**👇 Choose your system below** (click its name to open the guide).

<details>
<summary><h3>🪟 Windows 10 / 11</h3> &nbsp;👈 click to open the step-by-step guide</summary>

#### Part 1: one-time setup

1. **Install Python** (the language the tool is written in).
   Open the **Microsoft Store** from the Start menu, search for **Python**, choose the latest
   **Python 3** published by the *Python Software Foundation*, and click **Get** or **Install**.
2. **Download this project.**
   At the top of this GitHub page, click the green **Code** button, then **Download ZIP**.
   Open your **Downloads** folder, right-click the file `tesla-dashcam-sort-and-decrypt-main.zip`,
   choose **Extract All…**, then **Extract**. A folder `tesla-dashcam-sort-and-decrypt-main` appears.
3. **Open a terminal in that folder.** A terminal is a window where you type commands.
   Open the `tesla-dashcam-sort-and-decrypt-main` folder (you should see `README.md` and an
   `outils` folder inside), then right-click an empty area of the window:
   - Windows 11: choose **Open in Terminal**;
   - Windows 10: hold the **Shift** key while right-clicking, then choose
     **Open PowerShell window here**.
4. **Install the decryption component.** Copy the line below, paste it into the terminal with
   **Ctrl+V** (or a right-click), then press **Enter**:

   ```
   python -m pip install cryptography
   ```

   Wait until you see `Successfully installed` (or `Requirement already satisfied`).

#### Part 2: decrypt a drive

5. **Plug the Tesla USB drive** into the computer. If Windows shows a pop-up about the drive,
   close it.
6. **Dry run.** In the terminal, paste this line and press **Enter**:

   ```
   python -I outils\dechiffrer.py --test
   ```

   The tool finds the drive by itself and shows a line such as
   `Tesla drive / clé Tesla : E:\TeslaCam`, then the number of encrypted videos. Nothing is sent
   and nothing is written at this stage.
7. **Get your token** from your browser (Chrome or Edge):
   1. Go to https://dashcam.tesla.com and sign in with your Tesla account.
   2. Press **F12**. A panel opens next to the page.
   3. At the top of the panel, click **Network**. If you do not see it, click **>>** first.
   4. On the page, click **Browse files**, open the Tesla drive (`E:` for example), then
      `TeslaCam` > `EncryptedClips` > `SavedClips` > any folder, and choose **one** file ending in `.mp4`.
   5. A line named **batch** appears in the panel. Click it.
   6. In the **Headers** tab, scroll down to **Request Headers** and find **authorization**.
      Select its whole value with the mouse (a very long text starting with `Bearer`) and copy it
      with **Ctrl+C**.
8. **Decrypt.** Back in the terminal, paste this line and press **Enter**:

   ```
   python -I outils\dechiffrer.py
   ```

   When the tool asks for the token, paste it with **Ctrl+V** (or a right-click) and press
   **Enter** once. **Nothing appears on screen when you paste.** This is normal: the token is
   hidden on purpose.
9. **Wait.** A progress bar shows the time left. Keep the drive plugged in, and keep a laptop
   on mains power so it does not go to sleep.
10. **Open your videos.** In File Explorer, type `%USERPROFILE%\TeslaCam_decrypted` in the
    address bar and press **Enter**. Your videos are in `EncryptedClips\SavedClips`, in one
    folder per event, organised as on the drive.

**If something goes wrong**

- *`python` is not recognized*, or typing `python` opens the Microsoft Store: Python is not
  installed yet. Do step 1, then close the terminal and open it again.
- *No Tesla drive found*: wait a few seconds after plugging in the drive and try again. You can
  also give the drive's letter yourself: `python -I outils\dechiffrer.py E:\`
- *Token rejected or expired*: get a new token (step 7) and run step 8 again. Videos already
  decrypted are skipped.

</details>

<details>
<summary><h3>🍎 macOS</h3> &nbsp;👈 click to open the step-by-step guide</summary>

#### Part 1: one-time setup

1. **Install Python** (the language the tool is written in).
   Go to https://www.python.org/downloads/, click **Download Python 3…**, open the downloaded
   file and follow the installer.
   When it finishes, a Finder window opens: **double-click `Install Certificates.command`**.
   This lets Python connect securely to Tesla. You can also find it later in
   **Applications > Python 3.x**.
2. **Download this project.**
   At the top of this GitHub page, click the green **Code** button, then **Download ZIP**.
   The Mac unzips it into your **Downloads** folder as `tesla-dashcam-sort-and-decrypt-main`.
   If you only see a `.zip` file, double-click it.
3. **Open a terminal in that folder.** A terminal is a window where you type commands.
   Press **Cmd+Space**, type `Terminal` and press **Enter**. In the window that opens, type
   `cd` followed by a space, then **drag the `tesla-dashcam-sort-and-decrypt-main` folder from
   Finder into the Terminal window**, and press **Enter**.
4. **Install the decryption component.** Copy the line below, paste it into Terminal with
   **Cmd+V**, then press **Enter**:

   ```
   python3 -m pip install cryptography
   ```

   Wait until you see `Successfully installed` (or `Requirement already satisfied`).

#### Part 2: decrypt a drive

5. **Plug the Tesla USB drive** into the Mac.
6. **Dry run.** In Terminal, paste this line and press **Enter**:

   ```
   python3 -I outils/dechiffrer.py --test
   ```

   If macOS asks whether Terminal may access files on a removable volume, click **Allow**.
   The tool finds the drive by itself and shows a line such as
   `Tesla drive / clé Tesla : /Volumes/TESLADRIVE/TeslaCam`, then the number of encrypted
   videos. Nothing is sent and nothing is written at this stage.
7. **Get your token** from your browser (Chrome or Edge):
   1. Go to https://dashcam.tesla.com and sign in with your Tesla account.
   2. Press **Cmd+Option+I**. A panel opens next to the page.
   3. At the top of the panel, click **Network**. If you do not see it, click **>>** first.
   4. On the page, click **Browse files**, open the Tesla drive, then `TeslaCam` >
      `EncryptedClips` > `SavedClips` > any folder, and choose **one** file ending in `.mp4`.
   5. A line named **batch** appears in the panel. Click it.
   6. In the **Headers** tab, scroll down to **Request Headers** and find **authorization**.
      Select its whole value with the mouse (a very long text starting with `Bearer`) and copy it
      with **Cmd+C**.
8. **Decrypt.** Back in Terminal, paste this line and press **Enter**:

   ```
   caffeinate -i python3 -I outils/dechiffrer.py
   ```

   (`caffeinate -i` keeps the Mac awake until the end.) When the tool asks for the token, paste
   it with **Cmd+V** and press **Enter** once. **Nothing appears on screen when you paste.** This
   is normal: the token is hidden on purpose.
9. **Wait.** A progress bar shows the time left. Keep the drive plugged in.
10. **Open your videos.** In Finder, choose **Go > Home**, then open `TeslaCam_decrypted`. Your
    videos are in `EncryptedClips/SavedClips`, in one folder per event, organised as on the drive.

**If something goes wrong**

- *`command not found: python3`*: Python is not installed yet. Do step 1, then open a new
  Terminal window.
- *A message about Tesla's HTTPS certificate*: do the end of step 1
  (`Install Certificates.command`), then try again.
- *No Tesla drive found*: wait a few seconds after plugging in the drive and try again.
- *Token rejected or expired*: get a new token (step 7) and run step 8 again. Videos already
  decrypted are skipped.

</details>

<details>
<summary><h3>🐧 Linux</h3> &nbsp;👈 click to open the step-by-step guide</summary>

#### Part 1: one-time setup

1. **Install the decryption component.** Python is already installed on most distributions.
   On Ubuntu or Debian, open a terminal (**Ctrl+Alt+T**) and run:

   ```bash
   sudo apt install python3-cryptography
   ```

   On other distributions: `python3 -m pip install --user cryptography`.
2. **Download this project**, either with the green **Code > Download ZIP** button (then extract
   it), or with git:

   ```bash
   git clone https://github.com/sanaggar/tesla-dashcam-sort-and-decrypt.git
   ```

3. **Open a terminal in the project folder**: right-click inside the folder and choose
   **Open in Terminal**, or run `cd tesla-dashcam-sort-and-decrypt`.

#### Part 2: decrypt a drive

4. **Plug the Tesla USB drive** into the computer.
5. **Dry run** (nothing is sent or written). The tool finds the drive under `/media` or
   `/run/media` by itself:

   ```bash
   python3 -I outils/dechiffrer.py --test
   ```

6. **Get your token** from your browser (Chrome or Edge):
   1. Go to https://dashcam.tesla.com and sign in with your Tesla account.
   2. Press **F12**, then click the **Network** tab.
   3. On the page, click **Browse files** and choose **one** `.mp4` file from
      `TeslaCam/EncryptedClips/SavedClips/…` on the drive.
   4. Click the **batch** line. In **Headers > Request Headers**, copy the whole value of
      **authorization** (it starts with `Bearer`).
7. **Decrypt:**

   ```bash
   python3 -I outils/dechiffrer.py
   ```

   Paste the token with **Ctrl+Shift+V** (or a right-click) and press **Enter** once. Nothing
   appears when you paste: the input is hidden on purpose.
8. **Wait** for the progress bar to finish. The videos are in `~/TeslaCam_decrypted`, organised
   as on the drive.

You can also choose the folders yourself:
`python3 -I outils/dechiffrer.py /media/$USER/TESLADRIVE/TeslaCam ~/Videos/TeslaCam`

</details>

**Good to know, on every system**

- The token is a temporary pass, valid for a few hours, that proves to Tesla that you own the
  car. Treat it like a password and never share it. Before using it, the tool shows what it
  allows. If it could also control the car, the tool stops and asks for confirmation.
- If the decryption stops (computer asleep, drive unplugged, token expired), run the same
  command again with a new token: videos already decrypted are skipped.
- **Not enough space on the computer, or you would rather keep the videos elsewhere?** Plug in
  an external drive or a USB drive before starting. The tool then lists the computer and each
  plugged-in disk with its free space, and you type the number of your choice. The videos go to
  a `TeslaCam_decrypted` folder on that disk. The Tesla drive is never offered, and a disk that
  is read only or too small cannot be chosen. Nothing already on the disk is changed or deleted.
- To stop encrypting future recordings, go to **Controls > Safety > Encrypt Dashcam
  Recordings** in the car.

### Sorting the footage

The sorting tool watches the footage for you. For every press of the dashcam button, it finds what
happened, keeps only the minutes and cameras that show it, and files it in a folder with a clear
name such as `2026-01-15_scooter_double_par_la_droite` (folder names are in French: here,
"scooter overtaking on the right"). Everything else is set aside for deletion, and **nothing is deleted without your approval**.

It runs inside [Claude Code](https://claude.com/claude-code), Anthropic's AI assistant: Claude
looks at still images taken from the videos, much as you would skim through them yourself.

<details>
<summary><h3>🧰 What you need before you start</h3> &nbsp;👈 click to open</summary>

- **Claude Code**, installed from https://claude.com/claude-code. It requires a paid Claude plan
  (Pro or higher) or an Anthropic API account. The desktop app and the terminal version both work.
- **The project folder**, downloaded as described in the decryption guide above.
- **Readable videos.** If your car encrypts its recordings (an `EncryptedClips` folder on the
  drive), decrypt them first with the decryption tool. Claude then sorts the decrypted copies in
  `TeslaCam_decrypted`.
- **Two small tools** that read the videos: `ffmpeg` and the Python package `pillow`. You do not
  need to install them in advance: Claude checks for them at the start and tells you exactly what
  to install on your system if one is missing.

</details>

<details>
<summary><h3>⚙️ How the sort works, step by step</h3> &nbsp;👈 click to open</summary>

**1. You start the sort.** Plug the Tesla drive into the computer, open Claude Code in the project
folder (in the desktop app, choose that folder; in a terminal, go into it and type `claude`), then
type:

> Read PROMPT.md and run the sort.

From there, Claude does the work and tells you what it is doing. You can follow along or leave it
running.

**2. Claude checks everything first.** It finds the drive, checks that the videos can be read (if
they are encrypted, it stops and asks you to decrypt them), checks that `ffmpeg` and `pillow` are
installed and that there is enough free space, and asks you what to do if a previous sort is
already there. It only looks at `SavedClips`, the recordings you saved with the button or the horn.

**3. First pass: the moments just before each press.** For each saved recording, Claude builds
contact sheets: one image every 5 seconds from all six cameras, over the 2½ minutes before you
pressed the button. Several helper agents review these sheets in parallel, starting with the last
seconds. When a moment looks suspicious, they zoom in with one image every 2 seconds. For each
recording they note whether there is an event, what happens, at what time, and which cameras show it.
For every event they check all six cameras so that every angle that shows it is kept (for a crash on
the motorway: front, right pillar, right repeater and back). If someone is hanging around the car, all
six cameras are kept. If the action lasts more than 15 seconds, they go back to where it starts and
forward to where it ends, and keep every minute in between.
When you pressed the button several times during one scene, or one event follows another, the
results are merged into a single folder at the end, even if the footage was spread across several
recordings.
During this review, nothing on the drive is changed.

**4. Filing the first results.** Claude first does a dry run to check that every file will go to
the right place, then files for real:

- event found: the cameras and minutes that show it go to `Tri/evenements/<date>_<name>/`, with a
  `description.txt`; the rest of that recording goes to `Tri/a_supprimer/`;
- nothing found: the whole recording goes to `Tri/a_verifier/` ("to check") for the second pass.

Files are moved, not copied, so this takes no extra space.

**5. Second pass: the whole video.** The button is often pressed late, sometimes several minutes
after the event. For each recording left in `a_verifier`, Claude goes through the front camera over
the full ten minutes, one image every 2 seconds, and zooms in on all six cameras around any
suspicious moment.

- event found: filed in `Tri/evenements/` as in step 4. If Claude is not sure, the folder name
  starts with `doute_` ("doubt") so that you can check it yourself;
- still nothing: the whole recording goes to `Tri/a_supprimer/`, with a `note.txt` explaining
  what was checked.

**6. While it runs**, Claude shows progress bars and regularly tells you how many events and doubts
it has found so far.

**7. At the end**, Claude gives you a summary table (number and size of the folders kept and set
aside, clear events versus doubts, free space on the drive) and a few notable examples. It then
asks whether you want to empty `a_supprimer`, and does nothing until you say yes.

**8. Your turn to check.** Watch the `doute_` folders, skim the notes in `a_supprimer`, and move
back anything you want to keep. Then delete `a_supprimer` yourself or tell Claude to do it.

</details>

<details>
<summary><h3>📁 What the result looks like</h3> &nbsp;👈 click to open</summary>

The `Tri` folder is created on the drive, or in `TeslaCam_decrypted` if you decrypted the videos
first. Folder names are in French: `evenements` means "events", `a_supprimer` means "to delete".

```
Tri/
├── evenements/
│   ├── 2026-01-15_scooter_double_par_la_droite/
│   │   ├── 2026-01-15_08-29-41-front.mp4
│   │   ├── 2026-01-15_08-29-41-right_repeater.mp4
│   │   ├── description.txt      what happens, when, on which camera
│   │   ├── event.json
│   │   └── thumb.png
│   └── 2026-01-16_doute_voiture_freine_brusquement/
│       └── ...                  uncertain: worth a look
└── a_supprimer/
    ├── 2026-01-15_08-30-12/     the unused cameras and minutes
    └── 2026-01-16_22-10-27/
        ├── ...
        └── note.txt             why nothing was kept
```

</details>

**Good to know**

- Sorting a full drive analyses thousands of images. It can take a few hours and uses a large part
  of your Claude plan's usage.
- To review the footage, Claude Code sends still images from your videos to Anthropic. See
  [Security and privacy](#security-and-privacy) below.
- The prompt and review instructions are written in French, but Claude replies in the language you
  write in.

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
| Your Tesla password | Never requested by the tool. You sign in on Tesla's own website. |

Other safeguards:

- The USB drive is only read. Decrypted copies are written to a separate folder.
- A wrong key is detected from the MP4 header, and an interrupted run leaves no partial file.

**Sorting is different.** It relies on Claude Code, which sends still images extracted from
your videos (contact sheets) to Anthropic so that Claude can analyse them. Do not use the
sorting step on footage you do not want to share with that service. The decryption tool does
not involve Claude at all.

### Limitations

- Only `.mp4` videos are decrypted. The small `event.json` and `thumb.png` files use an
  undocumented variant of the format and are copied as they are. The event time can be read
  from the folder name.
- Decryption has been tested on Linux. Windows and macOS use the same code and are supported,
  but have not been tested on real hardware yet. If something does not work, please
  [open an issue](https://github.com/sanaggar/tesla-dashcam-sort-and-decrypt/issues).
- This is an unofficial project, not affiliated with Tesla. Use it only on your own recordings.

### Credits and license

The encryption format was documented by
[crstian19/tesla-dashcam-decrypt-go](https://github.com/crstian19/tesla-dashcam-decrypt-go) and
[XGxF3/tesla-dashcam-decrypt](https://github.com/XGxF3/tesla-dashcam-decrypt), both MIT. The
decryption tool here is an independent Python implementation, checked against the reference
file from crstian19's test suite.

Released under the MIT license. See [`LICENSE`](LICENSE).

---

<a name="français"></a>

## 🇫🇷 Français

### Présentation

Une Tesla enregistre six caméras sur une clé USB. Chaque appui sur le bouton de la caméra
embarquée sauvegarde une dizaine de minutes de vidéo : la clé se remplit vite de dizaines de
gigaoctets que personne n'a le temps de regarder. Depuis le firmware 2026.20, la voiture peut
aussi chiffrer ces fichiers. Ils ne se lisent alors plus sur un ordinateur, et la voiture ne les
déchiffre qu'un par un.

Ce projet contient deux outils indépendants :

| Outil | Ce qu'il fait | Ce qu'il faut |
|---|---|---|
| **Déchiffrement** ([`outils/dechiffrer.py`](outils/dechiffrer.py)) | Déchiffre toute une clé USB en une seule commande. | Un ordinateur, un navigateur web (Chrome ou Edge) et votre compte Tesla |
| **Tri** ([`PROMPT.md`](PROMPT.md) et les scripts de [`outils/`](outils/)) | Regarde les vidéos, ne garde que les vrais événements et les caméras qui les montrent, et range chaque événement dans un dossier nommé d'après ce qui s'est passé. | [Claude Code](https://claude.com/claude-code) |

L'outil de déchiffrement fonctionne seul : Claude Code n'est pas nécessaire pour l'utiliser.

### Déchiffrer vos clips, étape par étape

**Avant de commencer, il vous faut :**

- un ordinateur sous Windows 10 ou 11, macOS ou Linux ;
- un navigateur web : Chrome ou Edge conseillés ;
- l'adresse e-mail et le mot de passe du compte Tesla associé à la voiture ;
- la clé USB de la voiture ;
- autant de place libre que les vidéos de la clé, sur l'ordinateur ou un disque externe.

La première fois, l'installation prend une dizaine de minutes. Le déchiffrement prend ensuite de
quelques minutes à une ou deux heures pour une grosse clé pleine, sans rien avoir à faire pendant ce temps.

**👇 Choisissez votre système ci-dessous** (cliquez sur son nom pour ouvrir le guide).

<details>
<summary><h3>🪟 Windows 10 / 11</h3> &nbsp;👈 cliquez pour ouvrir le guide pas à pas</summary>

#### Partie 1 : installation (une seule fois)

1. **Installer Python** (le langage dans lequel l'outil est écrit).
   Ouvrez le **Microsoft Store** depuis le menu Démarrer, recherchez **Python**, choisissez le
   **Python 3** le plus récent publié par la *Python Software Foundation*, puis cliquez sur
   **Obtenir** ou **Installer**.
2. **Télécharger ce projet.**
   En haut de cette page GitHub, cliquez sur le bouton vert **Code**, puis sur
   **Download ZIP**. Ouvrez votre dossier **Téléchargements**, faites un clic droit sur le
   fichier `tesla-dashcam-sort-and-decrypt-main.zip`, choisissez **Extraire tout…**, puis
   **Extraire**. Un dossier `tesla-dashcam-sort-and-decrypt-main` apparaît.
3. **Ouvrir un terminal dans ce dossier.** Un terminal est une fenêtre dans laquelle on tape
   des commandes. Ouvrez le dossier `tesla-dashcam-sort-and-decrypt-main` (vous devez y voir
   `README.md` et un dossier `outils`), puis faites un clic droit dans une zone vide de la fenêtre :
   - Windows 11 : choisissez **Ouvrir dans le Terminal** ;
   - Windows 10 : maintenez la touche **Maj** enfoncée pendant le clic droit, puis choisissez
     **Ouvrir la fenêtre PowerShell ici**.
4. **Installer le composant de déchiffrement.** Copiez la ligne ci-dessous, collez-la dans le
   terminal avec **Ctrl+V** (ou un clic droit), puis appuyez sur **Entrée** :

   ```
   python -m pip install cryptography
   ```

   Attendez de voir `Successfully installed` (ou `Requirement already satisfied`).

#### Partie 2 : déchiffrer une clé

5. **Branchez la clé USB Tesla** sur l'ordinateur. Si Windows affiche une fenêtre à propos de
   la clé, fermez-la.
6. **Essai à blanc.** Dans le terminal, collez cette ligne et appuyez sur **Entrée** :

   ```
   python -I outils\dechiffrer.py --test
   ```

   L'outil trouve la clé tout seul et affiche une ligne comme
   `Tesla drive / clé Tesla : E:\TeslaCam`, puis le nombre de vidéos chiffrées. À ce stade,
   rien n'est envoyé ni écrit.
7. **Récupérez votre jeton** dans votre navigateur (Chrome ou Edge) :
   1. Allez sur https://dashcam.tesla.com et connectez-vous avec votre compte Tesla.
   2. Appuyez sur **F12**. Un panneau s'ouvre à côté de la page.
   3. En haut de ce panneau, cliquez sur **Network** (ou **Réseau**). S'il n'apparaît pas,
      cliquez d'abord sur **>>**.
   4. Sur la page, cliquez sur **Parcourir les fichiers**, ouvrez la clé Tesla (`E:` par
      exemple), puis `TeslaCam` > `EncryptedClips` > `SavedClips` > n'importe quel dossier, et
      choisissez **un seul** fichier qui se termine par `.mp4`.
   5. Une ligne nommée **batch** apparaît dans le panneau. Cliquez dessus.
   6. Dans l'onglet **Headers** (**En-têtes**), descendez jusqu'à **Request Headers** et
      trouvez **authorization**. Sélectionnez toute sa valeur à la souris (un très long texte qui
      commence par `Bearer`) et copiez-la avec **Ctrl+C**.
8. **Déchiffrez.** De retour dans le terminal, collez cette ligne et appuyez sur **Entrée** :

   ```
   python -I outils\dechiffrer.py
   ```

   Quand l'outil demande le jeton, collez-le avec **Ctrl+V** (ou un clic droit) et appuyez
   **une seule fois** sur **Entrée**. **Rien ne s'affiche quand vous collez.** C'est normal : le
   jeton est masqué volontairement.
9. **Patientez.** Une barre de progression indique le temps restant. Laissez la clé branchée,
   et gardez un ordinateur portable sur secteur pour qu'il ne se mette pas en veille.
10. **Ouvrez vos vidéos.** Dans l'Explorateur de fichiers, tapez
    `%USERPROFILE%\TeslaCam_decrypted` dans la barre d'adresse et appuyez sur **Entrée**. Vos
    vidéos se trouvent dans `EncryptedClips\SavedClips`, un dossier par événement, organisées
    comme sur la clé.

**En cas de problème**

- *`python` n'est pas reconnu*, ou taper `python` ouvre le Microsoft Store : Python n'est pas
  encore installé. Faites l'étape 1, puis fermez le terminal et rouvrez-le.
- *Aucune clé Tesla trouvée* : attendez quelques secondes après avoir branché la clé, puis
  réessayez. Vous pouvez aussi indiquer vous-même la lettre de la clé :
  `python -I outils\dechiffrer.py E:\`
- *Jeton refusé ou expiré* : récupérez un nouveau jeton (étape 7) et refaites l'étape 8. Les
  vidéos déjà déchiffrées sont sautées.

</details>

<details>
<summary><h3>🍎 macOS</h3> &nbsp;👈 cliquez pour ouvrir le guide pas à pas</summary>

#### Partie 1 : installation (une seule fois)

1. **Installer Python** (le langage dans lequel l'outil est écrit).
   Allez sur https://www.python.org/downloads/, cliquez sur **Download Python 3…**, ouvrez le
   fichier téléchargé et suivez l'installation.
   À la fin, une fenêtre du Finder s'ouvre : **double-cliquez sur `Install Certificates.command`**.
   Cela permet à Python de se connecter de façon sécurisée à Tesla. Ce fichier se trouve aussi
   dans **Applications > Python 3.x**.
2. **Télécharger ce projet.**
   En haut de cette page GitHub, cliquez sur le bouton vert **Code**, puis sur
   **Download ZIP**. Le Mac le décompresse dans votre dossier **Téléchargements** sous le nom
   `tesla-dashcam-sort-and-decrypt-main`. Si vous ne voyez qu'un fichier `.zip`, double-cliquez
   dessus.
3. **Ouvrir un terminal dans ce dossier.** Un terminal est une fenêtre dans laquelle on tape
   des commandes. Appuyez sur **Cmd+Espace**, tapez `Terminal` et appuyez sur **Entrée**. Dans
   la fenêtre qui s'ouvre, tapez `cd` suivi d'une espace, puis **faites glisser le dossier
   `tesla-dashcam-sort-and-decrypt-main` depuis le Finder dans la fenêtre du Terminal**, et
   appuyez sur **Entrée**.
4. **Installer le composant de déchiffrement.** Copiez la ligne ci-dessous, collez-la dans le
   Terminal avec **Cmd+V**, puis appuyez sur **Entrée** :

   ```
   python3 -m pip install cryptography
   ```

   Attendez de voir `Successfully installed` (ou `Requirement already satisfied`).

#### Partie 2 : déchiffrer une clé

5. **Branchez la clé USB Tesla** sur le Mac.
6. **Essai à blanc.** Dans le Terminal, collez cette ligne et appuyez sur **Entrée** :

   ```
   python3 -I outils/dechiffrer.py --test
   ```

   Si macOS demande si le Terminal peut accéder aux fichiers d'un volume amovible, cliquez sur
   **Autoriser**. L'outil trouve la clé tout seul et affiche une ligne comme
   `Tesla drive / clé Tesla : /Volumes/TESLADRIVE/TeslaCam`, puis le nombre de vidéos chiffrées.
   À ce stade, rien n'est envoyé ni écrit.
7. **Récupérez votre jeton** dans votre navigateur (Chrome ou Edge) :
   1. Allez sur https://dashcam.tesla.com et connectez-vous avec votre compte Tesla.
   2. Appuyez sur **Cmd+Option+I**. Un panneau s'ouvre à côté de la page.
   3. En haut de ce panneau, cliquez sur **Network** (ou **Réseau**). S'il n'apparaît pas,
      cliquez d'abord sur **>>**.
   4. Sur la page, cliquez sur **Parcourir les fichiers**, ouvrez la clé Tesla, puis
      `TeslaCam` > `EncryptedClips` > `SavedClips` > n'importe quel dossier, et choisissez
      **un seul** fichier qui se termine par `.mp4`.
   5. Une ligne nommée **batch** apparaît dans le panneau. Cliquez dessus.
   6. Dans l'onglet **Headers** (**En-têtes**), descendez jusqu'à **Request Headers** et
      trouvez **authorization**. Sélectionnez toute sa valeur à la souris (un très long texte qui
      commence par `Bearer`) et copiez-la avec **Cmd+C**.
8. **Déchiffrez.** De retour dans le Terminal, collez cette ligne et appuyez sur **Entrée** :

   ```
   caffeinate -i python3 -I outils/dechiffrer.py
   ```

   (`caffeinate -i` empêche le Mac de se mettre en veille jusqu'à la fin.) Quand l'outil demande
   le jeton, collez-le avec **Cmd+V** et appuyez **une seule fois** sur **Entrée**. **Rien ne
   s'affiche quand vous collez.** C'est normal : le jeton est masqué volontairement.
9. **Patientez.** Une barre de progression indique le temps restant. Laissez la clé branchée.
10. **Ouvrez vos vidéos.** Dans le Finder, choisissez **Aller > Départ**, puis ouvrez
    `TeslaCam_decrypted`. Vos vidéos se trouvent dans `EncryptedClips/SavedClips`, un dossier
    par événement, organisées comme sur la clé.

**En cas de problème**

- *`command not found: python3`* : Python n'est pas encore installé. Faites l'étape 1, puis
  ouvrez une nouvelle fenêtre de Terminal.
- *Un message sur le certificat HTTPS de Tesla* : faites la fin de l'étape 1
  (`Install Certificates.command`), puis réessayez.
- *Aucune clé Tesla trouvée* : attendez quelques secondes après avoir branché la clé, puis
  réessayez.
- *Jeton refusé ou expiré* : récupérez un nouveau jeton (étape 7) et refaites l'étape 8. Les
  vidéos déjà déchiffrées sont sautées.

</details>

<details>
<summary><h3>🐧 Linux</h3> &nbsp;👈 cliquez pour ouvrir le guide pas à pas</summary>

#### Partie 1 : installation (une seule fois)

1. **Installer le composant de déchiffrement.** Python est déjà installé sur la plupart des
   distributions. Sous Ubuntu ou Debian, ouvrez un terminal (**Ctrl+Alt+T**) et lancez :

   ```bash
   sudo apt install python3-cryptography
   ```

   Sur les autres distributions : `python3 -m pip install --user cryptography`.
2. **Télécharger ce projet**, soit avec le bouton vert **Code > Download ZIP** (puis
   décompressez-le), soit avec git :

   ```bash
   git clone https://github.com/sanaggar/tesla-dashcam-sort-and-decrypt.git
   ```

3. **Ouvrir un terminal dans le dossier du projet** : clic droit dans le dossier, puis
   **Ouvrir dans un terminal**, ou bien `cd tesla-dashcam-sort-and-decrypt`.

#### Partie 2 : déchiffrer une clé

4. **Branchez la clé USB Tesla** sur l'ordinateur.
5. **Essai à blanc** (rien n'est envoyé ni écrit). L'outil trouve la clé tout seul dans
   `/media` ou `/run/media` :

   ```bash
   python3 -I outils/dechiffrer.py --test
   ```

6. **Récupérez votre jeton** dans votre navigateur (Chrome ou Edge) :
   1. Allez sur https://dashcam.tesla.com et connectez-vous avec votre compte Tesla.
   2. Appuyez sur **F12**, puis cliquez sur l'onglet **Network** (ou **Réseau**).
   3. Sur la page, cliquez sur **Parcourir les fichiers** et choisissez **un seul** fichier
      `.mp4` dans `TeslaCam/EncryptedClips/SavedClips/…` sur la clé.
   4. Cliquez sur la ligne **batch**. Dans **Headers > Request Headers**, copiez toute la valeur
      de **authorization** (elle commence par `Bearer`).
7. **Déchiffrez :**

   ```bash
   python3 -I outils/dechiffrer.py
   ```

   Collez le jeton avec **Ctrl+Maj+V** (ou un clic droit) et appuyez **une seule fois** sur
   **Entrée**. Rien ne s'affiche quand vous collez : la saisie est masquée volontairement.
8. **Patientez** jusqu'à la fin de la barre de progression. Les vidéos se trouvent dans
   `~/TeslaCam_decrypted`, organisées comme sur la clé.

Vous pouvez aussi choisir les dossiers vous-même :
`python3 -I outils/dechiffrer.py /media/$USER/TESLADRIVE/TeslaCam ~/Vidéos/TeslaCam`

</details>

**Bon à savoir, quel que soit le système**

- Le jeton est un laissez-passer temporaire, valable quelques heures, qui prouve à Tesla que
  vous êtes le propriétaire de la voiture. Traitez-le comme un mot de passe et ne le
  communiquez à personne. Avant de s'en servir, l'outil affiche ce qu'il autorise. S'il permet
  aussi de commander la voiture, l'outil s'arrête et demande confirmation.
- Si le déchiffrement s'arrête (ordinateur en veille, clé débranchée, jeton expiré), relancez la
  même commande avec un nouveau jeton : les vidéos déjà déchiffrées sont sautées.
- **Pas assez de place sur l'ordinateur, ou vous préférez garder les vidéos ailleurs ?** Branchez
  un disque externe ou une clé USB avant de lancer l'outil. Il affiche alors l'ordinateur et
  chaque disque branché avec sa place libre, et vous tapez le numéro de votre choix. Les vidéos
  vont dans un dossier `TeslaCam_decrypted` sur ce disque. La clé Tesla n'est jamais proposée, et
  un disque en lecture seule ou trop petit ne peut pas être choisi. Rien de ce qui se trouve déjà
  sur le disque n'est modifié ni supprimé.
- Pour ne plus chiffrer les prochains enregistrements, dans la voiture : **Contrôles >
  Sécurité > Chiffrer les enregistrements de la caméra embarquée**.

### Trier les vidéos

L'outil de tri regarde les vidéos à votre place. Pour chaque appui sur le bouton de la caméra
embarquée, il trouve ce qui s'est passé, ne garde que les minutes et les caméras qui le montrent, et
le range dans un dossier au nom explicite, par exemple `2026-01-15_scooter_double_par_la_droite`.
Tout le reste est mis de côté pour être supprimé, et **rien n'est effacé sans votre accord**.

Il fonctionne dans [Claude Code](https://claude.com/claude-code), l'assistant IA d'Anthropic :
Claude regarde des images extraites des vidéos, un peu comme vous les feriez défiler vous-même.

<details>
<summary><h3>🧰 Ce qu'il faut avant de commencer</h3> &nbsp;👈 cliquez pour ouvrir</summary>

- **Claude Code**, à installer depuis https://claude.com/claude-code. Il faut un abonnement Claude
  payant (Pro ou supérieur) ou un compte API Anthropic. L'application de bureau et la version
  terminal conviennent toutes les deux.
- **Le dossier du projet**, téléchargé comme indiqué dans le guide de déchiffrement ci-dessus.
- **Des vidéos lisibles.** Si votre voiture chiffre ses enregistrements (dossier `EncryptedClips`
  sur la clé), déchiffrez-les d'abord avec l'outil de déchiffrement. Claude trie alors les copies
  déchiffrées dans `TeslaCam_decrypted`.
- **Deux petits outils** qui lisent les vidéos : `ffmpeg` et le paquet Python `pillow`. Inutile de
  les installer à l'avance : Claude vérifie leur présence au départ et vous indique exactement quoi
  installer sur votre système s'il en manque un.

</details>

<details>
<summary><h3>⚙️ Comment se déroule le tri, étape par étape</h3> &nbsp;👈 cliquez pour ouvrir</summary>

**1. Vous lancez le tri.** Branchez la clé Tesla sur l'ordinateur, ouvrez Claude Code dans le
dossier du projet (dans l'application de bureau, choisissez ce dossier ; dans un terminal, placez-vous
dedans et tapez `claude`), puis écrivez :

> Lis PROMPT.md et fais le tri.

À partir de là, Claude fait le travail et vous dit ce qu'il fait. Vous pouvez suivre ou le laisser
tourner.

**2. Claude vérifie tout d'abord.** Il trouve la clé, vérifie que les vidéos sont lisibles (si elles
sont chiffrées, il s'arrête et vous demande de les déchiffrer), que `ffmpeg` et `pillow` sont
installés et qu'il y a assez de place, et vous demande quoi faire si un tri précédent existe déjà. Il
ne regarde que `SavedClips`, les enregistrements sauvegardés avec le bouton ou le klaxon.

**3. Première passe : les instants qui précèdent chaque appui.** Pour chaque enregistrement
sauvegardé, Claude prépare des planches d'images : une image toutes les 5 secondes des six caméras,
sur les 2 min 30 qui précèdent l'appui. Plusieurs agents assistants examinent ces planches en
parallèle, en commençant par les dernières secondes. Quand un moment paraît suspect, ils zooment avec
une image toutes les 2 secondes. Pour chaque enregistrement, ils notent s'il y a un événement, ce qui
se passe, à quelle heure et quelles caméras le montrent. Pendant cette analyse, rien n'est modifié
sur la clé.
Pour chaque événement, ils vérifient les six caméras pour garder tous les angles qui le montrent
(pour un accident sur l'autoroute : avant, montant droit, rétro droit et arrière). Si quelqu'un rôde
autour de la voiture, les six caméras sont gardées. Si l'action dure plus de 15 secondes, ils remontent
jusqu'à son début et vont jusqu'à sa fin, et gardent toutes les minutes entre les deux.
Si vous avez appuyé plusieurs fois pendant une même scène, ou si un événement en suit un autre,
tout est regroupé à la fin dans un seul dossier, même si les vidéos étaient réparties sur plusieurs
enregistrements.

**4. Rangement des premiers résultats.** Claude fait d'abord un essai à blanc pour vérifier que
chaque fichier ira au bon endroit, puis range pour de bon :

- événement trouvé : les caméras et les minutes qui le montrent vont dans
  `Tri/evenements/<date>_<nom>/`, avec un `description.txt` ; le reste de l'enregistrement va dans
  `Tri/a_supprimer/` ;
- rien trouvé : tout l'enregistrement va dans `Tri/a_verifier/` pour la deuxième passe.

Les fichiers sont déplacés, pas copiés : cela ne prend pas de place en plus.

**5. Deuxième passe : la vidéo entière.** Le bouton est souvent appuyé tard, parfois plusieurs
minutes après l'événement. Pour chaque enregistrement resté dans `a_verifier`, Claude parcourt la
caméra avant sur les dix minutes, une image toutes les 2 secondes, et zoome sur les six caméras autour
de chaque moment suspect.

- événement trouvé : rangé dans `Tri/evenements/` comme à l'étape 4. Si Claude n'est pas sûr, le nom
  du dossier commence par `doute_` pour que vous le vérifiiez vous-même ;
- toujours rien : tout l'enregistrement va dans `Tri/a_supprimer/`, avec un `note.txt` qui explique
  ce qui a été regardé.

**6. Pendant le travail**, Claude affiche des barres de progression et vous donne régulièrement le
nombre d'événements et de doutes trouvés.

**7. À la fin**, Claude présente un tableau récapitulatif (nombre et taille des dossiers gardés et
mis de côté, événements nets et doutes, place libre sur la clé) et quelques exemples marquants. Il
vous demande ensuite si vous voulez vider `a_supprimer`, et ne fait rien tant que vous n'avez pas dit
oui.

**8. À vous de vérifier.** Regardez les dossiers `doute_`, parcourez les notes de `a_supprimer`, et
récupérez ce que vous voulez garder. Supprimez ensuite `a_supprimer` vous-même, ou demandez-le
à Claude.

</details>

<details>
<summary><h3>📁 À quoi ressemble le résultat</h3> &nbsp;👈 cliquez pour ouvrir</summary>

Le dossier `Tri` est créé sur la clé, ou dans `TeslaCam_decrypted` si vous avez d'abord déchiffré
les vidéos.

```
Tri/
├── evenements/
│   ├── 2026-01-15_scooter_double_par_la_droite/
│   │   ├── 2026-01-15_08-29-41-front.mp4
│   │   ├── 2026-01-15_08-29-41-right_repeater.mp4
│   │   ├── description.txt      ce qui se passe, à quelle heure, sur quelle caméra
│   │   ├── event.json
│   │   └── thumb.png
│   └── 2026-01-16_doute_voiture_freine_brusquement/
│       └── ...                  incertain : à regarder
└── a_supprimer/
    ├── 2026-01-15_08-30-12/     les caméras et minutes inutiles
    └── 2026-01-16_22-10-27/
        ├── ...
        └── note.txt             pourquoi rien n'a été gardé
```

</details>

**Bon à savoir**

- Trier une clé pleine représente des milliers d'images à analyser. Cela peut prendre quelques heures
  et utiliser une bonne partie du quota de votre abonnement Claude.
- Pour analyser les vidéos, Claude Code envoie des images extraites de vos vidéos à Anthropic. Voir
  [Sécurité et confidentialité](#sécurité-et-confidentialité) plus bas.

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
| Votre mot de passe Tesla | Jamais demandé par l'outil. La connexion se fait sur le site de Tesla. |

Autres garanties :

- La clé USB est seulement lue. Les copies déchiffrées sont écrites dans un autre dossier.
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
- Le déchiffrement a été testé sous Linux. Windows et macOS utilisent le même code et sont pris
  en charge, mais n'ont pas encore été testés sur de vrais ordinateurs. Si quelque chose ne
  fonctionne pas, [signalez-le ici](https://github.com/sanaggar/tesla-dashcam-sort-and-decrypt/issues).
- Projet non officiel, sans lien avec Tesla. À utiliser uniquement sur ses propres enregistrements.

### Crédits et licence

Le format de chiffrement a été documenté par
[crstian19/tesla-dashcam-decrypt-go](https://github.com/crstian19/tesla-dashcam-decrypt-go) et
[XGxF3/tesla-dashcam-decrypt](https://github.com/XGxF3/tesla-dashcam-decrypt), tous deux sous
licence MIT. L'outil de déchiffrement de ce dépôt est une implémentation indépendante en Python,
vérifiée sur le fichier de référence des tests de crstian19.

Publié sous licence MIT. Voir [`LICENSE`](LICENSE).
