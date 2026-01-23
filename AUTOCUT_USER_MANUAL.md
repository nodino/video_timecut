# Manuel Utilisateur - AutoCut v3

## 1. Introduction
**AutoCut** est un outil simple pour découper automatiquement vos rushes vidéo. Il se base sur vos notes prises dans un fichier de sous-titres pour extraire uniquement les moments intéressants, sans perte de qualité.

## 2. Installation Rapide

### Prérequis
1. **Python** installé sur votre machine.
2. **FFmpeg** installé (le logiciel de base pour la vidéo).
3. **Dépendances** :
   Ouvrez un terminal dans le dossier du projet et lancez :
   ```bash
   pip install -r requirements.txt
   ```

### Lancement
Double-cliquez sur `autocut.py` ou lancez via le terminal :
```bash
python autocut.py
```

## 3. Comment préparer ses fichiers ?

### Étape 1 : Le Fichier Vidéo
Ayez votre fichier source prêt (ex: `Interview.mp4`).

### Étape 2 : Le Fichier CSV (Subtitle Edit)
1. Ouvrez votre vidéo dans **Subtitle Edit** (ou autre logiciel générant des timecodes).
2. Créez des sous-titres pour transcrire ou noter les passages.
3. Exportez en **CSV** (`Fichier > Exporter > Format Texte > CSV`).
   - Assurez-vous d'avoir les colonnes : `Start time`, `End time`, `Text`.

### Étape 3 : La Sélection (L'étape Clé !)
1. Ouvrez le fichier CSV exporté dans **Excel** (ou un éditeur de texte).
2. Ajoutez une colonne nommée **`Selection`** (ou `sélection`).
3. Pour chaque ligne que vous voulez garder, mettez un caractère quelconque dans cette colonne (ex: `x`, `oui`, `ok`).
   - **Important** : Si vous laissez la case vide, le passage sera ignoré.
4. Enregistrez le fichier (format CSV).

## 4. Utilisation du Logiciel

### Interface
1. **Sources** :
   - **Vidéo Source** : Sélectionnez votre fichier vidéo (`.mp4`, `.mov`, etc.).
   - **CSV** : Sélectionnez votre fichier CSV annoté avec la colonne `Selection`.

2. **Paramètres de Montage** :
   - **Padding (Poignées)** : Temps ajouté (en secondes) *avant* et *après* chaque coupe.
     - *Conseil : 1.5s est un bon standard pour avoir de la marge au montage.*
   - **Tolérance de Fusion** : C'est la magie d'AutoCut.
     - Si deux passages sélectionnés sont espacés de moins de X secondes (ex: 2.0s), ils seront **fusionnés** en un seul clip.
     - *Avantage : Évite de créer 50 petits fichiers pour une phrase hachée.*

3. **Lancer** :
   - Cliquez sur **LANCER LE DÉCOUPAGE**.
   - Suivez la progression dans le journal en bas.

### Résultat
Un dossier `Rushes_AutoCut` est créé à côté de votre vidéo. Il contient tous vos clips (ex: `clip_001.mp4`, `clip_002.mp4`...), prêts à être importés dans votre logiciel de montage (Premiere, DaVinci, Final Cut...).

## 5. Résolution des Problèmes

- **"UTF-8 codec can't decode..."** :
  - AutoCut gère désormais automatiquement les fichiers Excel (encodage ANSI/CP1252). Si l'erreur persiste, ouvrez le CSV dans le Bloc-notes et faites `Enregistrer sous > Encodage: UTF-8`.

- **"Colonnes introuvables"** :
  - Vérifiez que votre CSV contient bien les mots "Start", "End" et "Selection" dans la première ligne.

- **Fichiers vides ou noirs** :
  - Vérifiez que `FFmpeg` est bien installé et accessible. Le journal affichera les erreurs rouges si FFmpeg échoue.
