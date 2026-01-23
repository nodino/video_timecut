import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import pandas as pd
import subprocess
import os
import threading
import sys

# --- PARAMÈTRES PAR DÉFAUT ---
DEFAULT_GAP_TOLERANCE = 2.0  # Fusionne les clips si l'écart est < 2 sec
DEFAULT_PADDING = 1.5        # Ajoute 1.5 sec avant et après

class AutoCutLogic:
    """Gère toute la logique métier (Parsing, Calculs, FFmpeg)"""
    
    @staticmethod
    def timecode_to_seconds(tc_str):
        """
        Convertit les timecodes en secondes.
        Gère deux formats :
        1. HH:MM:SS,ms (Format standard Subtitle Edit)
        2. MM:SS,ms    (Format tronqué par Excel)
        """
        try:
            # Nettoyage : remplace virgule par point et enlève les espaces
            tc_str = str(tc_str).replace(',', '.').strip()
            parts = tc_str.split(':')
            
            if len(parts) == 3:
                # Format HH:MM:SS (ex: 00:01:12.500)
                h = int(parts[0])
                m = int(parts[1])
                s = float(parts[2])
                return h * 3600 + m * 60 + s
            
            elif len(parts) == 2:
                # Format MM:SS (ex: 01:12.5 issu d'Excel)
                # On suppose que ce sont des Minutes:Secondes
                h = 0
                m = int(parts[0])
                s = float(parts[1])
                return h * 3600 + m * 60 + s
            
            else:
                # Format inconnu
                return -1.0
                
        except Exception as e:
            # En cas d'erreur de conversion (ex: texte vide ou invalide)
            return -1.0

    @staticmethod
    def merge_intervals(df, col_start, col_end, gap_tolerance):
        """Fusionne les segments proches pour créer des séquences fluides"""
        intervals = []
        
        # Extraction des temps bruts
        for _, row in df.iterrows():
            s = AutoCutLogic.timecode_to_seconds(row[col_start])
            e = AutoCutLogic.timecode_to_seconds(row[col_end])
            
            # On ne garde que si la durée est positive et le temps valide
            if s >= 0 and e > s:
                intervals.append((s, e))
        
        if not intervals:
            return []

        # Tri chronologique (important si le CSV a été mélangé)
        intervals.sort(key=lambda x: x[0])

        # Algorithme de fusion
        merged = []
        curr_start, curr_end = intervals[0]

        for next_start, next_end in intervals[1:]:
            # Si le début du prochain est <= fin du courant + tolérance
            if next_start <= curr_end + gap_tolerance:
                curr_end = max(curr_end, next_end) # On étend la fin
            else:
                # Sinon on valide le clip courant et on passe au suivant
                merged.append((curr_start, curr_end))
                curr_start, curr_end = next_start, next_end
        
        # Ajouter le dernier clip
        merged.append((curr_start, curr_end))
        return merged

class AutoCutApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AutoCut Pro - Compatible Excel")
        self.root.geometry("650x650")
        self.root.resizable(False, False)
        
        # Style basique
        self.bg_color = "#f5f5f5"
        self.root.configure(bg=self.bg_color)
        
        # Variables
        self.video_path = tk.StringVar()
        self.csv_path = tk.StringVar()
        self.padding_var = tk.DoubleVar(value=DEFAULT_PADDING)
        self.gap_var = tk.DoubleVar(value=DEFAULT_GAP_TOLERANCE)

        self._setup_ui()

    def _setup_ui(self):
        # Titre
        tk.Label(self.root, text="AutoCut : Dérushage Automatique", font=("Segoe UI", 16, "bold"), bg=self.bg_color).pack(pady=15)

        # Section 1 : Fichiers
        frame_files = tk.LabelFrame(self.root, text="Sources", font=("Segoe UI", 10, "bold"), bg=self.bg_color, padx=10, pady=10)
        frame_files.pack(fill="x", padx=20, pady=5)
        
        self._create_file_input(frame_files, "Vidéo Source :", self.video_path, "*.mp4 *.mov *.mkv *.mxf")
        self._create_file_input(frame_files, "CSV Annoté :", self.csv_path, "*.csv")

        # Section 2 : Réglages
        frame_params = tk.LabelFrame(self.root, text="Paramètres de Montage", font=("Segoe UI", 10, "bold"), bg=self.bg_color, padx=10, pady=10)
        frame_params.pack(fill="x", padx=20, pady=10)

        # Padding
        f_pad = tk.Frame(frame_params, bg=self.bg_color)
        f_pad.pack(fill="x", pady=5)
        tk.Label(f_pad, text="Padding (Poignées en sec) :", width=25, anchor="w", bg=self.bg_color).pack(side="left")
        tk.Spinbox(f_pad, from_=0.0, to=10.0, increment=0.1, textvariable=self.padding_var, width=8).pack(side="left")
        tk.Label(f_pad, text="(Ajouté avant et après)", fg="gray", bg=self.bg_color).pack(side="left", padx=10)

        # Gap Tolerance
        f_gap = tk.Frame(frame_params, bg=self.bg_color)
        f_gap.pack(fill="x", pady=5)
        tk.Label(f_gap, text="Tolérance de Fusion (sec) :", width=25, anchor="w", bg=self.bg_color).pack(side="left")
        tk.Spinbox(f_gap, from_=0.0, to=30.0, increment=0.5, textvariable=self.gap_var, width=8).pack(side="left")
        tk.Label(f_gap, text="(Fusionne les trous < X sec)", fg="gray", bg=self.bg_color).pack(side="left", padx=10)

        # Bouton Action
        self.btn_run = tk.Button(self.root, text="LANCER LE DÉCOUPAGE", bg="#007ACC", fg="white", 
                                 font=("Segoe UI", 11, "bold"), height=2, command=self.start_thread)
        self.btn_run.pack(pady=15, fill="x", padx=40)

        # Console Logs
        tk.Label(self.root, text="Journal d'exécution :", bg=self.bg_color, anchor="w").pack(fill="x", padx=20)
        self.log_area = scrolledtext.ScrolledText(self.root, height=12, state='disabled', font=("Consolas", 9))
        self.log_area.pack(fill="both", expand=True, padx=20, pady=(0, 20))

    def _create_file_input(self, parent, label_text, var, file_types):
        f = tk.Frame(parent, bg=self.bg_color)
        f.pack(fill="x", pady=2)
        tk.Label(f, text=label_text, width=20, anchor="w", bg=self.bg_color).pack(side="left")
        tk.Entry(f, textvariable=var).pack(side="left", fill="x", expand=True, padx=5)
        tk.Button(f, text="...", width=3, command=lambda: self._browse(var, file_types)).pack(side="right")

    def _browse(self, var, types):
        path = filedialog.askopenfilename(filetypes=[("Fichiers", types)])
        if path: var.set(path)

    def log(self, msg):
        self.log_area.config(state='normal')
        self.log_area.insert(tk.END, msg + "\n")
        self.log_area.see(tk.END)
        self.log_area.config(state='disabled')

    def start_thread(self):
        if not self.video_path.get() or not self.csv_path.get():
            messagebox.showwarning("Erreur", "Veuillez sélectionner la vidéo et le CSV.")
            return
        
        self.btn_run.config(state='disabled', text="Traitement en cours...")
        self.log_area.config(state='normal')
        self.log_area.delete(1.0, tk.END)
        self.log_area.config(state='disabled')
        
        threading.Thread(target=self.run_process).start()

    def run_process(self):
        video = self.video_path.get()
        csv = self.csv_path.get()
        padding = self.padding_var.get()
        gap = self.gap_var.get()
        
        try:
            self.log("📂 Lecture du fichier CSV...")
            
            # --- LECTURE ROBUSTE DU CSV ---
            # 1. On essaie avec point-virgule (format attendu)
            try:
                df = pd.read_csv(csv, sep=';', encoding='utf-8-sig')
                # Si ça a échoué à séparer les colonnes (1 seule colonne détectée), on force une erreur
                if len(df.columns) < 2: raise ValueError("Separateur incorrect")
            except:
                # 2. Si échec, on laisse Python deviner (utile pour les virgules)
                self.log("ℹ️ Tentative de détection automatique du séparateur...")
                df = pd.read_csv(csv, sep=None, engine='python', encoding='utf-8-sig')

            # Nettoyage des noms de colonnes
            df.columns = df.columns.str.strip()
            
            # Recherche des colonnes
            col_sel = next((c for c in df.columns if "selection" in c.lower() or "sélection" in c.lower()), None)
            col_start = next((c for c in df.columns if "start" in c.lower()), None)
            col_end = next((c for c in df.columns if "end" in c.lower()), None)

            if not all([col_sel, col_start, col_end]):
                raise ValueError(f"Colonnes introuvables.\nRequis: 'Start', 'End', 'Selection'.\nTrouvé: {list(df.columns)}")

            # Filtrage des lignes (on garde tout ce qui n'est pas vide)
            raw_clips = df[df[col_sel].notna()]
            
            if raw_clips.empty:
                raise ValueError("Aucune ligne n'est sélectionnée dans la colonne 'Selection'.")

            self.log(f"✅ {len(raw_clips)} segments sélectionnés (Codes: {raw_clips[col_sel].unique()})")
            
            # FUSION
            sequences = AutoCutLogic.merge_intervals(raw_clips, col_start, col_end, gap)
            self.log(f"🎬 Fusion terminée : {len(sequences)} clips à exporter.")
            
            # Dossier de sortie
            out_folder = os.path.join(os.path.dirname(video), "Rushes_AutoCut")
            if not os.path.exists(out_folder):
                os.makedirs(out_folder)
            
            # EXPORT
            for i, (start, end) in enumerate(sequences):
                # Padding et Sécurité
                final_start = max(0, start - padding)
                final_end = end + padding
                duration = final_end - final_start
                
                out_name = os.path.join(out_folder, f"clip_{i+1:03d}.mp4")
                
                self.log(f"⏳ Export clip {i+1} : {final_start:.2f}s -> {final_end:.2f}s")
                
                # Commande FFmpeg COPY
                cmd = [
                    "ffmpeg", "-ss", str(final_start), 
                    "-i", video,
                    "-t", str(duration),
                    "-c", "copy", "-map", "0",
                    "-y", "-avoid_negative_ts", "1", "-loglevel", "error",
                    out_name
                ]
                
                # Gestion fenêtre cachée Windows
                startupinfo = None
                if os.name == 'nt':
                    startupinfo = subprocess.STARTUPINFO()
                    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

                res = subprocess.run(cmd, capture_output=True, text=True, startupinfo=startupinfo)
                
                if res.returncode != 0:
                    self.log(f"❌ Erreur FFmpeg : {res.stderr}")

            self.log("----------------------------------")
            self.log(f"🎉 TERMINÉ ! Dossier : {out_folder}")
            messagebox.showinfo("Succès", "Dérushage terminé avec succès !")

        except Exception as e:
            self.log(f"⛔ ERREUR : {str(e)}")
            messagebox.showerror("Erreur", str(e))
        
        finally:
            self.btn_run.config(state='normal', text="LANCER LE DÉCOUPAGE")

if __name__ == "__main__":
    root = tk.Tk()
    app = AutoCutApp(root)
    root.mainloop()