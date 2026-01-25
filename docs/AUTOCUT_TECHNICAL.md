# Documentation Technique - AutoCut v3

## 1. Vue d'ensemble
**AutoCut** est une application Python de bureau (GUI) destinée à automatiser le dérushage vidéo. Elle utilise un fichier CSV d'annotations (exporté depuis Subtitle Edit) pour identifier, fusionner et extraire des séquences vidéo sans ré-encodage (Lossless).

## 2. Architecture Technique
Le script `autocut.py` est structuré en deux classes principales séparant la logique métier de l'interface utilisateur.

### 2.1 Dépendances
- **Standard Library** : `tkinter` (GUI), `subprocess` (Appels système), `os`, `sys`, `threading` (Non-blocking UI).
- **Externes** :
  - `pandas` : Lecture robuste des CSV et manipulation de données.
  - `openpyxl` : (Dépendance indirecte potentielle pour formats Excel).
  - `fpdf` : Génération du rapport PDF.
- **Système** :
  - `FFmpeg` : Doit être installé et accessible dans le PATH pour le traitement vidéo.

### 2.2 Classe `AutoCutLogic`
Contient les algorithmes purs ("Business Logic"), méthodes statiques sans état.

- **`timecode_to_seconds(tc_str)`** :
  - Convertit les timestamps `HH:MM:SS,ms` (format Subtitle Edit) en secondes (`float`).
  - **Nouveau** : Supporte le format partiel `MM:SS,ms` souvent généré par Excel (interprété comme 00:MM:SS).
  - Gère les séparateurs virgule/point.
  - Retourne `-1.0` en cas d'erreur.

- **`extract_blocks_by_tag(df, col_sel, col_start, col_end)`** :
  - **Algorithme "Tag-Sensitive" (v7)** :
    - Remplace l'ancienne logique de fusion par tolérance.
    - **Principe** : Groupe les lignes consécutives tant que le contenu de la colonne `Selection` est **identique**.
    - **Découpage** : Une nouvelle séquence est créée dès que :
      1. Le texte de la sélection change (ex: de "Intro" à "Interview").
      2. Une ligne non sélectionnée apparaît, **ET** l'écart temporel (gap) avec le bloc suivant est **> 2.0 secondes**.
    - **Smart Merge** : Si le tag est identique et le gap ≤ 2.0s, le bloc courant est étendu (le "trou" est inclus dans le clip).
  - Retourne une liste de tuples `(Start, End, Tag)`.

### 2.3 Classe `AutoCutApp`
Gère l'interface graphique Tkinter et l'orchestration des processus.

- **Workflow** :
  1. **Sélection** : L'utilisateur choisit Vidéo + CSV.
  2. **Paramétrage** : Padding uniquement (la tolérance de fusion a été supprimée au profit de la logique par Tag).
  3. **Threading** : Le traitement est lancé dans un thread daemon pour garder l'interface réactive.

- **Sortie et Nommage** :
  - **Dossier** : Défini par l'utilisateur ou auto-généré (`Rushes_AutoCut_Exports`).
  - **Nommage** : `[Préfixe_]clip_{Index}_{TagSanitized}.mp4`.
    - `Préfixe` : Optionnel, défini dans l'UI.
    - `TagSanitized` : Nettoyé (alphanumérique).
  - **Rapport** : Génération d'un PDF via `FPDF` listant les métadonnées de chaque clip (Nom, Tag, Timecode original, Durée).

### 2.4 Commandes FFmpeg
L'export utilise le mode "Stream Copy". Le chemin de l'exécutable est dynamique (`self.ffmpeg_path_var`).
```bash
ffmpeg -ss [start] -i [input] -t [duration] -c copy -map 0 -y -avoid_negative_ts 1 [output]
```
- `-c copy` : Pas de réencodage.
- `-map 0` : Conserve tous les flux (Audio/Vidéo/Sous-titres).
- `-avoid_negative_ts 1` : Correction des timestamps pour fichiers découpés.

## 3. Gestion des Erreurs
- **Encodage CSV** : Le script tente automatiquement plusieurs encodages si `utf-8` échoue.
- **Colonnes Manquantes** : Vérifie la présence de `Start`, `End` et `Selection` (insensible à la casse/espaces).
- **FFmpeg** : Capture stderr et rapporte les erreurs dans la console de l'application.

## 4. Maintenance
Pour modifier la logique de fusion ou supporter de nouveaux formats de temps, intervenir uniquement dans `AutoCutLogic`. Pour l'UI, modifier `AutoCutApp`.
