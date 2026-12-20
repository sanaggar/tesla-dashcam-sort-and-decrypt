# Déchiffrement : options avancées

Le guide pas à pas, pour Windows, macOS et Linux, se trouve dans le [README](README.md#français)
(sections « Déchiffrer vos clips, étape par étape »). Cette page décrit seulement les options
utiles aux utilisateurs avancés.

## Choisir les dossiers

Par défaut, l'outil trouve tout seul la clé Tesla branchée et écrit les vidéos déchiffrées dans
un dossier `TeslaCam_decrypted` du dossier personnel. Si un disque externe ou une autre clé USB
est branché, il propose le choix : l'ordinateur ou ce disque (dossier `TeslaCam_decrypted` à sa
racine), avec la place libre de chacun. Ne sont jamais proposés : la clé Tesla source, une autre
clé contenant un dossier `TeslaCam`, une sauvegarde Time Machine, les lecteurs CD/DVD et réseau.
Un disque en lecture seule ou trop petit est affiché mais ne peut pas être choisi.

On peut aussi indiquer les deux dossiers soi-même :

```bash
python3 -I outils/dechiffrer.py <dossier TeslaCam de la clé> <dossier de sortie>
```

Exemples :

| Système | Commande |
|---|---|
| Linux | `python3 -I outils/dechiffrer.py /media/$USER/TESLADRIVE/TeslaCam ~/Vidéos/TeslaCam` |
| macOS | `python3 -I outils/dechiffrer.py /Volumes/TESLADRIVE/TeslaCam ~/Movies/TeslaCam` |
| Windows | `python -I outils\dechiffrer.py E:\TeslaCam D:\TeslaCam` |

La racine de la clé (`E:\` ou `/Volumes/TESLADRIVE`) est aussi acceptée : l'outil va chercher le
dossier `TeslaCam` à l'intérieur. Le dossier de sortie ne peut pas se trouver sur la clé Tesla.

## Autres options

- `--test` : essai à blanc. L'outil lit les en-têtes et compte les fichiers, sans contacter
  Tesla ni rien écrire.
- `--workers N` : nombre de vidéos déchiffrées en parallèle (6 par défaut). La vitesse dépend
  surtout de la clé USB, il est rarement utile de le changer.
- Variable d'environnement `TESLA_TOKEN` : si elle est définie, l'outil l'utilise au lieu de
  demander le jeton. La saisie masquée reste préférable, car une variable peut être visible par
  d'autres programmes.

## Fonctionnement

1. L'outil parcourt la clé et lit l'en-tête de chaque vidéo `.mp4` chiffrée.
2. Il demande à Tesla, par lots de 20, la clé de chaque vidéo, en envoyant uniquement
   l'identifiant et les informations de propriété déjà présentes dans l'en-tête.
3. Il déchiffre chaque vidéo sur l'ordinateur (AES-128, par pages de 4 Ko) dans un fichier
   temporaire, vérifie que le résultat est bien une vidéo MP4, puis lui donne son nom définitif.
4. Les autres fichiers (`event.json`, `thumb.png`, README de Tesla) sont copiés tels quels.

Une relance saute les vidéos déjà présentes dans le dossier de sortie. Les éventuels échecs sont
listés dans `echecs_dechiffrement.txt`, dans ce même dossier.
