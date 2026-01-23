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

## 🎹 Raccourcis Clavier

| Raccourci | Action |
|-----------|--------|
| `Ctrl+O` | Ouvrir vidéo |
| `Ctrl+C` | Ouvrir CSV |
| `Ctrl+S` | Choisir dossier |
| `Ctrl+Enter` | Lancer découpage |

## 📄 Format CSV

```csv
id;start_time;end_time
clip1;0:53:43;1:16:10
clip2;1:19:40;1:44:10
clip3;01:00:05:30;01:00:15:45
```

**Formats supportés** :
- `MM:SS:FF` - Minutes:Secondes:Frames
- `HH:MM:SS:FF` - Heures:Minutes:Secondes:Frames

## 💡 Astuces

- Survolez les champs pour voir des infobulles explicatives
- Le FPS est détecté automatiquement depuis la vidéo
- Les erreurs FFmpeg sont affichées dans le journal
- La progression est affichée en temps réel
