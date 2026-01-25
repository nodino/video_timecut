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
   # Note : Installe pandas, openpyxl et fpdf (pour les rapports PDF)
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
2. Exportez en **CSV** via `Fichier > Exporter > Format Texte > CSV`.
   - **Configuration Recommandée** :
     ![Export Subtitle Edit](subtitle_edit_export_csv.png)
   - Vérifiez le format : `HH:MM:SS,ms` ou `MM:SS,ms`.

> [!TIP]
> Un fichier exemple **`Template_Derush.csv`** est fourni dans le dossier `docs/` pour vous aider à démarrer.

### Étape 3 : La Sélection par TAG (Nouveau v7)
1. Ouvrez le fichier CSV exporté dans **Excel**.
2. Dans la colonne **`Selection`**, écrivez un **Identifiant** pour les passages à garder.
   - Exemple : Écrivez `Intro` sur toutes les lignes de l'introduction.
   - Écrivez `Partie1` sur les lignes suivantes.
3. **Important** :
   - Tant que le mot est le même (ex: `Intro`), AutoCut crée **UN SEUL** fichier vidéo continu.
   - Dès que le mot change (ou s'arrête), AutoCut coupe et crée un nouveau fichier.
   - **Smart Merge (Intelligent)** : Si deux passages ont le **MÊME** tag et sont séparés de **moins de 2 secondes** (gap), AutoCut les fusionne automatiquement pour éviter une micro-coupure désagréable.
   - *Astuce : Cela vous permet de nommer automatiquement vos rushes !*

## 4. Utilisation du Logiciel

### Interface
1. **Sources** :
   - Sélectionnez votre Vidéo et votre CSV.

2. **Destination & Nommage** (Nouveau v8) :
   - **Dossier Sortie** : Choisissez où sauvegarder les fichiers. *Laisser vide = Création automatique d'un dossier à côté de la vidéo.*
   - **Préfixe** : Texte ajouté au début de chaque fichier (ex: `MonProjet_`).
     - Résultat : `MonProjet_clip_001_Intro.mp4`.

3. **Réglages** :
   - **FFmpeg** : Par défaut "ffmpeg" (système). Cliquez sur "Chercher FFmpeg" si vous voulez utiliser un exécutable spécifique (`ffmpeg.exe`).
   - **Padding** : Ajoute un peu de temps (ex: 1.5 sec) avant et après chaque coupe.

3. **Lancer** :
   - Cliquez sur **LANCER LE DÉCOUPAGE**.

### Résultat
Un dossier `Rushes_AutoCut_Tags` est créé.
Vos fichiers sont nommés explicitement :
- `clip_001_Intro.mp4`
- `clip_002_Partie1.mp4`
- `clip_002_Partie1.mp4`
... Plus besoin de chercher quoi correspond à quoi !

Un fichier **`rapport_derushage.pdf`** est également généré. Il contient la liste de tous les clips, leurs timecodes originaux et durées, ainsi que la date de création.

## 5. Résolution des Problèmes

- **"UTF-8 codec can't decode..."** :
  - AutoCut gère désormais automatiquement les fichiers Excel (encodage ANSI/CP1252). Si l'erreur persiste, ouvrez le CSV dans le Bloc-notes et faites `Enregistrer sous > Encodage: UTF-8`.

- **"Colonnes introuvables"** :
  - Vérifiez que votre CSV contient bien les mots "Start", "End" et "Selection" dans la première ligne.

- **Fichiers vides ou noirs** :
  - Vérifiez que `FFmpeg` est bien installé et accessible. Le journal affichera les erreurs rouges si FFmpeg échoue.
