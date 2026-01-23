# Documentation Technique - AutoCut v3

## 1. Vue d'ensemble
**AutoCut** est une application Python de bureau (GUI) destinée à automatiser le dérushage vidéo. Elle utilise un fichier CSV d'annotations (exporté depuis Subtitle Edit) pour identifier, fusionner et extraire des séquences vidéo sans ré-encodage (Lossless).

## 2. Architecture Technique
Le script `autocut.py` est structuré en deux classes principales séparant la logique métier de l'interface utilisateur.

### 2.1 Dépendances
- **Standard Library** : `tkinter` (GUI), `subprocess` (Appels système), `os`, `sys`, `threading` (Non-blocking UI).
- **Externes** :
  - `pandas` : Lecture robuste des CSV et manipulation de données.
  - `openpyxl` : (Dépendance indirecte potentielle pour formats Excel, bien que CSV soit utilisé).
- **Système** :
  - `FFmpeg` : Doit être installé et accessible dans le PATH pour le traitement vidéo.

### 2.2 Classe `AutoCutLogic`
Contient les algorithmes purs ("Business Logic"), méthodes statiques sans état.

- **`timecode_to_seconds(tc_str)`** :
  - Convertit les timestamps `HH:MM:SS,ms` (format Subtitle Edit) en secondes (`float`).
  - Gère les séparateurs virgule/point.
  - Retourne `-1.0` en cas d'erreur.

- **`merge_intervals(df, col_start, col_end, gap_tolerance)`** :
  - **Algorithme "Smart Merge"** :
    1. Convertit les temps de début/fin en secondes.
    2. Trie les segments par ordre chronologique.
    3. Itère sur les segments : si `Début_Suivant <= Fin_Courante + Tolérance`, les segments sont fusionnés (extension de `Fin_Courante`).
    4. Sinon, le segment courant est archivé et une nouvelle séquence commence.
  - Permet d'éviter la fragmentation des fichiers en "bouchant les trous" de silence inférieurs à la tolérance.

### 2.3 Classe `AutoCutApp`
Gère l'interface graphique Tkinter et l'orchestration des processus.

- **Workflow** :
  1. **Sélection** : L'utilisateur choisit Vidéo + CSV.
  2. **Paramétrage** : Padding (marges) et Gap Tolerance (fusion).
  3. **Threading** : Le traitement est lancé dans un thread séparé (`run_process`) pour ne pas geler l'UI.
  4. **Traitement (`run_process`)** :
     - **Lecture CSV** : Tentative multimodale d'encodage (`utf-8-sig`, `cp1252`, `latin-1`) pour supporter les exports Excel Windows/Mac.
     - **Filtrage** : Sélection des lignes où la colonne `Selection` n'est pas vide.
     - **Calcul** : Appel à `AutoCutLogic.merge_intervals`.
     - **Export FFmpeg** : Boucle sur les séquences calculées.

### 2.4 Commandes FFmpeg
L'export utilise le mode "Stream Copy" pour une rapidité maximale et aucune perte de qualité.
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
