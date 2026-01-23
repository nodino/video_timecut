# video_timecut</br>
Cut video file into multiples subclips according to timecodes in and out stored in a csv file</br>
Made by A.Mansat with Chat GPT 4.0</br>

# Features</br>
✅ **Automatic FPS Detection** - Detects video framerate automatically using FFprobe</br>
✅ **Transcription Converter** - Convert subtitle text files (.txt) to compatible CSV format</br>
✅ **Smart Concatenation** - Merge multiple segments with the same ID into a single clip</br>
✅ **Auto-Merge CSV** - Automatically flatten multi-segment timestamps on import</br>
✅ **Extended Timecode Support** - Supports both MM:SS:FF and HH:MM:SS:FF formats</br>
✅ **FFmpeg Validation** - Checks for FFmpeg/FFprobe at startup</br>
✅ **Enhanced Error Handling** - Displays FFmpeg errors in the log for debugging</br>
✅ **Flexible Output** - Multiple video formats (MP4, AVI, MOV, MKV)</br>
✅ **Variable Padding** - Adjustable padding (0-5s) before/after each clip</br>

# Requirements</br>
- Python 3.x (standard library only, no pip packages required)</br>
- FFmpeg and FFprobe (must be installed and in PATH)</br>
  - **Windows**: Download from https://ffmpeg.org/download.html</br>
  - **Linux**: `sudo apt-get install ffmpeg`</br>
  - **macOS**: `brew install ffmpeg`</br>

# Process</br>

![Découpe de fichier sources - visual selection](https://github.com/user-attachments/assets/f56296dc-6fde-4f0a-a3f8-2146fe94eb88)

# CSV File Format</br>

**Separator**: semicolon (;)</br>
**Columns**: id, start_time, end_time</br>

Example with **MM:SS:FF** format:</br>
```
id;start_time;end_time
clip1;00:53:43;01:16:10
clip2;01:19:40;01:44:10
```

Example with **HH:MM:SS:FF** format (for long videos):</br>
```
id;start_time;end_time
clip1;01:00:53:43;01:01:16:10
clip2;02:30:19:40;02:30:44:10
```

# Timecode Format</br>

- **MM:SS:FF** - Minutes:Seconds:Frames (for videos under 1 hour)</br>
- **HH:MM:SS:FF** - Hours:Minutes:Seconds:Frames (for longer videos)</br>
- FPS is **automatically detected** from the video file using FFprobe</br>
- You can manually override the FPS in the interface if needed</br>

# Interface

![interface](https://github.com/user-attachments/assets/38b41141-56f0-4f4f-b2a0-f4380892e769)

# Process

![Python Video Cut (1)](https://github.com/user-attachments/assets/0de29bd8-2643-45cb-a907-34072df1397c)

# Workflow

![Python Video Cut - visual selection](https://github.com/user-attachments/assets/861b097b-ba73-4b3e-8a42-088dfd9b05e7)
