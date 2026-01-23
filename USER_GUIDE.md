# Video Timecut - Guide d'Utilisation

## 🚀 Démarrage Rapide

### Prérequis
- Python 3.x
- FFmpeg et FFprobe installés ([Télécharger](https://ffmpeg.org/download.html))

### Lancement
```bash
python cut_process_V4.py
```

## 📖 Guide d'Utilisation

### 1. Sélectionner les fichiers
- **Vidéo source** : Cliquez sur "Parcourir..." ou utilisez `Ctrl+O`
- **Fichier CSV** : Cliquez sur "Parcourir..." ou utilisez `Ctrl+C`
- **Dossier de sortie** : Cliquez sur "Parcourir..." ou utilisez `Ctrl+S`

### 2. Configurer les paramètres
- **Format** : Choisissez MP4, AVI, MOV ou MKV
- **Préfixe** : (Optionnel) Ajoutez un préfixe aux noms de fichiers
- **FPS** : Détecté automatiquement, modifiable si nécessaire
- **Padding** : Cochez pour ajouter 1 seconde avant/après

### 3. Lancer le découpage
- Cliquez sur "🎬 DÉCOUPER LES VIDÉOS" ou utilisez `Ctrl+Enter`
- Suivez la progression dans le journal

### 4. Convertisseur Transcription (Nouveau)
- Cliquez sur l'icône **📄** dans l'en-tête
- Sélectionnez un fichier de sous-titres (`.txt`)
- Le logiciel convertit automatiquement en CSV
- **Fusion Auto** : Propose de fusionner les segments par ID pour simplifier le montage

## 🎹 Raccourcis Clavier

| Raccourci | Action |
|-----------|--------|
| `Ctrl+O` | Ouvrir vidéo |
| `Ctrl+C` | Ouvrir CSV |
| `Ctrl+S` | Choisir dossier |
| `F1` | Aide |
| `F11` | Plein écran |

## 📄 Format CSV Avancé

```csv
id;start_time;end_time;text
clip1;00:00:02:06;00:00:04:04;Texte du sous-titre...
clip1;00:00:04:05;00:00:08:00;Suite du même clip...
```

**Fonctionnalités avancées :**
- **Fusion ID** : Plusieurs lignes avec le même ID seront concaténées en un seul fichier vidéo final.
- **Ignore ID** : Les lignes avec un ID vide sont ignorées lors de l'export.

**Formats timecode supportés** :
- `MM:SS:FF` - Minutes:Secondes:Frames
- `HH:MM:SS:FF` - Heures:Minutes:Secondes:Frames

## 💡 Astuces

- **Padding variable** : Réglez de 0 à 5 secondes de marge
- **Mode Fusion** : Utilisez le convertisseur pour générer un CSV fusionné (une ligne par ID)
- Les erreurs FFmpeg sont affichées dans le journal
- La progression est affichée en temps réel
