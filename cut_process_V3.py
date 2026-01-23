import os
import csv
import subprocess
import json
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

def check_ffmpeg_installed():
    """Vérifie si FFmpeg et FFprobe sont installés et accessibles."""
    ffmpeg_found = shutil.which('ffmpeg') is not None
    ffprobe_found = shutil.which('ffprobe') is not None
    return ffmpeg_found, ffprobe_found

def get_video_fps(video_path):
    """Détecte automatiquement le FPS de la vidéo via FFprobe."""
    try:
        cmd = [
            'ffprobe',
            '-v', 'error',
            '-select_streams', 'v:0',
            '-show_entries', 'stream=r_frame_rate',
            '-of', 'json',
            video_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        data = json.loads(result.stdout)
        
        if 'streams' in data and len(data['streams']) > 0:
            fps_str = data['streams'][0].get('r_frame_rate', '25/1')
            # Parse fraction (e.g., "50/1" or "30000/1001")
            if '/' in fps_str:
                num, den = fps_str.split('/')
                fps = float(num) / float(den)
                return round(fps, 2)
        return None
    except Exception as e:
        return None

def select_video():
    path = filedialog.askopenfilename(filetypes=[("Fichiers vidéo", "*.mp4 *.mov *.avi *.mkv")])
    if path:
        video_path_var.set(path)
        # Détecter automatiquement le FPS
        fps = get_video_fps(path)
        if fps:
            fps_var.set(fps)
            log_text.insert(tk.END, f"✅ FPS détecté automatiquement : {fps}\n")
            log_text.see(tk.END)
        else:
            log_text.insert(tk.END, f"⚠️ Impossible de détecter le FPS, utilisation de la valeur par défaut\n")
            log_text.see(tk.END)

def select_csv():
    path = filedialog.askopenfilename(filetypes=[("Fichiers CSV", "*.csv")])
    if path:
        csv_path_var.set(path)

def select_output_dir():
    path = filedialog.askdirectory()
    if path:
        output_dir_var.set(path)

def time_to_seconds(time_str, fps=25):
    """
    Convertit un timecode en secondes.
    Supporte les formats MM:SS:FF et HH:MM:SS:FF
    """
    parts = time_str.strip().split(':')
    
    if len(parts) == 3:
        # Format MM:SS:FF
        m, s, f = parts
        h = 0
    elif len(parts) == 4:
        # Format HH:MM:SS:FF
        h, m, s, f = parts
    else:
        raise ValueError(f"Format invalide : '{time_str}'. Attendu MM:SS:FF ou HH:MM:SS:FF")
    
    try:
        h = int(h)
        m = int(m)
        s = int(s)
        f = int(f)
    except ValueError:
        raise ValueError(f"Valeurs non numériques dans : '{time_str}'")
    
    return h * 3600 + m * 60 + s + f / fps

def cut_videos():
    csv_path = csv_path_var.get()
    video_path = video_path_var.get()
    output_dir = output_dir_var.get()
    output_format = format_var.get()
    prefix = prefix_var.get().strip()
    extend_one_second = add_padding_var.get()
    
    # Récupérer le FPS depuis l'interface
    try:
        fps = float(fps_var.get())
    except ValueError:
        messagebox.showerror("Erreur", "Valeur FPS invalide. Veuillez entrer un nombre.")
        return

    if not all([csv_path, video_path, output_dir, output_format]):
        messagebox.showerror("Erreur", "Veuillez sélectionner tous les champs requis.")
        return

    os.makedirs(output_dir, exist_ok=True)

    try:
        with open(csv_path, newline='', encoding='utf-8') as csvfile:
            reader = list(csv.DictReader(csvfile, delimiter=';'))
            total = len(reader)
            progress_bar["maximum"] = total
            progress_bar["value"] = 0
            log_text.delete(1.0, tk.END)
            log_text.insert(tk.END, f"🎬 Démarrage du découpage ({total} clips, FPS: {fps})...\n\n")

            for i, row in enumerate(reader):
                clip_id = row['id']
                start_time = row['start_time']
                end_time = row['end_time']

                try:
                    start_seconds = time_to_seconds(start_time, fps)
                    end_seconds = time_to_seconds(end_time, fps)
                except ValueError as e:
                    log_text.insert(tk.END, f"[{i+1}/{total}] ❌ Erreur format temps pour {clip_id} : {e}\n")
                    continue

                # Ajouter 1s avant/après si activé
                if extend_one_second:
                    start_seconds = max(0, start_seconds - 1)
                    end_seconds += 1

                duration = end_seconds - start_seconds
                if duration <= 0:
                    log_text.insert(tk.END, f"[{i+1}/{total}] ⚠️ Durée invalide pour {clip_id} (start ≥ end)\n")
                    continue

                filename = f"{prefix}{clip_id}.{output_format}"
                output_file = os.path.join(output_dir, filename)

                cmd = [
                    'ffmpeg',
                    '-ss', str(start_seconds),
                    '-i', video_path,
                    '-t', str(duration),
                    '-c:v', 'libx264',
                    '-preset', 'veryfast',
                    '-crf', '23',
                    '-c:a', 'aac',
                    output_file
                ]

                log_text.insert(tk.END, f"[{i+1}/{total}] 🎬 {filename} : {start_time} → {end_time} {'(+1s)' if extend_one_second else ''}\n")
                log_text.see(tk.END)
                root.update()

                # Exécuter FFmpeg avec capture des erreurs
                try:
                    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
                except subprocess.CalledProcessError as e:
                    log_text.insert(tk.END, f"❌ Erreur FFmpeg : {e.stderr[:200]}\n")
                    log_text.see(tk.END)
                    continue

                progress_bar["value"] = i + 1
                root.update()

        log_text.insert(tk.END, f"\n✅ Terminé ! {total} vidéos découpées avec succès.\n")
        messagebox.showinfo("Succès", "Toutes les vidéos ont été découpées avec succès !")

    except Exception as e:
        messagebox.showerror("Erreur", f"Une erreur est survenue :\n{str(e)}")

# === Interface Graphique ===

root = tk.Tk()
root.title("Découpe Vidéo avec CSV (MM:SS:FF ou HH:MM:SS:FF)")
root.geometry("640x750")
root.resizable(False, False)

# Vérifier FFmpeg au démarrage
ffmpeg_found, ffprobe_found = check_ffmpeg_installed()

video_path_var = tk.StringVar()
csv_path_var = tk.StringVar()
output_dir_var = tk.StringVar()
format_var = tk.StringVar(value="mp4")
prefix_var = tk.StringVar()
fps_var = tk.StringVar(value="25")  # FPS par défaut
add_padding_var = tk.BooleanVar(value=False)

# Indicateur de statut FFmpeg
status_frame = tk.Frame(root)
status_frame.pack(anchor='w', padx=10, pady=(10, 5))

ffmpeg_status = "✅ FFmpeg détecté" if ffmpeg_found and ffprobe_found else "❌ FFmpeg non détecté"
status_color = "green" if ffmpeg_found and ffprobe_found else "red"
tk.Label(status_frame, text=ffmpeg_status, fg=status_color, font=('Arial', 9, 'bold')).pack(side='left')

if not (ffmpeg_found and ffprobe_found):
    tk.Label(status_frame, text=" - Télécharger sur ffmpeg.org", fg="blue", cursor="hand2").pack(side='left')

# Fichier vidéo
tk.Label(root, text="Fichier vidéo d'entrée :").pack(anchor='w', padx=10, pady=(10, 0))
tk.Entry(root, textvariable=video_path_var, width=70).pack(padx=10)
tk.Button(root, text="Choisir...", command=select_video).pack(pady=5)

# Fichier CSV
tk.Label(root, text="Fichier CSV (séparateur ;) :").pack(anchor='w', padx=10)
tk.Entry(root, textvariable=csv_path_var, width=70).pack(padx=10)
tk.Button(root, text="Choisir...", command=select_csv).pack(pady=5)

# Dossier de sortie
tk.Label(root, text="Dossier de sortie :").pack(anchor='w', padx=10)
tk.Entry(root, textvariable=output_dir_var, width=70).pack(padx=10)
tk.Button(root, text="Choisir...", command=select_output_dir).pack(pady=5)

# Format de sortie
tk.Label(root, text="Format de sortie :").pack(anchor='w', padx=10, pady=(10, 0))
tk.OptionMenu(root, format_var, "mp4", "avi", "mov", "mkv").pack(padx=10)

# Préfixe
tk.Label(root, text="Préfixe pour le nom des fichiers :").pack(anchor='w', padx=10, pady=(10, 0))
tk.Entry(root, textvariable=prefix_var, width=30).pack(padx=10)

# Champ FPS
fps_frame = tk.Frame(root)
fps_frame.pack(anchor='w', padx=10, pady=(10, 0))
tk.Label(fps_frame, text="FPS (détecté automatiquement) :").pack(side='left')
tk.Entry(fps_frame, textvariable=fps_var, width=10).pack(side='left', padx=5)

# Checkbox pour ajouter 1s avant/après
tk.Checkbutton(root, text="Ajouter 1 seconde avant et après chaque extrait", variable=add_padding_var).pack(pady=5)

# Bouton de découpe
tk.Button(root, text="Découper les vidéos", command=cut_videos, bg='green', fg='white', font=('Arial', 12, 'bold')).pack(pady=15)

# Barre de progression
progress_bar = ttk.Progressbar(root, orient="horizontal", length=500, mode="determinate")
progress_bar.pack(pady=10)

# Log
tk.Label(root, text="Journal des opérations :").pack(anchor='w', padx=10)
log_text = tk.Text(root, height=12, width=80)
log_text.pack(padx=10, pady=(0, 10))

root.mainloop()
