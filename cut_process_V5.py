import os
import csv
import subprocess
import json
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import webbrowser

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
    def __init__(self, widget, text, dark_mode=False):
        self.widget = widget
        self.text = text
        self.dark_mode = dark_mode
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
        
        bg_color = "#1f2937" if self.dark_mode else "#374151"
        label = tk.Label(self.tooltip, text=self.text, background=bg_color, 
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
        
        # Mode sombre par défaut
        self.dark_mode = True
        self.is_fullscreen = False
        
        # Configurer la fenêtre
        self.root.state('zoomed')  # Maximisé au démarrage
        self.root.minsize(800, 600)
        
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
        """Configure les styles ttk personnalisés selon le mode."""
        style = ttk.Style()
        style.theme_use('clam')
        
        if self.dark_mode:
            # Dark Mode Colors
            bg_main = "#1a1a1a"
            bg_section = "#2d2d2d"
            fg_main = "#e5e5e5"
            fg_secondary = "#9ca3af"
            accent_primary = "#3b82f6"
            accent_success = "#10b981"
            
            self.root.configure(bg=bg_main)
            
            # LabelFrame
            style.configure("Custom.TLabelframe", background=bg_section, borderwidth=1, relief="solid", bordercolor="#404040")
            style.configure("Custom.TLabelframe.Label", background=bg_section, 
                           foreground=fg_main, font=("Segoe UI", 10, "bold"))
            
            # Entry
            style.configure("Custom.TEntry", fieldbackground="#1f1f1f", foreground=fg_main, 
                           borderwidth=1, insertcolor=fg_main)
            style.map("Custom.TEntry", fieldbackground=[("focus", "#252525")])
            
            # Combobox
            style.configure("TCombobox", fieldbackground="#1f1f1f", background="#2d2d2d",
                           foreground=fg_main, arrowcolor=fg_main, borderwidth=1)
            style.map("TCombobox", fieldbackground=[("readonly", "#1f1f1f")])
            
            # Checkbutton
            style.configure("TCheckbutton", background=bg_section, foreground=fg_main,
                           font=("Segoe UI", 9))
            
        else:
            # Light Mode Colors
            bg_main = "#f3f4f6"
            bg_section = "#ffffff"
            fg_main = "#1f2937"
            fg_secondary = "#6b7280"
            accent_primary = "#2563eb"
            accent_success = "#10b981"
            
            self.root.configure(bg=bg_main)
            
            style.configure("Custom.TLabelframe", background=bg_section, borderwidth=2, relief="solid")
            style.configure("Custom.TLabelframe.Label", background=bg_section, 
                           foreground=fg_main, font=("Segoe UI", 10, "bold"))
            
            style.configure("Custom.TEntry", fieldbackground="white", borderwidth=1)
            style.configure("TCheckbutton", background=bg_section, foreground=fg_main)
        
        # Boutons (communs)
        style.configure("Primary.TButton", background=accent_primary, foreground="white", 
                       font=("Segoe UI", 9, "bold"), padding=8)
        style.map("Primary.TButton", background=[("active", "#1d4ed8")])
        
        style.configure("Success.TButton", background=accent_success, foreground="white", 
                       font=("Segoe UI", 12, "bold"), padding=15)
        style.map("Success.TButton", background=[("active", "#059669")])
        
        style.configure("Help.TButton", background="#6366f1", foreground="white", 
                       font=("Segoe UI", 9, "bold"), padding=8)
        style.map("Help.TButton", background=[("active", "#4f46e5")])
        
        # Barre de progression
        style.configure("Custom.Horizontal.TProgressbar", background=accent_primary, 
                       troughcolor="#404040" if self.dark_mode else "#e5e7eb", 
                       borderwidth=0, thickness=25)
        
        # Stocker les couleurs pour utilisation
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
        # En-tête avec statut FFmpeg
        self.create_header()
        
        # Container principal avec scrollbar
        self.create_main_container()
        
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
        header_bg = "#1e40af" if self.dark_mode else "#2563eb"
        
        header_frame = tk.Frame(self.root, bg=header_bg, height=70)
        header_frame.pack(fill="x", pady=(0, 10))
        header_frame.pack_propagate(False)
        
        # Titre
        title_label = tk.Label(header_frame, text="🎬 Video Timecut", 
                              bg=header_bg, fg="white", 
                              font=("Segoe UI", 18, "bold"))
        title_label.pack(side="left", padx=25, pady=20)
        
        # Boutons de contrôle (droite)
        controls_frame = tk.Frame(header_frame, bg=header_bg)
        controls_frame.pack(side="right", padx=20)
        
        # Bouton Aide
        help_btn = ttk.Button(controls_frame, text="❓ Aide", command=self.show_help,
                             style="Help.TButton")
        help_btn.pack(side="right", padx=5)
        ToolTip(help_btn, "Afficher le manuel d'utilisation (F1)", self.dark_mode)
        
        # Bouton Dark Mode Toggle
        theme_text = "☀️ Mode Clair" if self.dark_mode else "🌙 Mode Sombre"
        theme_btn = ttk.Button(controls_frame, text=theme_text, command=self.toggle_dark_mode,
                              style="Primary.TButton")
        theme_btn.pack(side="right", padx=5)
        self.theme_btn = theme_btn
        
        # Bouton Plein écran
        fullscreen_text = "🗗 Fenêtre" if self.is_fullscreen else "🗖 Plein écran"
        fullscreen_btn = ttk.Button(controls_frame, text=fullscreen_text, 
                                    command=self.toggle_fullscreen,
                                    style="Primary.TButton")
        fullscreen_btn.pack(side="right", padx=5)
        self.fullscreen_btn = fullscreen_btn
        ToolTip(fullscreen_btn, "Basculer en plein écran (F11)", self.dark_mode)
        
        # Statut FFmpeg
        status_text = "✅ FFmpeg détecté" if self.ffmpeg_found and self.ffprobe_found else "❌ FFmpeg non détecté"
        status_color = "#10b981" if self.ffmpeg_found and self.ffprobe_found else "#ef4444"
        
        status_label = tk.Label(controls_frame, text=status_text, 
                               bg=header_bg, fg=status_color, 
                               font=("Segoe UI", 10, "bold"))
        status_label.pack(side="right", padx=15)
    
    def create_main_container(self):
        """Crée le container principal scrollable."""
        self.main_container = tk.Frame(self.root, bg=self.colors['bg_main'])
        self.main_container.pack(fill="both", expand=True, padx=20)
    
    def create_input_section(self):
        """Crée la section des fichiers d'entrée."""
        input_frame = ttk.LabelFrame(self.main_container, text="  📁 Fichiers d'entrée  ", 
                                     style="Custom.TLabelframe", padding=20)
        input_frame.pack(fill="x", pady=(0, 15))
        
        # Vidéo
        self.create_file_input(input_frame, "Fichier vidéo :", self.video_path_var, 
                              self.select_video, 0, 
                              "Sélectionnez le fichier vidéo source (MP4, MOV, AVI, MKV)")
        
        # CSV
        self.create_file_input(input_frame, "Fichier CSV (timecodes) :", self.csv_path_var, 
                              self.select_csv, 2, 
                              "Fichier CSV avec colonnes: id;start_time;end_time\nFormats: MM:SS:FF ou HH:MM:SS:FF")
        
        # Dossier de sortie
        self.create_file_input(input_frame, "Dossier de sortie :", self.output_dir_var, 
                              self.select_output_dir, 4, 
                              "Dossier où seront enregistrés les clips découpés")
        
        input_frame.columnconfigure(0, weight=1)
    
    def create_file_input(self, parent, label_text, var, command, row, tooltip_text):
        """Crée un champ de saisie de fichier."""
        label = tk.Label(parent, text=label_text, 
                        bg=self.colors['bg_section'], fg=self.colors['fg_main'], 
                        font=("Segoe UI", 9))
        label.grid(row=row, column=0, sticky="w", pady=(0 if row == 0 else 15, 5))
        
        entry = ttk.Entry(parent, textvariable=var, width=70, style="Custom.TEntry")
        entry.grid(row=row+1, column=0, sticky="ew", padx=(0, 10))
        ToolTip(entry, tooltip_text, self.dark_mode)
        
        btn = ttk.Button(parent, text="Parcourir...", command=command, style="Primary.TButton")
        btn.grid(row=row+1, column=1)
    
    def create_parameters_section(self):
        """Crée la section des paramètres."""
        params_frame = ttk.LabelFrame(self.main_container, text="  ⚙️ Paramètres  ", 
                                      style="Custom.TLabelframe", padding=20)
        params_frame.pack(fill="x", pady=(0, 15))
        
        # Ligne 1: Format et Préfixe
        row1_frame = tk.Frame(params_frame, bg=self.colors['bg_section'])
        row1_frame.pack(fill="x", pady=(0, 15))
        
        # Format
        format_label = tk.Label(row1_frame, text="Format de sortie :", 
                               bg=self.colors['bg_section'], fg=self.colors['fg_main'], 
                               font=("Segoe UI", 9))
        format_label.pack(side="left", padx=(0, 10))
        
        format_combo = ttk.Combobox(row1_frame, textvariable=self.format_var, 
                                   values=["mp4", "avi", "mov", "mkv"], 
                                   state="readonly", width=10)
        format_combo.pack(side="left", padx=(0, 40))
        ToolTip(format_combo, "Format vidéo de sortie", self.dark_mode)
        
        # Préfixe
        prefix_label = tk.Label(row1_frame, text="Préfixe des fichiers :", 
                               bg=self.colors['bg_section'], fg=self.colors['fg_main'], 
                               font=("Segoe UI", 9))
        prefix_label.pack(side="left", padx=(0, 10))
        
        prefix_entry = ttk.Entry(row1_frame, textvariable=self.prefix_var, width=25, 
                                style="Custom.TEntry")
        prefix_entry.pack(side="left")
        ToolTip(prefix_entry, "Préfixe ajouté au nom de chaque clip (optionnel)", self.dark_mode)
        
        # Ligne 2: FPS et Padding
        row2_frame = tk.Frame(params_frame, bg=self.colors['bg_section'])
        row2_frame.pack(fill="x")
        
        # FPS
        fps_label = tk.Label(row2_frame, text="FPS (détecté auto) :", 
                            bg=self.colors['bg_section'], fg=self.colors['fg_main'], 
                            font=("Segoe UI", 9))
        fps_label.pack(side="left", padx=(0, 10))
        
        fps_entry = ttk.Entry(row2_frame, textvariable=self.fps_var, width=10, 
                             style="Custom.TEntry")
        fps_entry.pack(side="left", padx=(0, 40))
        ToolTip(fps_entry, "Frames par seconde (détecté automatiquement depuis la vidéo)", self.dark_mode)
        
        # Padding
        padding_check = ttk.Checkbutton(row2_frame, text="Ajouter 1 seconde avant/après chaque clip", 
                                       variable=self.add_padding_var, style="TCheckbutton")
        padding_check.pack(side="left")
        ToolTip(padding_check, "Ajoute une marge de sécurité d'1 seconde avant et après chaque extrait", self.dark_mode)
    
    def create_action_button(self):
        """Crée le bouton principal d'action."""
        btn_frame = tk.Frame(self.main_container, bg=self.colors['bg_main'])
        btn_frame.pack(fill="x", pady=20)
        
        self.cut_button = ttk.Button(btn_frame, text="🎬 DÉCOUPER LES VIDÉOS", 
                                     command=self.cut_videos, style="Success.TButton")
        self.cut_button.pack(expand=True)
    
    def create_progress_section(self):
        """Crée la section de progression."""
        progress_frame = tk.Frame(self.main_container, bg=self.colors['bg_main'])
        progress_frame.pack(fill="x", pady=(0, 15))
        
        self.progress_label = tk.Label(progress_frame, text="Prêt à découper", 
                                      bg=self.colors['bg_main'], fg=self.colors['fg_secondary'], 
                                      font=("Segoe UI", 10))
        self.progress_label.pack(anchor="w", pady=(0, 8))
        
        self.progress_bar = ttk.Progressbar(progress_frame, mode="determinate", 
                                           style="Custom.Horizontal.TProgressbar")
        self.progress_bar.pack(fill="x")
    
    def create_log_section(self):
        """Crée la section du journal."""
        log_frame = ttk.LabelFrame(self.main_container, text="  📋 Journal des opérations  ", 
                                   style="Custom.TLabelframe", padding=15)
        log_frame.pack(fill="both", expand=True, pady=(0, 10))
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(log_frame)
        scrollbar.pack(side="right", fill="y")
        
        log_bg = "#0d0d0d" if self.dark_mode else "white"
        log_fg = "#e5e5e5" if self.dark_mode else "#1f2937"
        
        self.log_text = tk.Text(log_frame, height=15, 
                               bg=log_bg, fg=log_fg, 
                               font=("Consolas", 9), 
                               yscrollcommand=scrollbar.set,
                               relief="flat", borderwidth=0,
                               insertbackground=log_fg)
        self.log_text.pack(fill="both", expand=True)
        scrollbar.config(command=self.log_text.yview)
        
        # Message de bienvenue
        self.log_text.insert("1.0", "🎬 Bienvenue dans Video Timecut\n")
        self.log_text.insert("end", "━" * 80 + "\n")
        self.log_text.insert("end", "Sélectionnez vos fichiers et cliquez sur 'Découper les vidéos' pour commencer.\n")
        self.log_text.insert("end", "Appuyez sur F1 pour afficher l'aide.\n\n")
    
    # ========================================================================
    # EVENT HANDLERS
    # ========================================================================
    
    def toggle_dark_mode(self):
        """Bascule entre mode sombre et clair."""
        self.dark_mode = not self.dark_mode
        messagebox.showinfo("Mode changé", 
                           "Le changement de thème sera appliqué au prochain démarrage de l'application.")
    
    def toggle_fullscreen(self):
        """Bascule le mode plein écran."""
        self.is_fullscreen = not self.is_fullscreen
        self.root.attributes('-fullscreen', self.is_fullscreen)
        
        # Mettre à jour le texte du bouton
        fullscreen_text = "🗗 Fenêtre" if self.is_fullscreen else "🗖 Plein écran"
        self.fullscreen_btn.config(text=fullscreen_text)
    
    def show_help(self):
        """Affiche le manuel d'utilisation."""
        help_window = tk.Toplevel(self.root)
        help_window.title("Manuel d'utilisation - Video Timecut")
        help_window.geometry("700x600")
        help_window.configure(bg=self.colors['bg_main'])
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(help_window)
        scrollbar.pack(side="right", fill="y")
        
        # Text widget
        help_bg = "#0d0d0d" if self.dark_mode else "white"
        help_fg = "#e5e5e5" if self.dark_mode else "#1f2937"
        
        help_text = tk.Text(help_window, wrap="word", bg=help_bg, fg=help_fg,
                           font=("Segoe UI", 10), padx=20, pady=20,
                           yscrollcommand=scrollbar.set)
        help_text.pack(fill="both", expand=True)
        scrollbar.config(command=help_text.yview)
        
        # Contenu du manuel
        manual_content = """🎬 VIDEO TIMECUT - MANUEL D'UTILISATION

═══════════════════════════════════════════════════════════════════

📖 DÉMARRAGE RAPIDE

1. Sélectionnez votre fichier vidéo source
2. Sélectionnez le fichier CSV contenant les timecodes
3. Choisissez le dossier de sortie
4. Configurez les paramètres (format, FPS, etc.)
5. Cliquez sur "DÉCOUPER LES VIDÉOS"

═══════════════════════════════════════════════════════════════════

📄 FORMAT DU FICHIER CSV

Le fichier CSV doit contenir 3 colonnes séparées par des points-virgules (;) :
- id : Identifiant unique du clip
- start_time : Timecode de début
- end_time : Timecode de fin

Exemple :
id;start_time;end_time
clip1;0:53:43;1:16:10
clip2;1:19:40;1:44:10
clip3;01:00:05:30;01:00:15:45

FORMATS DE TIMECODE SUPPORTÉS :
• MM:SS:FF - Minutes:Secondes:Frames (vidéos < 1h)
• HH:MM:SS:FF - Heures:Minutes:Secondes:Frames (vidéos longues)

═══════════════════════════════════════════════════════════════════

⚙️ PARAMÈTRES

FORMAT DE SORTIE
Choisissez parmi : MP4, AVI, MOV, MKV
Recommandé : MP4 (meilleure compatibilité)

PRÉFIXE DES FICHIERS
Texte ajouté avant chaque nom de clip (optionnel)
Exemple : "projet_" donnera "projet_clip1.mp4"

FPS (FRAMES PAR SECONDE)
Détecté automatiquement depuis la vidéo source
Modifiable manuellement si nécessaire

PADDING
Ajoute 1 seconde avant et après chaque clip
Utile pour éviter les coupures trop précises

═══════════════════════════════════════════════════════════════════

⌨️ RACCOURCIS CLAVIER

Ctrl+O         Ouvrir vidéo
Ctrl+C         Ouvrir CSV
Ctrl+S         Choisir dossier de sortie
Ctrl+Enter     Lancer le découpage
F1             Afficher cette aide
F11            Plein écran
Échap          Quitter le plein écran

═══════════════════════════════════════════════════════════════════

💡 ASTUCES

• Survolez les champs pour voir des infobulles explicatives
• Le FPS est détecté automatiquement depuis la vidéo
• Les erreurs FFmpeg sont affichées dans le journal
• La progression est affichée en temps réel
• Utilisez le mode sombre pour réduire la fatigue oculaire

═══════════════════════════════════════════════════════════════════

🔧 PRÉREQUIS

FFmpeg et FFprobe doivent être installés sur votre système.

INSTALLATION :
• Windows : https://ffmpeg.org/download.html
• Linux : sudo apt-get install ffmpeg
• macOS : brew install ffmpeg

Le statut FFmpeg est affiché dans l'en-tête de l'application.

═══════════════════════════════════════════════════════════════════

❓ SUPPORT

Pour plus d'informations, consultez le fichier USER_GUIDE.md
dans le dossier de l'application.
"""
        
        help_text.insert("1.0", manual_content)
        help_text.config(state="disabled")  # Lecture seule
        
        # Bouton Fermer
        close_btn = ttk.Button(help_window, text="Fermer", command=help_window.destroy,
                              style="Primary.TButton")
        close_btn.pack(pady=10)
    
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
        self.root.bind('<F1>', lambda e: self.show_help())
        self.root.bind('<F11>', lambda e: self.toggle_fullscreen())
        self.root.bind('<Escape>', lambda e: self.root.attributes('-fullscreen', False) if self.is_fullscreen else None)

# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    root = tk.Tk()
    app = VideoTimecutApp(root)
    root.mainloop()
