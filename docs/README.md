# AutoCut v7

**AutoCut** is a specialized video slicing tool designed to work with **Subtitle Edit** and **Excel**.
It automatically cuts video clips based on tags added to a "Selection" column in a CSV file.

**Branch**: `2.0.0` (Tag-Sensitive Version)

## 🚀 Features

- **Tag-Sensitive Cutting**: Groups consecutive lines with the same tag into a single clip.
- **Auto-Naming**: Output files are named after the tag (e.g., `clip_001_Intro.mp4`, `clip_002_Interview.mp4`).
- **Excel Compatible**: Supports `.csv` exports from Excel (ANSI/UTF-8) and `MM:SS` timecodes.
- **Lossless**: Uses FFmpeg Stream Copy for instant rendering with no quality loss.

## 📚 Documentation

- [User Manual (Moded d'emploi)](AUTOCUT_USER_MANUAL.md)
- [Technical Documentation](AUTOCUT_TECHNICAL.md)

## 📦 Requirements

- Python 3.x
- FFmpeg (in PATH)
- `pip install -r requirements.txt` (pandas, openpyxl)

## 🏃 Usage

```bash
python autocut.py
```

1. Select Video.
2. Select CSV (must have `Start`, `End`, and `Selection` columns).
3. Click **Start**.
