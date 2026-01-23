import os
import csv
import subprocess
import json
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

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
            if '/' in fps_str:
                num, den = fps_str.split('/')
                fps = float(num) / float(den)
                return round(fps, 2)
        return None
    except Exception as e:
        return None

def time_to_seconds(time_str, fps=25):
    """
    Convertit un timecode en secondes.
    Supporte les formats MM:SS:FF et HH:MM:SS:FF
    """
    parts = time_str.strip().split(':')
    
    if len(parts) == 3:
        m, s, f = parts
        h = 0
    elif len(parts) == 4:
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

# ============================================================================
# TOOLTIP CLASS
# ============================================================================

class ToolTip:
    """Crée une infobulle pour un widget."""
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tooltip = None
        self.widget.bind("<Enter>", self.show_tooltip)
        self.widget.bind("<Leave>", self.hide_tooltip)
    
    def show_tooltip(self, event=None):
        x, y, _, _ = self.widget.bbox("insert")
        x += self.widget.winfo_rootx() + 25
        y += self.widget.winfo_rooty() + 25
        
        self.tooltip = tk.Toplevel(self.widget)
        self.tooltip.wm_overrideredirect(True)
        self.tooltip.wm_geometry(f"+{x}+{y}")
        
        label = tk.Label(self.tooltip, text=self.text, background="#1f2937", 
                        foreground="white", relief="solid", borderwidth=1,
                        font=("Segoe UI", 9), padx=8, pady=4)
        label.pack()
    
    def hide_tooltip(self, event=None):
        if self.tooltip:
            self.tooltip.destroy()
            self.tooltip = None

# ============================================================================
# MAIN APPLICATION CLASS
# ============================================================================

class VideoTimecutApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Video Timecut - Découpe Vidéo Professionnelle")
        self.root.geometry("750x850")
        self.root.resizable(False, False)
        self.root.configure(bg="#f3f4f6")
        
        # Variables
        self.video_path_var = tk.StringVar()
        self.csv_path_var = tk.StringVar()
        self.output_dir_var = tk.StringVar()
        self.format_var = tk.StringVar(value="mp4")
        self.prefix_var = tk.StringVar()
        self.fps_var = tk.StringVar(value="25")
        self.add_padding_var = tk.BooleanVar(value=False)
        
        # Vérifier FFmpeg
        self.ffmpeg_found, self.ffprobe_found = check_ffmpeg_installed()
        
        # Configurer le style
        self.setup_styles()
        
        # Créer l'interface
        self.create_ui()
        
        # Raccourcis clavier
        self.setup_shortcuts()
    
    def setup_styles(self):
        """Configure les styles ttk personnalisés."""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Style pour les LabelFrame
        style.configure("Custom.TLabelframe", background="#f3f4f6", borderwidth=2, relief="solid")
        style.configure("Custom.TLabelframe.Label", background="#f3f4f6", 
                       foreground="#1f2937", font=("Segoe UI", 10, "bold"))
        
        # Style pour les boutons
        style.configure("Primary.TButton", background="#2563eb", foreground="white", 
                       font=("Segoe UI", 10, "bold"), padding=10)
        style.map("Primary.TButton", background=[("active", "#1d4ed8")])
        
        style.configure("Success.TButton", background="#10b981", foreground="white", 
                       font=("Segoe UI", 11, "bold"), padding=12)
        style.map("Success.TButton", background=[("active", "#059669")])
        
        # Style pour les Entry
        style.configure("Custom.TEntry", fieldbackground="white", borderwidth=1)
        
        # Style pour la barre de progression
        style.configure("Custom.Horizontal.TProgressbar", background="#2563eb", 
                       troughcolor="#e5e7eb", borderwidth=0, thickness=25)
    
    def create_ui(self):
        """Crée l'interface utilisateur."""
        # En-tête avec statut FFmpeg
        self.create_header()
        
        # Section fichiers d'entrée
        self.create_input_section()
        
        # Section paramètres
        self.create_parameters_section()
        
        # Bouton principal
        self.create_action_button()
        
        # Section progression
        self.create_progress_section()
        
        # Section journal
        self.create_log_section()
    
    def create_header(self):
        """Crée l'en-tête avec le statut FFmpeg."""
        header_frame = tk.Frame(self.root, bg="#2563eb", height=60)
        header_frame.pack(fill="x", pady=(0, 15))
        header_frame.pack_propagate(False)
        
        title_label = tk.Label(header_frame, text="🎬 Video Timecut", 
                              bg="#2563eb", fg="white", 
                              font=("Segoe UI", 16, "bold"))
        title_label.pack(side="left", padx=20, pady=15)
        
        # Statut FFmpeg
        status_text = "✅ FFmpeg détecté" if self.ffmpeg_found and self.ffprobe_found else "❌ FFmpeg non détecté"
        status_color = "#10b981" if self.ffmpeg_found and self.ffprobe_found else "#ef4444"
        
        status_label = tk.Label(header_frame, text=status_text, 
                               bg="#2563eb", fg=status_color, 
                               font=("Segoe UI", 10, "bold"))
        status_label.pack(side="right", padx=20, pady=15)
        
        if not (self.ffmpeg_found and self.ffprobe_found):
            link_label = tk.Label(header_frame, text="Télécharger FFmpeg", 
                                 bg="#2563eb", fg="#fbbf24", 
                                 font=("Segoe UI", 9, "underline"), cursor="hand2")
            link_label.pack(side="right", padx=5, pady=15)
    
    def create_input_section(self):
        """Crée la section des fichiers d'entrée."""
        input_frame = ttk.LabelFrame(self.root, text="  📁 Fichiers d'entrée  ", 
                                     style="Custom.TLabelframe", padding=15)
        input_frame.pack(fill="x", padx=20, pady=(0, 10))
        
        # Vidéo
        video_label = tk.Label(input_frame, text="Fichier vidéo :", 
                              bg="#f3f4f6", fg="#1f2937", font=("Segoe UI", 9))
        video_label.grid(row=0, column=0, sticky="w", pady=(0, 5))
        
        video_entry = ttk.Entry(input_frame, textvariable=self.video_path_var, width=60)
        video_entry.grid(row=1, column=0, sticky="ew", padx=(0, 10))
        ToolTip(video_entry, "Sélectionnez le fichier vidéo source (MP4, MOV, AVI, MKV)")
        
        video_btn = ttk.Button(input_frame, text="Parcourir...", command=self.select_video)
        video_btn.grid(row=1, column=1)
        
        # CSV
        csv_label = tk.Label(input_frame, text="Fichier CSV (timecodes) :", 
                            bg="#f3f4f6", fg="#1f2937", font=("Segoe UI", 9))
        csv_label.grid(row=2, column=0, sticky="w", pady=(15, 5))
        
        csv_entry = ttk.Entry(input_frame, textvariable=self.csv_path_var, width=60)
        csv_entry.grid(row=3, column=0, sticky="ew", padx=(0, 10))
        ToolTip(csv_entry, "Fichier CSV avec colonnes: id;start_time;end_time\nFormats: MM:SS:FF ou HH:MM:SS:FF")
        
        csv_btn = ttk.Button(input_frame, text="Parcourir...", command=self.select_csv)
        csv_btn.grid(row=3, column=1)
        
        # Dossier de sortie
        output_label = tk.Label(input_frame, text="Dossier de sortie :", 
                               bg="#f3f4f6", fg="#1f2937", font=("Segoe UI", 9))
        output_label.grid(row=4, column=0, sticky="w", pady=(15, 5))
        
        output_entry = ttk.Entry(input_frame, textvariable=self.output_dir_var, width=60)
        output_entry.grid(row=5, column=0, sticky="ew", padx=(0, 10))
        ToolTip(output_entry, "Dossier où seront enregistrés les clips découpés")
        
        output_btn = ttk.Button(input_frame, text="Parcourir...", command=self.select_output_dir)
        output_btn.grid(row=5, column=1)
        
        input_frame.columnconfigure(0, weight=1)
    
    def create_parameters_section(self):
        """Crée la section des paramètres."""
        params_frame = ttk.LabelFrame(self.root, text="  ⚙️ Paramètres  ", 
                                      style="Custom.TLabelframe", padding=15)
        params_frame.pack(fill="x", padx=20, pady=(0, 10))
        
        # Ligne 1: Format et Préfixe
        row1_frame = tk.Frame(params_frame, bg="#f3f4f6")
        row1_frame.pack(fill="x", pady=(0, 10))
        
        # Format
        format_label = tk.Label(row1_frame, text="Format de sortie :", 
                               bg="#f3f4f6", fg="#1f2937", font=("Segoe UI", 9))
        format_label.pack(side="left", padx=(0, 10))
        
        format_combo = ttk.Combobox(row1_frame, textvariable=self.format_var, 
                                   values=["mp4", "avi", "mov", "mkv"], 
                                   state="readonly", width=10)
        format_combo.pack(side="left", padx=(0, 30))
        ToolTip(format_combo, "Format vidéo de sortie")
        
        # Préfixe
        prefix_label = tk.Label(row1_frame, text="Préfixe des fichiers :", 
                               bg="#f3f4f6", fg="#1f2937", font=("Segoe UI", 9))
        prefix_label.pack(side="left", padx=(0, 10))
        
        prefix_entry = ttk.Entry(row1_frame, textvariable=self.prefix_var, width=20)
        prefix_entry.pack(side="left")
        ToolTip(prefix_entry, "Préfixe ajouté au nom de chaque clip (optionnel)")
        
        # Ligne 2: FPS et Padding
        row2_frame = tk.Frame(params_frame, bg="#f3f4f6")
        row2_frame.pack(fill="x")
        
        # FPS
        fps_label = tk.Label(row2_frame, text="FPS (détecté auto) :", 
                            bg="#f3f4f6", fg="#1f2937", font=("Segoe UI", 9))
        fps_label.pack(side="left", padx=(0, 10))
        
        fps_entry = ttk.Entry(row2_frame, textvariable=self.fps_var, width=10)
        fps_entry.pack(side="left", padx=(0, 30))
        ToolTip(fps_entry, "Frames par seconde (détecté automatiquement depuis la vidéo)")
        
        # Padding
        padding_check = ttk.Checkbutton(row2_frame, text="Ajouter 1 seconde avant/après chaque clip", 
                                       variable=self.add_padding_var)
        padding_check.pack(side="left")
        ToolTip(padding_check, "Ajoute une marge de sécurité d'1 seconde avant et après chaque extrait")
    
    def create_action_button(self):
        """Crée le bouton principal d'action."""
        btn_frame = tk.Frame(self.root, bg="#f3f4f6")
        btn_frame.pack(fill="x", padx=20, pady=15)
        
        self.cut_button = ttk.Button(btn_frame, text="🎬 DÉCOUPER LES VIDÉOS", 
                                     command=self.cut_videos, style="Success.TButton")
        self.cut_button.pack(expand=True)
    
    def create_progress_section(self):
        """Crée la section de progression."""
        progress_frame = tk.Frame(self.root, bg="#f3f4f6")
        progress_frame.pack(fill="x", padx=20, pady=(0, 10))
        
        self.progress_label = tk.Label(progress_frame, text="Prêt à découper", 
                                      bg="#f3f4f6", fg="#6b7280", 
                                      font=("Segoe UI", 9))
        self.progress_label.pack(anchor="w", pady=(0, 5))
        
        self.progress_bar = ttk.Progressbar(progress_frame, mode="determinate", 
                                           style="Custom.Horizontal.TProgressbar")
        self.progress_bar.pack(fill="x")
    
    def create_log_section(self):
        """Crée la section du journal."""
        log_frame = ttk.LabelFrame(self.root, text="  📋 Journal des opérations  ", 
                                   style="Custom.TLabelframe", padding=10)
        log_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(log_frame)
        scrollbar.pack(side="right", fill="y")
        
        self.log_text = tk.Text(log_frame, height=12, width=80, 
                               bg="white", fg="#1f2937", 
                               font=("Consolas", 9), 
                               yscrollcommand=scrollbar.set,
                               relief="flat", borderwidth=0)
        self.log_text.pack(fill="both", expand=True)
        scrollbar.config(command=self.log_text.yview)
        
        # Message de bienvenue
        self.log_text.insert("1.0", "🎬 Bienvenue dans Video Timecut\n")
        self.log_text.insert("end", "━" * 80 + "\n")
        self.log_text.insert("end", "Sélectionnez vos fichiers et cliquez sur 'Découper les vidéos' pour commencer.\n\n")
    
    # ========================================================================
    # EVENT HANDLERS
    # ========================================================================
    
    def select_video(self):
        """Sélectionne le fichier vidéo."""
        path = filedialog.askopenfilename(
            title="Sélectionner la vidéo source",
            filetypes=[("Fichiers vidéo", "*.mp4 *.mov *.avi *.mkv"), ("Tous les fichiers", "*.*")]
        )
        if path:
            self.video_path_var.set(path)
            self.log_text.insert("end", f"📹 Vidéo sélectionnée: {os.path.basename(path)}\n")
            
            # Détecter le FPS
            fps = get_video_fps(path)
            if fps:
                self.fps_var.set(fps)
                self.log_text.insert("end", f"✅ FPS détecté automatiquement: {fps}\n")
            else:
                self.log_text.insert("end", f"⚠️ Impossible de détecter le FPS, utilisation de la valeur par défaut\n")
            
            self.log_text.see("end")
    
    def select_csv(self):
        """Sélectionne le fichier CSV."""
        path = filedialog.askopenfilename(
            title="Sélectionner le fichier CSV",
            filetypes=[("Fichiers CSV", "*.csv"), ("Tous les fichiers", "*.*")]
        )
        if path:
            self.csv_path_var.set(path)
            self.log_text.insert("end", f"📄 CSV sélectionné: {os.path.basename(path)}\n")
            self.log_text.see("end")
    
    def select_output_dir(self):
        """Sélectionne le dossier de sortie."""
        path = filedialog.askdirectory(title="Sélectionner le dossier de sortie")
        if path:
            self.output_dir_var.set(path)
            self.log_text.insert("end", f"📁 Dossier de sortie: {path}\n")
            self.log_text.see("end")
    
    def cut_videos(self):
        """Lance le processus de découpe."""
        csv_path = self.csv_path_var.get()
        video_path = self.video_path_var.get()
        output_dir = self.output_dir_var.get()
        output_format = self.format_var.get()
        prefix = self.prefix_var.get().strip()
        extend_one_second = self.add_padding_var.get()
        
        # Validation FPS
        try:
            fps = float(self.fps_var.get())
        except ValueError:
            messagebox.showerror("Erreur", "Valeur FPS invalide. Veuillez entrer un nombre.")
            return
        
        # Validation des champs
        if not all([csv_path, video_path, output_dir, output_format]):
            messagebox.showerror("Erreur", "Veuillez remplir tous les champs requis.")
            return
        
        os.makedirs(output_dir, exist_ok=True)
        
        try:
            with open(csv_path, newline='', encoding='utf-8') as csvfile:
                reader = list(csv.DictReader(csvfile, delimiter=';'))
                total = len(reader)
                self.progress_bar["maximum"] = total
                self.progress_bar["value"] = 0
                
                self.log_text.delete("1.0", "end")
                self.log_text.insert("end", f"🎬 DÉMARRAGE DU DÉCOUPAGE\n")
                self.log_text.insert("end", "━" * 80 + "\n")
                self.log_text.insert("end", f"📊 Nombre de clips: {total}\n")
                self.log_text.insert("end", f"🎞️  FPS: {fps}\n")
                self.log_text.insert("end", f"📦 Format: {output_format.upper()}\n")
                self.log_text.insert("end", "━" * 80 + "\n\n")
                
                success_count = 0
                error_count = 0
                
                for i, row in enumerate(reader):
                    clip_id = row['id']
                    start_time = row['start_time']
                    end_time = row['end_time']
                    
                    try:
                        start_seconds = time_to_seconds(start_time, fps)
                        end_seconds = time_to_seconds(end_time, fps)
                    except ValueError as e:
                        self.log_text.insert("end", f"[{i+1}/{total}] ❌ {clip_id}: {e}\n")
                        error_count += 1
                        continue
                    
                    # Padding
                    if extend_one_second:
                        start_seconds = max(0, start_seconds - 1)
                        end_seconds += 1
                    
                    duration = end_seconds - start_seconds
                    if duration <= 0:
                        self.log_text.insert("end", f"[{i+1}/{total}] ⚠️ {clip_id}: Durée invalide\n")
                        error_count += 1
                        continue
                    
                    filename = f"{prefix}{clip_id}.{output_format}"
                    output_file = os.path.join(output_dir, filename)
                    
                    cmd = [
                        'ffmpeg', '-y',
                        '-ss', str(start_seconds),
                        '-i', video_path,
                        '-t', str(duration),
                        '-c:v', 'libx264',
                        '-preset', 'veryfast',
                        '-crf', '23',
                        '-c:a', 'aac',
                        output_file
                    ]
                    
                    self.log_text.insert("end", f"[{i+1}/{total}] 🎬 {filename}: {start_time} → {end_time}\n")
                    self.log_text.see("end")
                    self.root.update()
                    
                    # Exécuter FFmpeg
                    try:
                        subprocess.run(cmd, capture_output=True, text=True, check=True)
                        success_count += 1
                    except subprocess.CalledProcessError as e:
                        self.log_text.insert("end", f"   ❌ Erreur FFmpeg: {e.stderr[:150]}\n")
                        error_count += 1
                        self.log_text.see("end")
                        continue
                    
                    # Mise à jour progression
                    self.progress_bar["value"] = i + 1
                    percentage = int((i + 1) / total * 100)
                    self.progress_label.config(text=f"Progression: {i+1}/{total} clips ({percentage}%)")
                    self.root.update()
                
                # Résumé final
                self.log_text.insert("end", "\n" + "━" * 80 + "\n")
                self.log_text.insert("end", f"✅ TERMINÉ!\n")
                self.log_text.insert("end", f"   Succès: {success_count} clips\n")
                if error_count > 0:
                    self.log_text.insert("end", f"   Erreurs: {error_count} clips\n")
                self.log_text.insert("end", "━" * 80 + "\n")
                
                messagebox.showinfo("Succès", 
                                   f"Découpage terminé!\n\n✅ {success_count} clips créés\n❌ {error_count} erreurs")
        
        except Exception as e:
            messagebox.showerror("Erreur", f"Une erreur est survenue:\n{str(e)}")
    
    def setup_shortcuts(self):
        """Configure les raccourcis clavier."""
        self.root.bind('<Control-o>', lambda e: self.select_video())
        self.root.bind('<Control-c>', lambda e: self.select_csv())
        self.root.bind('<Control-s>', lambda e: self.select_output_dir())
        self.root.bind('<Control-Return>', lambda e: self.cut_videos())

# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    root = tk.Tk()
    app = VideoTimecutApp(root)
    root.mainloop()
