import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import pandas as pd
import subprocess
import os
import threading
import sys
import re

# --- PARAMÈTRES PAR DÉFAUT ---
DEFAULT_PADDING = 1.5  # Ajoute 1.5 sec avant et après

class AutoCutLogic:
    """Gère toute la logique métier"""
    
    @staticmethod
    def timecode_to_seconds(tc_str):
        """Convertit les timecodes (HH:MM:SS,ms ou MM:SS,ms) en secondes"""
        try:
            tc_str = str(tc_str).replace(',', '.').strip()
            parts = tc_str.split(':')
            
            h, m, s = 0, 0, 0.0
            
            if len(parts) == 3:   # HH:MM:SS
                h, m, s = int(parts[0]), int(parts[1]), float(parts[2])
            elif len(parts) == 2: # MM:SS (Excel)
                m, s = int(parts[0]), float(parts[1])
            elif len(parts) == 1: # SS
                s = float(parts[0])
            else:
                return -1.0
            return h * 3600 + m * 60 + s
        except:
            return -1.0

    @staticmethod
    def sanitize_filename(name):
        """Nettoie le tag pour qu'il soit un nom de fichier valide"""
        # Garde seulement lettres, chiffres, tirets et underscores
        return re.sub(r'[^a-zA-Z0-9_\-]', '_', str(name))

    @staticmethod
    def extract_blocks_by_tag(df, col_sel, col_start, col_end):
        """
        LOGIQUE "TAG-SENSITIVE" :
        - Groupe les lignes tant que le texte dans 'Selection' est IDENTIQUE.
        - Si le texte change (ex: de 'Intro' à 'Partie1'), on coupe.
        - Si le texte devient vide, on arrête le clip.
        """
        blocks = []
        
        current_tag = None
        current_start = None
        current_end = None
        
        for index, row in df.iterrows():
            # Récupération du tag (ex: "PRES", "INT")
            val = row[col_sel]
            
            # Est-ce une ligne valide ? (Non vide)
            has_content = pd.notna(val) and str(val).strip() != ""
            
            if has_content:
                tag = str(val).strip() # Le nom du tag actuel
                t_start = AutoCutLogic.timecode_to_seconds(row[col_start])
                t_end = AutoCutLogic.timecode_to_seconds(row[col_end])
                
                if t_start < 0 or t_end < 0: continue # Skip erreurs

                if current_tag is None:
                    # DÉBUT d'un nouveau bloc (on venait du vide)
                    current_tag = tag
                    current_start = t_start
                    current_end = t_end
                
                elif tag == current_tag:
                    # MÊME TAG : On prolonge le clip actuel
                    current_end = max(current_end, t_end)
                
                else:
                    # CHANGEMENT DE TAG (ex: on passe de "PRES" à "INT")
                    # 1. On sauvegarde le clip précédent
                    blocks.append((current_start, current_end, current_tag))
                    
                    # 2. On démarre le nouveau clip immédiatement
                    current_tag = tag
                    current_start = t_start
                    current_end = t_end
            
            else:
                # LIGNE VIDE : Fin du clip en cours (s'il y en avait un)
                if current_tag is not None:
                    blocks.append((current_start, current_end, current_tag))
                    current_tag = None
                    current_start = None
                    current_end = None
        
        # Enregistrement du dernier bloc si le fichier finit sur une sélection
        if current_tag is not None:
            blocks.append((current_start, current_end, current_tag))
            
        return blocks

class AutoCutApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AutoCut v7 - Mode Identifiant")
        self.root.geometry("650x600")
        self.root.resizable(False, False)
        self.bg_color = "#f0f2f5"
        self.root.configure(bg=self.bg_color)
        
        self.video_path = tk.StringVar()
        self.csv_path = tk.StringVar()
        self.padding_var = tk.DoubleVar(value=DEFAULT_PADDING)

        self._build_interface()

    def _build_interface(self):
        # Header
        header = tk.Frame(self.root, bg="#8e44ad", height=80)
        header.pack(fill="x")
        tk.Label(header, text="AutoCut Pro : Par Identifiant", font=("Arial", 18, "bold"), fg="white", bg="#8e44ad").pack(pady=20)

        main_frame = tk.Frame(self.root, bg=self.bg_color, padx=20, pady=20)
        main_frame.pack(fill="both", expand=True)

        # 1. Sources
        self._create_section(main_frame, "1. Fichiers Sources")
        self._create_file_input(main_frame, "Vidéo :", self.video_path, "*.mp4 *.mov *.mkv")
        self._create_file_input(main_frame, "CSV Excel :", self.csv_path, "*.csv")

        # 2. Réglages
        self._create_section(main_frame, "2. Réglages")
        f_pad = tk.Frame(main_frame, bg=self.bg_color)
        f_pad.pack(fill="x", pady=5)
        tk.Label(f_pad, text="Padding (Poignées) :", width=18, anchor="w", bg=self.bg_color).pack(side="left")
        tk.Spinbox(f_pad, from_=0.0, to=10.0, increment=0.1, textvariable=self.padding_var, width=6).pack(side="left")
        tk.Label(f_pad, text="sec (avant/après)", fg="gray", bg=self.bg_color).pack(side="left", padx=10)
        
        tk.Label(main_frame, text="ℹ️ Une coupe sera créée à chaque changement de nom dans la colonne Selection.", 
                 fg="#7f8c8d", bg=self.bg_color, font=("Arial", 9, "italic")).pack(pady=5)

        # 3. Action
        self.btn_run = tk.Button(main_frame, text="LANCER LE DÉCOUPAGE", bg="#27ae60", fg="white", 
                        font=("Arial", 12, "bold"), height=2, command=self.start_thread)
        self.btn_run.pack(fill="x", pady=20)

        # 4. Logs
        self.log_area = scrolledtext.ScrolledText(main_frame, height=10, state='disabled', font=("Consolas", 9))
        self.log_area.pack(fill="both", expand=True)

    def _create_section(self, parent, title):
        tk.Label(parent, text=title, font=("Arial", 11, "bold"), fg="#2c3e50", bg=self.bg_color, anchor="w").pack(fill="x", pady=(5, 2))

    def _create_file_input(self, parent, label, var, types):
        f = tk.Frame(parent, bg="white", borderwidth=1, relief="solid")
        f.pack(fill="x", pady=3)
        tk.Label(f, text=label, width=12, anchor="e", bg="#ecf0f1").pack(side="left", fill="y")
        tk.Entry(f, textvariable=var, relief="flat").pack(side="left", fill="x", expand=True, padx=5)
        tk.Button(f, text="📂", command=lambda: self._browse(var, types), relief="flat", bg="#bdc3c7", width=3).pack(side="right")

    def _browse(self, var, types):
        f = filedialog.askopenfilename(filetypes=[("Fichier", types)])
        if f: var.set(f)

    def log(self, msg):
        self.log_area.config(state='normal')
        self.log_area.insert(tk.END, msg + "\n")
        self.log_area.see(tk.END)
        self.log_area.config(state='disabled')

    def start_thread(self):
        if not self.video_path.get() or not self.csv_path.get():
            messagebox.showwarning("Info", "Sélectionnez les fichiers d'abord.")
            return
        threading.Thread(target=self.run_process, daemon=True).start()

    def run_process(self):
        self.btn_run.config(state='disabled', text="Traitement...", bg="#7f8c8d")
        self.log_area.config(state='normal')
        self.log_area.delete(1.0, tk.END)
        self.log_area.config(state='disabled')
        
        try:
            video = self.video_path.get()
            csv = self.csv_path.get()
            padding = self.padding_var.get()

            self.log("🚀 Lecture du CSV (Mode Tags)...")
            
            try:
                df = pd.read_csv(csv, sep=';', encoding='utf-8-sig')
                if len(df.columns) < 2: df = pd.read_csv(csv, sep=None, engine='python', encoding='utf-8-sig')
            except:
                raise ValueError("Impossible de lire le CSV.")

            df.columns = df.columns.str.strip()
            col_sel = next((c for c in df.columns if "sel" in c.lower()), None)
            col_start = next((c for c in df.columns if "start" in c.lower()), None)
            col_end = next((c for c in df.columns if "end" in c.lower()), None)

            if not all([col_sel, col_start, col_end]):
                raise ValueError("Colonnes Start/End/Selection introuvables.")

            # --- NOUVELLE LOGIQUE PAR TAG ---
            blocks = AutoCutLogic.extract_blocks_by_tag(df, col_sel, col_start, col_end)
            
            self.log(f"✅ {len(blocks)} clips identifiés par changement de nom.")

            out_folder = os.path.join(os.path.dirname(video), "Rushes_AutoCut_Tags")
            if not os.path.exists(out_folder): os.makedirs(out_folder)

            for i, (start, end, tag_name) in enumerate(blocks):
                # Padding appliqué
                final_start = max(0, start - padding)
                final_end = end + padding
                duration = final_end - final_start
                
                # Nommage intelligent : clip_001_PRES.mp4
                safe_tag = AutoCutLogic.sanitize_filename(tag_name)
                out_name = os.path.join(out_folder, f"clip_{i+1:03d}_{safe_tag}.mp4")
                
                self.log(f"✂️ [{tag_name}] : {final_start:.2f}s -> {final_end:.2f}s")
                
                cmd = [
                    "ffmpeg", "-ss", str(final_start), "-i", video, "-t", str(duration),
                    "-c", "copy", "-map", "0", "-y", "-avoid_negative_ts", "1", "-loglevel", "error", out_name
                ]
                
                startupinfo = None
                if os.name == 'nt':
                    startupinfo = subprocess.STARTUPINFO()
                    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                
                res = subprocess.run(cmd, capture_output=True, text=True, startupinfo=startupinfo)
                if res.returncode != 0: self.log(f"⚠️ Erreur FFmpeg : {res.stderr}")

            self.log("🎉 Terminé !")
            messagebox.showinfo("Succès", f"{len(blocks)} clips créés avec succès.")

        except Exception as e:
            self.log(f"❌ Erreur : {e}")
        finally:
            self.btn_run.config(state='normal', text="LANCER LE DÉCOUPAGE", bg="#27ae60")

if __name__ == "__main__":
    root = tk.Tk()
    AutoCutApp(root)
    root.mainloop()