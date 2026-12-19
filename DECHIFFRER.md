# Déchiffrer les vidéos d'une clé Tesla sur l'ordinateur

Outil : `outils/dechiffrer.py`. Il lit la clé sans jamais la modifier et écrit des copies
déchiffrées sur le disque. Le jeton n'est envoyé qu'à Tesla (`https://dashcam.tesla.com`,
adresse fixe dans le code) et il n'est jamais enregistré. Les vidéos ne quittent pas
l'ordinateur.

Place nécessaire sur le disque : autant que les vidéos de la clé (jusqu'à ≈ 500 Go pour une
clé pleine). Vérifiez avec `df -h ~`.

## 1. Test sans jeton (ne contacte personne, n'écrit rien)

Branchez la clé, puis ouvrez un terminal dans le dossier du projet :

```bash
python3 -I outils/dechiffrer.py /media/$USER/TESLADRIVE/TeslaCam ~/TeslaCam_dechiffre --test
```

Il affiche le nombre de fichiers chiffrés et leur taille totale. Si la clé porte un autre
nom, retrouvez-le avec `ls /media/$USER` et remplacez `TESLADRIVE`.

## 2. Récupérer un jeton (à faire soi-même : le jeton ne doit être communiqué à personne)

Le jeton est une sorte de laissez-passer temporaire : il prouve à Tesla que vous êtes bien le
propriétaire de la voiture, pour que Tesla vous donne les clés de vos vidéos.

1. Dans Chrome, ouvrez https://dashcam.tesla.com et connectez-vous avec votre compte Tesla.
2. Appuyez sur **F12** : un panneau s'ouvre. Cliquez sur l'onglet **Network** (ou **Réseau**).
3. Déposez **une** vidéo chiffrée de la clé sur la page (ou cliquez sur « Parcourir les fichiers »).
4. Dans la liste du panneau, cliquez sur la ligne **batch**, puis sur l'onglet **Headers**
   (**En-têtes**), et descendez jusqu'à *Request Headers*.
5. Copiez toute la valeur de la ligne `authorization`. Elle est très longue et commence par
   « Bearer » (le mot « Bearer » peut être inclus, l'outil l'enlève tout seul).

Le jeton expire au bout de quelques heures : récupérez-en un nouveau juste avant de lancer.

## 3. Lancer le déchiffrement

```bash
python3 -I outils/dechiffrer.py /media/$USER/TESLADRIVE/TeslaCam ~/TeslaCam_dechiffre
```

- L'outil demande le jeton. Cliquez dans le terminal, collez-le (clic droit → Coller, ou
  Ctrl+Maj+V), puis appuyez une fois sur Entrée. Rien ne s'affiche pendant le collage : c'est
  normal, la saisie est masquée et ne reste pas dans l'historique.
- Il affiche d'abord **ce que le jeton autorise**. Si le jeton permet aussi de commander la
  voiture, il le signale et demande confirmation avant de continuer.
- Une barre de progression s'affiche. La durée dépend surtout de la vitesse de la clé USB :
  comptez 1 à 2 h pour une clé pleine. Gardez la clé branchée et l'ordinateur allumé.
- Si c'est interrompu ou si le jeton expire, relancez la même commande avec un nouveau jeton :
  ce qui est déjà fait est sauté.
- Les éventuels échecs sont listés dans `echecs_dechiffrement.txt`, dans le dossier de sortie.

## 4. Ensuite

Les vidéos déchiffrées sont dans `~/TeslaCam_dechiffre/EncryptedClips/SavedClips/…`, avec la
même organisation que sur la clé. Pour les trier, ouvrez Claude Code dans le dossier du projet
et écrivez :

> Lis PROMPT.md et fais le tri. Les vidéos sont déjà déchiffrées dans
> ~/TeslaCam_dechiffre/EncryptedClips/SavedClips (sur le disque, pas sur la clé).

Note : les fichiers `event.json` et `thumb.png` de Tesla sont copiés tels quels, car leur
format chiffré n'est pas documenté. L'heure de l'appui se lit dans le nom du dossier de
l'événement.
