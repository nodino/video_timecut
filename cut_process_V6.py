import os
import csv
import subprocess
import json
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import webbrowser
from datetime import datetime
from convert_txt_to_csv import convert_subtitles_to_csv, merge_existing_csv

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

def get_video_info(video_path):
    """Récupère les informations de la vidéo."""
    try:
        cmd = [
            'ffprobe',
            '-v', 'error',
            '-select_streams', 'v:0',
            '-show_entries', 'stream=width,height,duration,codec_name',
            '-show_entries', 'format=duration,format_name',
            '-of', 'json',
            video_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        data = json.loads(result.stdout)
        
        info = {}
        if 'streams' in data and len(data['streams']) > 0:
            stream = data['streams'][0]
            info['width'] = stream.get('width', 0)
            info['height'] = stream.get('height', 0)
            info['duration'] = stream.get('duration', data.get('format', {}).get('duration', 0))
            info['codec'] = stream.get('codec_name', 'unknown')
        
        if 'format' in data:
            info['format'] = data['format'].get('format_name', 'unknown')
        
        # Get file modification date
        if os.path.exists(video_path):
            mtime = os.path.getmtime(video_path)
            info['date'] = datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M:%S')
        
        return info
    except Exception as e:
        return {}

def time_to_seconds(time_str, fps=25):
    """Convertit un timecode en secondes."""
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

def format_duration(seconds):
    """Formate une durée en secondes vers HH:MM:SS."""
    try:
        seconds = float(seconds)
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    except:
        return "00:00:00"

# ============================================================================
# CUSTOM WIDGETS
# ============================================================================

class RoundedFrame(tk.Canvas):
    """Frame avec coins arrondis."""
    def __init__(self, parent, width, height, radius=10, bg_color="#1e293b", **kwargs):
        super().__init__(parent, width=width, height=height, highlightthickness=0, bg=parent['bg'], **kwargs)
        self.radius = radius
        self.bg_color = bg_color
        self.rect_id = None
        self.bind('<Configure>', self._draw)
    
    def _draw(self, event=None):
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        r = self.radius
        
        # Draw rounded rect
        points = [
            (r, 0), (w-r, 0), (w, 0, w, r),
            (w, h-r), (w, h, w-r, h),
            (r, h), (0, h, 0, h-r),
            (0, r), (0, 0, r, 0)
        ]
        self.create_polygon(points, smooth=True, fill=self.bg_color, outline="")

class CollapsiblePanel(tk.Frame):
    """Panel collapsible avec header arrondi."""
    def __init__(self, parent, title="", **kwargs):
        if 'bg' not in kwargs:
            kwargs['bg'] = parent['bg']
        super().__init__(parent, **kwargs)
        self.expanded = True
        
        # Container principal (décoratif)
        self.container = RoundedFrame(self, width=10, height=10, bg_color="#1e293b")
        self.container.pack(fill="both", expand=True)
        
        # Header (transparent sur container)
        self.header = tk.Frame(self, bg="#1e293b", height=40, cursor="hand2")
        self.header.place(relx=0, rely=0, relwidth=1, height=40)
        
        # Header style with blue line top
        tk.Frame(self.header, bg="#1e40af", height=3).pack(side="top", fill="x")
        
        self.toggle_btn = tk.Label(self.header, text="▼", bg="#1e293b", 
                                   fg="white", font=("Segoe UI", 10))
        self.toggle_btn.pack(side="left", padx=15, pady=8)
        
        self.title_label = tk.Label(self.header, text=title, bg="#1e293b",
                                    fg="white", font=("Segoe UI", 11, "bold"))
        self.title_label.pack(side="left", pady=8)
        
        # Content frame
        self.content = tk.Frame(self, bg="#1e293b")
        self.content.place(relx=0, rely=0, relwidth=1, relheight=1)
        # Ajustement manuel pour le placement sous le header
        self.content.place_forget()
        
        # Hack pour le layout: on utilise un frame packé invisible pour donner la taille
        self.inner_content = tk.Frame(self, bg="#1e293b")
        self.inner_content.pack(fill="both", expand=True, pady=(40, 0))
        
        # Redirection du contenu vers inner_content
        self.content = self.inner_content
        
        # Bind click
        self.header.bind("<Button-1>", lambda e: self.toggle())
        self.toggle_btn.bind("<Button-1>", lambda e: self.toggle())
        self.title_label.bind("<Button-1>", lambda e: self.toggle())
    
    def toggle(self):
        if self.expanded:
            self.inner_content.pack_forget()
            self.toggle_btn.config(text="▶")
            self.container.config(height=40) # Réduire visuellement (approximatif)
        else:
            self.inner_content.pack(fill="both", expand=True, pady=(40, 0))
            self.toggle_btn.config(text="▼")
        self.expanded = not self.expanded

class ToggleSwitch(tk.Canvas):
    """Toggle switch iOS-style."""
    def __init__(self, parent, variable, **kwargs):
        super().__init__(parent, width=50, height=24, highlightthickness=0, bg=parent['bg'], **kwargs)
        self.variable = variable
        self.bg_on = "#10b981"
        self.bg_off = "#4b5563"
        
        self.bind("<Button-1>", self.toggle)
        self.draw()
    
    def draw(self):
        self.delete("all")
        bg = self.bg_on if self.variable.get() else self.bg_off
        
        self.create_rectangle(0, 0, 50, 24, fill=bg, outline="", tags="bg")
        self.create_oval(2, 2, 22, 22, fill="white", outline="", tags="circle")
        
        if self.variable.get():
            self.coords("circle", 28, 2, 48, 22)
    
    def toggle(self, event=None):
        self.variable.set(not self.variable.get())
        self.draw()

# ============================================================================
# MAIN APPLICATION
# ============================================================================

class VideoTimecutApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Video Timecut - Professional Video Cutter")
        
        # Configurer la fenêtre
        self.root.state('zoomed')
        self.root.minsize(1200, 700)
        
        # Variables
        self.video_path_var = tk.StringVar()
        self.csv_path_var = tk.StringVar()
        self.output_dir_var = tk.StringVar()
        self.prefix_var = tk.StringVar()
        self.fps_var = tk.StringVar(value="25")
        self.padding_var = tk.IntVar(value=0)
        
        # Video info
        self.video_info = {}
        self.csv_data = []
        
        # Vérifier FFmpeg
        self.ffmpeg_found, self.ffprobe_found = check_ffmpeg_installed()
        
        # Configurer le style
        self.setup_styles()
        
        # Créer l'interface
        self.create_ui()
        
        # Raccourcis clavier
        self.setup_shortcuts()
    
    def setup_styles(self):
        """Configure les styles ttk."""
        style = ttk.Style()
        style.theme_use('clam')
        
        bg_main = "#0f172a"
        bg_section = "#1e293b"
        fg_main = "#e2e8f0"
        fg_secondary = "#94a3b8"
        accent_primary = "#3b82f6"
        accent_success = "#10b981"
        
        self.root.configure(bg=bg_main)
        
        style.configure("Custom.TEntry", fieldbackground="#1e293b", foreground=fg_main, 
                       borderwidth=1, insertcolor=fg_main, relief="flat")
        style.map("Custom.TEntry", fieldbackground=[("focus", "#334155")])
        
        style.configure("Primary.TButton", background=accent_primary, foreground="white", 
                       font=("Segoe UI", 9, "bold"), padding=10, relief="flat")
        style.map("Primary.TButton", background=[("active", "#2563eb")])
        
        style.configure("Success.TButton", background=accent_success, foreground="white", 
                       font=("Segoe UI", 14, "bold"), padding=18, relief="flat")
        style.map("Success.TButton", background=[("active", "#059669")])
        
        style.configure("Custom.Horizontal.TProgressbar", background=accent_primary, 
                       troughcolor="#334155", borderwidth=0, thickness=8)
        
        self.colors = {
            'bg_main': bg_main,
            'bg_section': bg_section,
            'fg_main': fg_main,
            'fg_secondary': fg_secondary,
            'accent_primary': accent_primary,
            'accent_success': accent_success
        }
    
    def create_ui(self):
        """Crée l'interface utilisateur."""
        # Header
        self.create_header()
        
        # Container principal
        main_container = tk.Frame(self.root, bg=self.colors['bg_main'])
        main_container.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Utilisation de grid pour des colonnes fixes 50/50
        main_container.grid_columnconfigure(0, weight=1, uniform="group1")
        main_container.grid_columnconfigure(1, weight=1, uniform="group1")
        main_container.grid_rowconfigure(0, weight=1)
        
        # Colonne gauche (50%)
        left_frame = tk.Frame(main_container, bg=self.colors['bg_main'])
        left_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        
        # Colonne droite (50%)
        right_frame = tk.Frame(main_container, bg=self.colors['bg_main'])
        right_frame.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        
        # Contenu
        self.create_left_column(left_frame)
        self.create_right_column(right_frame)
    
    def create_header(self):
        """Crée l'en-tête."""
        header_frame = tk.Frame(self.root, bg="#1e40af", height=60)
        header_frame.pack(fill="x")
        header_frame.pack_propagate(False)
        
        title_label = tk.Label(header_frame, text="🎬 Video Timecut", 
                              bg="#1e40af", fg="white", 
                              font=("Segoe UI", 16, "bold"))
        title_label.pack(side="left", padx=25, pady=15)
        
        # Controls
        controls_frame = tk.Frame(header_frame, bg="#1e40af")
        controls_frame.pack(side="right", padx=20)
        
        # Help button
        help_btn = tk.Label(controls_frame, text="❓", bg="#1e40af", fg="white",
                           font=("Segoe UI", 14), cursor="hand2")
        help_btn.pack(side="right", padx=8)
        help_btn.bind("<Button-1>", lambda e: self.show_help())
        
        # Converter button
        conv_btn = tk.Label(controls_frame, text="📄", bg="#1e40af", fg="white",
                           font=("Segoe UI", 14), cursor="hand2")
        conv_btn.pack(side="right", padx=8)
        conv_btn.bind("<Button-1>", lambda e: self.open_converter_window())
        
        # Fullscreen button
        fullscreen_btn = tk.Label(controls_frame, text="🗖", bg="#1e40af", fg="white",
                                 font=("Segoe UI", 14), cursor="hand2")
        fullscreen_btn.pack(side="right", padx=8)
        fullscreen_btn.bind("<Button-1>", lambda e: self.toggle_fullscreen())
        
        # FFmpeg status
        status_text = "✅" if self.ffmpeg_found and self.ffprobe_found else "❌"
        status_label = tk.Label(controls_frame, text=status_text, 
                               bg="#1e40af", fg="white", font=("Segoe UI", 14))
        status_label.pack(side="right", padx=8)
    
    def create_left_column(self, parent):
        """Crée le contenu de la colonne gauche."""
        # Panel 1: Sélection vidéo + infos
        self.create_video_panel(parent)
        
        # Panel 2: Sélection CSV
        self.create_csv_panel(parent)
        
        # Panel 3: Dossier de sortie
        self.create_output_panel(parent)
        
        # Panel 4: Paramètres avancés
        self.create_advanced_panel(parent)
        
        # Spacer pour pousser les panels vers le haut
        tk.Frame(parent, bg=self.colors['bg_main']).pack(fill="both", expand=True)
    
    def create_video_panel(self, parent):
        """Panel sélection vidéo + informations."""
        panel = CollapsiblePanel(parent, title="📹 Fichier vidéo source", 
                                bg=self.colors['bg_section'])
        panel.pack(fill="both", expand=True, pady=(0, 2))
        
        content = panel.content
        content_inner = tk.Frame(content, bg=self.colors['bg_section'])
        content_inner.pack(fill="both", expand=True, padx=15, pady=15)
        
        # Input
        input_frame = tk.Frame(content_inner, bg=self.colors['bg_section'])
        input_frame.pack(fill="x", pady=(0, 15))
        
        video_entry = ttk.Entry(input_frame, textvariable=self.video_path_var, 
                               style="Custom.TEntry")
        video_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        browse_btn = ttk.Button(input_frame, text="Parcourir", command=self.select_video,
                               style="Primary.TButton")
        browse_btn.pack(side="right")
        
        # Informations
        self.info_frame = tk.Frame(content_inner, bg="#1e293b", relief="flat")
        self.info_frame.pack(fill="both", expand=True, pady=(0, 0))
        
        self.info_labels = {}
        for key, label in [('duration', 'Durée'), ('format', 'Format'), ('date', 'Date')]:
            row = tk.Frame(self.info_frame, bg="#1e293b")
            row.pack(fill="x", padx=10, pady=5)
            
            tk.Label(row, text=f"{label}:", bg="#1e293b", fg="#94a3b8",
                    font=("Segoe UI", 9), width=10, anchor="w").pack(side="left")
            
            value_label = tk.Label(row, text="—", bg="#1e293b", fg="#e2e8f0",
                                  font=("Segoe UI", 9), anchor="w")
            value_label.pack(side="left", fill="x", expand=True)
            
            self.info_labels[key] = value_label
    
    def create_csv_panel(self, parent):
        """Panel sélection CSV."""
        panel = CollapsiblePanel(parent, title="📄 Fichier CSV (timecodes)", 
                                bg=self.colors['bg_section'])
        panel.pack(fill="both", expand=True, pady=(0, 2))
        
        content = panel.content
        content_inner = tk.Frame(content, bg=self.colors['bg_section'])
        content_inner.pack(fill="both", expand=True, padx=15, pady=15)
        
        input_frame = tk.Frame(content_inner, bg=self.colors['bg_section'])
        input_frame.pack(fill="x")
        
        csv_entry = ttk.Entry(input_frame, textvariable=self.csv_path_var, 
                             style="Custom.TEntry")
        csv_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        browse_btn = ttk.Button(input_frame, text="Parcourir", command=self.select_csv,
                               style="Primary.TButton")
        browse_btn.pack(side="right")
    
    def create_output_panel(self, parent):
        """Panel dossier de sortie."""
        panel = CollapsiblePanel(parent, title="📁 Dossier de sortie", 
                                bg=self.colors['bg_section'])
        panel.pack(fill="both", expand=True, pady=(0, 2))
        
        content = panel.content
        content_inner = tk.Frame(content, bg=self.colors['bg_section'])
        content_inner.pack(fill="both", expand=True, padx=15, pady=15)
        
        input_frame = tk.Frame(content_inner, bg=self.colors['bg_section'])
        input_frame.pack(fill="x")
        
        output_entry = ttk.Entry(input_frame, textvariable=self.output_dir_var, 
                                style="Custom.TEntry")
        output_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        browse_btn = ttk.Button(input_frame, text="Parcourir", command=self.select_output_dir,
                               style="Primary.TButton")
        browse_btn.pack(side="right")
    
    def create_advanced_panel(self, parent):
        """Panel paramètres avancés."""
        panel = CollapsiblePanel(parent, title="⚙️ Paramètres avancés", 
                                bg=self.colors['bg_section'])
        panel.pack(fill="both", expand=True, pady=(0, 2))
        
        content = panel.content
        content_inner = tk.Frame(content, bg=self.colors['bg_section'])
        content_inner.pack(fill="both", expand=True, padx=15, pady=15)
        
        # FPS
        fps_frame = tk.Frame(content_inner, bg=self.colors['bg_section'])
        fps_frame.pack(fill="x", pady=(0, 10))
        
        tk.Label(fps_frame, text="FPS:", bg=self.colors['bg_section'],
                fg=self.colors['fg_main'], font=("Segoe UI", 9), width=12, anchor="w").pack(side="left")
        
        fps_entry = ttk.Entry(fps_frame, textvariable=self.fps_var, width=15,
                             style="Custom.TEntry")
        fps_entry.pack(side="left")
        
        # Padding
        padding_frame = tk.Frame(content_inner, bg=self.colors['bg_section'])
        padding_frame.pack(fill="x", pady=(0, 10))
        
        tk.Label(padding_frame, text="Padding (±1s):", bg=self.colors['bg_section'],
                fg=self.colors['fg_main'], font=("Segoe UI", 9), width=12, anchor="w").pack(side="left")
        
        toggle = ToggleSwitch(padding_frame, self.add_padding_var, bg=self.colors['bg_section'])
        toggle.pack(side="left")
        
        # Prefix
        prefix_frame = tk.Frame(content_inner, bg=self.colors['bg_section'])
        prefix_frame.pack(fill="x")
        
        tk.Label(prefix_frame, text="Préfixe:", bg=self.colors['bg_section'],
                fg=self.colors['fg_main'], font=("Segoe UI", 9), width=12, anchor="w").pack(side="left")
        
        prefix_entry = ttk.Entry(prefix_frame, textvariable=self.prefix_var, width=25,
                                style="Custom.TEntry")
        prefix_entry.pack(side="left")
    
    def create_action_button(self, parent):
        """Bouton principal."""
        btn_frame = tk.Frame(parent, bg=self.colors['bg_main'])
        btn_frame.pack(fill="x", pady=(10, 10))
        
        self.cut_button = ttk.Button(btn_frame, text="▶ DÉCOUPER LES CLIPS", 
                                     command=self.cut_videos, style="Success.TButton")
        self.cut_button.pack(fill="x")
    
    def create_progress_section(self, parent):
        """Section progression."""
        frame = tk.Frame(parent, bg=self.colors['bg_main'])
        frame.pack(fill="x", pady=(0, 10))
        
        self.progress_label = tk.Label(frame, text="Prêt à découper", 
                                      bg=self.colors['bg_main'], fg=self.colors['fg_secondary'], 
                                      font=("Segoe UI", 9))
        self.progress_label.pack(anchor="w", pady=(0, 5))
        
        self.progress_bar = ttk.Progressbar(frame, mode="determinate", 
                                           style="Custom.Horizontal.TProgressbar")
        self.progress_bar.pack(fill="x")
    
    def create_video_panel(self, parent):
        """Panel sélection vidéo + informations."""
        panel = CollapsiblePanel(parent, title="📹 Fichier vidéo source", 
                                bg=self.colors['bg_section'])
        panel.pack(fill="x", pady=(0, 10))
        
        content = panel.content
        content_inner = tk.Frame(content, bg=self.colors['bg_section'])
        content_inner.pack(fill="x", padx=15, pady=15)
        
        # Input
        input_frame = tk.Frame(content_inner, bg=self.colors['bg_section'])
        input_frame.pack(fill="x", pady=(0, 15))
        
        video_entry = ttk.Entry(input_frame, textvariable=self.video_path_var, 
                               style="Custom.TEntry")
        video_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        browse_btn = ttk.Button(input_frame, text="Parcourir", command=self.select_video,
                               style="Primary.TButton")
        browse_btn.pack(side="right")
        
        # Informations
        self.info_frame = tk.Frame(content_inner, bg="#1e293b", relief="flat")
        self.info_frame.pack(fill="x", pady=(0, 0))
        
        self.info_labels = {}
        for key, label in [('duration', 'Durée'), ('format', 'Format'), ('date', 'Date')]:
            row = tk.Frame(self.info_frame, bg="#1e293b")
            row.pack(fill="x", padx=10, pady=5)
            
            tk.Label(row, text=f"{label}:", bg="#1e293b", fg="#94a3b8",
                    font=("Segoe UI", 9), width=10, anchor="w").pack(side="left")
            
            value_label = tk.Label(row, text="—", bg="#1e293b", fg="#e2e8f0",
                                  font=("Segoe UI", 9), anchor="w")
            value_label.pack(side="left", fill="x", expand=True)
            
            self.info_labels[key] = value_label
    
    def create_csv_panel(self, parent):
        """Panel sélection CSV."""
        panel = CollapsiblePanel(parent, title="📄 Fichier CSV (timecodes)", 
                                bg=self.colors['bg_section'])
        panel.pack(fill="x", pady=(0, 10))
        
        content = panel.content
        content_inner = tk.Frame(content, bg=self.colors['bg_section'])
        content_inner.pack(fill="x", padx=15, pady=15)
        
        input_frame = tk.Frame(content_inner, bg=self.colors['bg_section'])
        input_frame.pack(fill="x")
        
        csv_entry = ttk.Entry(input_frame, textvariable=self.csv_path_var, 
                             style="Custom.TEntry")
        csv_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        browse_btn = ttk.Button(input_frame, text="Parcourir", command=self.select_csv,
                               style="Primary.TButton")
        browse_btn.pack(side="right")
    
    def create_output_panel(self, parent):
        """Panel dossier de sortie."""
        panel = CollapsiblePanel(parent, title="📁 Dossier de sortie", 
                                bg=self.colors['bg_section'])
        panel.pack(fill="x", pady=(0, 10))
        
        content = panel.content
        content_inner = tk.Frame(content, bg=self.colors['bg_section'])
        content_inner.pack(fill="x", padx=15, pady=15)
        
        input_frame = tk.Frame(content_inner, bg=self.colors['bg_section'])
        input_frame.pack(fill="x")
        
        output_entry = ttk.Entry(input_frame, textvariable=self.output_dir_var, 
                                style="Custom.TEntry")
        output_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        browse_btn = ttk.Button(input_frame, text="Parcourir", command=self.select_output_dir,
                               style="Primary.TButton")
        browse_btn.pack(side="right")
    
    def create_advanced_panel(self, parent):
        """Panel paramètres avancés."""
        panel = CollapsiblePanel(parent, title="⚙️ Paramètres avancés", 
                                bg=self.colors['bg_section'])
        panel.pack(fill="x", pady=(0, 10))
        
        content = panel.content
        content_inner = tk.Frame(content, bg=self.colors['bg_section'])
        content_inner.pack(fill="x", padx=15, pady=15)
        
        # FPS
        fps_frame = tk.Frame(content_inner, bg=self.colors['bg_section'])
        fps_frame.pack(fill="x", pady=(0, 10))
        
        tk.Label(fps_frame, text="FPS:", bg=self.colors['bg_section'],
                fg=self.colors['fg_main'], font=("Segoe UI", 9), width=12, anchor="w").pack(side="left")
        
        fps_entry = ttk.Entry(fps_frame, textvariable=self.fps_var, width=15,
                             style="Custom.TEntry")
        fps_entry.pack(side="left")
        
        # Padding
        padding_frame = tk.Frame(content_inner, bg=self.colors['bg_section'])
        padding_frame.pack(fill="x", pady=(0, 10))
        
        tk.Label(padding_frame, text="Padding (sec):", bg=self.colors['bg_section'],
                fg=self.colors['fg_main'], font=("Segoe UI", 9), width=12, anchor="w").pack(side="left")
        
        padding_spin = ttk.Spinbox(padding_frame, from_=0, to=5, textvariable=self.padding_var, 
                                  width=5, style="Custom.TEntry")
        padding_spin.pack(side="left")
        
        tk.Label(padding_frame, text="(0-5s)", bg=self.colors['bg_section'],
                fg=self.colors['fg_secondary'], font=("Segoe UI", 8)).pack(side="left", padx=5)
        
        # Prefix
        prefix_frame = tk.Frame(content_inner, bg=self.colors['bg_section'])
        prefix_frame.pack(fill="x")
        
        tk.Label(prefix_frame, text="Préfixe:", bg=self.colors['bg_section'],
                fg=self.colors['fg_main'], font=("Segoe UI", 9), width=12, anchor="w").pack(side="left")
        
        prefix_entry = ttk.Entry(prefix_frame, textvariable=self.prefix_var, width=25,
                                style="Custom.TEntry")
        prefix_entry.pack(side="left")
    
    def create_action_button(self, parent):
        """Bouton principal."""
        btn_frame = tk.Frame(parent, bg=self.colors['bg_main'])
        btn_frame.pack(fill="x", pady=20)
        
        self.cut_button = ttk.Button(btn_frame, text="▶ DÉCOUPER LES CLIPS", 
                                     command=self.cut_videos, style="Success.TButton")
        self.cut_button.pack(fill="x")
    
    def create_progress_section(self, parent):
        """Section progression."""
        frame = tk.Frame(parent, bg=self.colors['bg_main'])
        frame.pack(fill="x", pady=(0, 15))
        
        self.progress_label = tk.Label(frame, text="Prêt à découper", 
                                      bg=self.colors['bg_main'], fg=self.colors['fg_secondary'], 
                                      font=("Segoe UI", 9))
        self.progress_label.pack(anchor="w", pady=(0, 5))
        
        self.progress_bar = ttk.Progressbar(frame, mode="determinate", 
                                           style="Custom.Horizontal.TProgressbar")
        self.progress_bar.pack(fill="x")
    
    def create_right_column(self, parent):
        """Crée le contenu de la colonne droite."""
        # Frame pour le CSV (haut, expandable)
        csv_frame = tk.Frame(parent, bg=self.colors['bg_main'])
        csv_frame.pack(side="top", fill="both", expand=True, pady=(0, 10))
        
        # Panel CSV Display
        panel = CollapsiblePanel(csv_frame, title="📊 Aperçu du CSV", 
                                bg=self.colors['bg_section'])
        panel.pack(fill="both", expand=True)
        
        content = panel.content
        
        # Scrollable text widget
        text_frame = tk.Frame(content, bg=self.colors['bg_section'])
        text_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        scrollbar = ttk.Scrollbar(text_frame)
        scrollbar.pack(side="right", fill="y")
        
        self.csv_display = tk.Text(text_frame, bg="#0d0d0d", fg="#e5e5e5", 
                                   font=("Consolas", 9), yscrollcommand=scrollbar.set,
                                   relief="flat", borderwidth=0, wrap="none")
        self.csv_display.pack(fill="both", expand=True)
        scrollbar.config(command=self.csv_display.yview)
        
        # Message initial
        self.csv_display.insert("1.0", "Aucun fichier CSV chargé.\n\nSélectionnez un fichier CSV pour afficher son contenu ici.")
        self.csv_display.config(state="disabled")
        
        # Frame pour l'action (bas, fixe)
        action_frame = tk.Frame(parent, bg=self.colors['bg_main'])
        action_frame.pack(side="bottom", fill="x")
        
        # Bouton découper
        self.create_action_button(action_frame)
        
        # Progress
        self.create_progress_section(action_frame)
    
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
            
            # Get video info
            info = get_video_info(path)
            fps = get_video_fps(path)
            
            if fps:
                self.fps_var.set(fps)
            
            # Update info labels
            if 'duration' in info:
                self.info_labels['duration'].config(text=format_duration(info['duration']))
            
            if 'format' in info:
                self.info_labels['format'].config(text=info['format'].upper())
            
            if 'date' in info:
                self.info_labels['date'].config(text=info['date'])
    
    def select_csv(self):
        """Sélectionne le fichier CSV."""
        path = filedialog.askopenfilename(
            title="Sélectionner le fichier CSV",
            filetypes=[("Fichiers CSV", "*.csv"), ("Tous les fichiers", "*.*")]
        )
        if path:
            # Auto-merge si c'est un fichier brut non fusionné
            if path.endswith("_formatted.csv"):
                if messagebox.askyesno("Fusion automatique", "Ce fichier semble être un export brut.\nVoulez-vous fusionner les timecodes par ID ?"):
                    merged_path = merge_existing_csv(path)
                    if merged_path and os.path.exists(merged_path):
                        self.csv_path_var.set(merged_path)
                        self.load_csv_display(merged_path)
                        return
                        
            self.csv_path_var.set(path)
            self.load_csv_display(path)
    
    def load_csv_display(self, path):
        """Charge et affiche le CSV complet."""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                reader = list(csv.DictReader(f, delimiter=';'))
                self.csv_data = reader
                
                # Clear and display
                self.csv_display.config(state="normal")
                self.csv_display.delete("1.0", "end")
                
                # Header
                self.csv_display.insert("end", f"{'N°':<5} {'ID':<15} {'Début':<15} {'Fin':<15}\n")
                self.csv_display.insert("end", "─" * 60 + "\n")
                
                # Rows
                for i, row in enumerate(reader, 1):
                    clip_id = row.get('id', '')
                    start = row.get('start_time', '')
                    end = row.get('end_time', '')
                    
                    self.csv_display.insert("end", f"{i:<5} {clip_id:<15} {start:<15} {end:<15}\n")
                
                # Summary
                self.csv_display.insert("end", "\n" + "─" * 60 + "\n")
                self.csv_display.insert("end", f"Total: {len(reader)} clips\n")
                
                self.csv_display.config(state="disabled")
                
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible de lire le CSV:\n{str(e)}")
    
    def select_output_dir(self):
        """Sélectionne le dossier de sortie."""
        path = filedialog.askdirectory(title="Sélectionner le dossier de sortie")
        if path:
            self.output_dir_var.set(path)
    
    def cut_videos(self):
        """Lance le processus de découpe avec regroupement par ID."""
        csv_path = self.csv_path_var.get()
        video_path = self.video_path_var.get()
        output_dir = self.output_dir_var.get()
        prefix = self.prefix_var.get().strip()
        padding = self.padding_var.get()
        
        try:
            fps = float(self.fps_var.get())
        except ValueError:
            messagebox.showerror("Erreur", "Valeur FPS invalide.")
            return
        
        if not all([csv_path, video_path, output_dir]):
            messagebox.showerror("Erreur", "Veuillez remplir tous les champs requis.")
            return
        
        os.makedirs(output_dir, exist_ok=True)
        temp_dir = os.path.join(output_dir, "temp_segments")
        
        try:
            # 1. Lire et regrouper par ID
            clips_by_id = {}
            with open(csv_path, newline='', encoding='utf-8') as csvfile:
                reader = list(csv.DictReader(csvfile, delimiter=';'))
                for row in reader:
                    clip_id = row['id'].strip()
                    if not clip_id:
                        continue
                    if clip_id not in clips_by_id:
                        clips_by_id[clip_id] = []
                    clips_by_id[clip_id].append(row)
            
            total_operations = sum(len(segments) for segments in clips_by_id.values()) + len(clips_by_id)
            self.progress_bar["maximum"] = total_operations
            current_progress = 0
            
            success_count = 0
            error_count = 0
            
            os.makedirs(temp_dir, exist_ok=True)
            
            # 2. Traiter chaque ID
            for clip_id, segments in clips_by_id.items():
                segment_files = []
                
                # Découper chaque segment
                for i, segment in enumerate(segments):
                    try:
                        start_time = segment['start_time']
                        end_time = segment['end_time']
                        
                        start_seconds = time_to_seconds(start_time, fps)
                        end_seconds = time_to_seconds(end_time, fps)
                        
                        if padding > 0:
                            start_seconds = max(0, start_seconds - padding)
                            end_seconds += padding
                        
                        duration = end_seconds - start_seconds
                        if duration <= 0:
                            error_count += 1
                            continue
                        
                        # Nom temporaire unique
                        temp_name = f"{clip_id}_seg{i}.mp4"
                        temp_path = os.path.join(temp_dir, temp_name)
                        
                        cmd = [
                            'ffmpeg', '-y',
                            '-ss', str(start_seconds),
                            '-i', video_path,
                            '-t', str(duration),
                            '-c:v', 'libx264',
                            '-preset', 'veryfast',
                            '-crf', '23',
                            '-c:a', 'aac',
                            temp_path
                        ]
                        
                        subprocess.run(cmd, capture_output=True, check=True)
                        segment_files.append(temp_path)
                        
                    except Exception as e:
                        print(f"Erreur segment {clip_id}: {e}")
                        error_count += 1
                    
                    current_progress += 1
                    self.update_progress(current_progress, total_operations, f"Découpe {clip_id} ({i+1}/{len(segments)})")
                
                # Concaténer si segments valides
                if segment_files:
                    final_name = f"{prefix}{clip_id}.mp4"
                    final_path = os.path.join(output_dir, final_name)
                    
                    if len(segment_files) == 1:
                        # Juste déplacer si un seul segment
                        shutil.move(segment_files[0], final_path)
                        success_count += 1
                    else:
                        # Concaténer
                        if self.concat_videos(segment_files, final_path, temp_dir):
                            success_count += 1
                        else:
                            error_count += 1
                
                current_progress += 1
                self.update_progress(current_progress, total_operations, f"Finalisation {clip_id}")

            # Nettoyage
            try:
                shutil.rmtree(temp_dir)
            except:
                pass
                
            messagebox.showinfo("Succès", f"✅ {success_count} clips finaux créés\n❌ {error_count} erreurs segments")
            self.progress_label.config(text="Terminé")
            self.progress_bar["value"] = 0
            
        except Exception as e:
            messagebox.showerror("Erreur", str(e))
            # Tenter nettoyage même en cas d'erreur
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir)

    def concat_videos(self, video_files, output_path, temp_dir):
        """Concatène une liste de fichiers vidéo mp4."""
        try:
            # Créer fichier liste pour ffmpeg
            list_path = os.path.join(temp_dir, "concat_list.txt")
            with open(list_path, 'w', encoding='utf-8') as f:
                for video in video_files:
                    # Windows path escape
                    safe_path = video.replace('\\', '/').replace("'", "'\\''")
                    f.write(f"file '{safe_path}'\n")
            
            cmd = [
                'ffmpeg', '-y',
                '-f', 'concat',
                '-safe', '0',
                '-i', list_path,
                '-c', 'copy',
                output_path
            ]
            
            subprocess.run(cmd, capture_output=True, check=True)
            return True
        except Exception as e:
            print(f"Erreur concaténation: {e}")
            return False

    def update_progress(self, current, total, message):
        """Met à jour la barre de progression."""
        percentage = int(current / total * 100)
        self.progress_bar["value"] = current
        self.progress_label.config(text=f"{message} ({percentage}%)")
        self.root.update()
    
    def toggle_fullscreen(self):
        """Toggle fullscreen."""
        current = self.root.attributes('-fullscreen')
        self.root.attributes('-fullscreen', not current)
    
    def show_help(self):
        """Affiche l'aide avec option de téléchargement du CSV exemple."""
        help_window = tk.Toplevel(self.root)
        help_window.title("Aide - Video Timecut")
        help_window.geometry("600x500")
        help_window.configure(bg=self.colors['bg_main'])
        
        # Content
        text_frame = tk.Frame(help_window, bg=self.colors['bg_main'])
        text_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        help_text = tk.Text(text_frame, wrap="word", bg="#1e293b", fg="#e2e8f0",
                           font=("Segoe UI", 10), padx=15, pady=15, relief="flat")
        help_text.pack(fill="both", expand=True)
        
        help_content = """🎬 VIDEO TIMECUT - AIDE

RACCOURCIS CLAVIER:
• F1 - Afficher cette aide
• F11 - Plein écran
• Ctrl+O - Ouvrir vidéo
• Ctrl+C - Ouvrir CSV
• Ctrl+S - Dossier de sortie

FORMAT CSV:
Le fichier CSV doit contenir 3 colonnes séparées par des points-virgules (;):
• id : Identifiant du clip
• start_time : Timecode de début
• end_time : Timecode de fin

FORMATS DE TIMECODE:
• MM:SS:FF (vidéos < 1h)
• HH:MM:SS:FF (vidéos longues)

EXEMPLE:
id;start_time;end_time
clip1;0:53:43;1:16:10
clip2;1:19:40;1:44:10

TÉLÉCHARGER LE CSV EXEMPLE:
Cliquez sur le bouton ci-dessous pour télécharger un fichier CSV d'exemple.
"""
        
        help_text.insert("1.0", help_content)
        help_text.config(state="disabled")
        
        # Download button
        btn_frame = tk.Frame(help_window, bg=self.colors['bg_main'])
        btn_frame.pack(pady=10)
        
        download_btn = ttk.Button(btn_frame, text="📥 Télécharger CSV Exemple", 
                                 command=self.download_csv_template,
                                 style="Primary.TButton")
        download_btn.pack()
    
    def download_csv_template(self):
        """Télécharge le fichier CSV template."""
        save_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("Fichiers CSV", "*.csv")],
            initialfile="timecode_template.csv"
        )
        
        if save_path:
            try:
                template_content = """id;start_time;end_time
clip1;0:53:43;1:16:10
clip2;1:19:40;1:44:10
clip3;1:51:08;2:12:17
clip4;2:29:06;2:32:47
clip5;2:40:00;2:55:18
"""
                with open(save_path, 'w', encoding='utf-8') as f:
                    f.write(template_content)
                
                messagebox.showinfo("Succès", f"CSV exemple enregistré:\n{save_path}")
            except Exception as e:
                messagebox.showerror("Erreur", f"Impossible de sauvegarder:\n{str(e)}")
    
    def setup_shortcuts(self):
        """Configure les raccourcis clavier."""
        self.root.bind('<Control-o>', lambda e: self.select_video())
        self.root.bind('<Control-c>', lambda e: self.select_csv())
        self.root.bind('<Control-s>', lambda e: self.select_output_dir())
        self.root.bind('<F1>', lambda e: self.show_help())
        self.root.bind('<F11>', lambda e: self.toggle_fullscreen())
        self.root.bind('<Escape>', lambda e: self.root.attributes('-fullscreen', False))

    def open_converter_window(self):
        """Ouvre la fenêtre de conversion de transcription."""
        window = tk.Toplevel(self.root)
        window.title("Convertisseur Transcription")
        window.geometry("500x250")
        window.configure(bg=self.colors['bg_main'])
        
        # Title
        tk.Label(window, text="Convertir TXT vers CSV", bg=self.colors['bg_main'], 
                 fg="white", font=("Segoe UI", 14, "bold")).pack(pady=20)
        
        # File selection
        frame = tk.Frame(window, bg=self.colors['bg_main'])
        frame.pack(fill="x", padx=20)
        
        tk.Label(frame, text="Fichier transcription (.txt):", bg=self.colors['bg_main'], 
                 fg=self.colors['fg_secondary']).pack(anchor="w")
        
        entry_frame = tk.Frame(frame, bg=self.colors['bg_main'])
        entry_frame.pack(fill="x", pady=5)
        
        path_var = tk.StringVar()
        entry = ttk.Entry(entry_frame, textvariable=path_var, style="Custom.TEntry")
        entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        def browse():
            f = filedialog.askopenfilename(filetypes=[("Text files", "*.txt")])
            if f: path_var.set(f)
            
        ttk.Button(entry_frame, text="...", command=browse, width=5).pack(side="right")
        
        # Convert button
        def run_conversion():
            input_path = path_var.get()
            if not input_path or not os.path.exists(input_path):
                messagebox.showerror("Erreur", "Veuillez sélectionner un fichier valide.")
                return
            
            try:
                # La fonction crée le fichier dans le même dossier
                convert_subtitles_to_csv(input_path)
                
                # Feedback
                dirname = os.path.dirname(input_path)
                basename = os.path.basename(input_path)
                name_without_ext = os.path.splitext(basename)[0]
                output_path = os.path.join(dirname, f"{name_without_ext}_formatted_merged.csv")
                
                if messagebox.askyesno("Succès", f"Fichier créé :\n{output_path}\n\nVoulez-vous le charger maintenant ?"):
                    self.csv_path_var.set(output_path)
                    self.load_csv_display(output_path)
                    window.destroy()
                    
            except Exception as e:
                messagebox.showerror("Erreur", str(e))
        
        ttk.Button(window, text="Convertir maintenant", command=run_conversion, 
                   style="Success.TButton").pack(pady=30)

# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    root = tk.Tk()
    app = VideoTimecutApp(root)
    root.mainloop()
