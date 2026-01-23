DOCUMENT DE SPÉCIFICATION : PROJET "AUTOCUT"1. Cahier des Charges Fonctionnel et Technique (CdCF)1.1. Contexte et ObjectifsL'application "AutoCut" est un outil de bureau (Desktop App) destiné à automatiser le dérushage vidéo. Elle permet de générer des clips vidéo à partir d'un fichier maître et d'un fichier de sous-titres (CSV) annoté par un tiers. L'objectif est de supprimer la tâche fastidieuse de recherche des timecodes dans le logiciel de montage.1.2. Spécifications FonctionnellesA. Entrées (Inputs)L'utilisateur fournit via une Interface Graphique (GUI) :Fichier Vidéo Source : Le rush original (ex: Interview longue).Fichier CSV de Données : Export issu de Subtitle Edit, contenant a minima les colonnes Start, End, Text, et une colonne ajoutée manuellement Selection.Paramètres :Padding (Poignées) : Temps en secondes ajouté avant et après chaque coupe (ex: 1.5s).Tolérance de Fusion (Gap Tolerance) : Seuil (ex: 2.0s) définissant l'écart maximum autorisé entre deux segments pour les considérer comme une seule séquence.B. Moteur de Traitement (Logique "Smart Cut")Le logiciel doit exécuter l'algorithme suivant :Parsing : Lire le CSV et filtrer uniquement les lignes où la colonne Selection n'est pas vide.Fusion d'Intervalles (Sequence Merging) :Analyser les lignes sélectionnées chronologiquement.Règle : Si (Début_B - Fin_A) < Tolérance, alors A et B sont fusionnés en un seul segment [Début_A -> Fin_B].Ceci permet d'éviter de générer 50 petits fichiers pour une phrase longue, et produit à la place un seul bloc cohérent.Calcul des Coupes :Appliquer le Padding aux segments fusionnés.Sécurité : Début = max(0, Calculé) pour éviter les temps négatifs.C. Sorties (Outputs)Création automatique d'un sous-dossier Rushes_Sequences.Génération des fichiers vidéo (ex: sequence_001.mp4).Qualité : Strictement identique à la source (Bitrate, Codec, Framerate).1.3. Spécifications TechniquesLangage : Python 3.xInterface : Tkinter + Threading (pour ne pas geler l'interface pendant l'export).Librairies :Pandas : Pour la manipulation robuste du CSV et la détection automatique du séparateur.Subprocess : Pour piloter FFmpeg.Moteur Vidéo : FFmpeg en mode Stream Copy.Commande impérative : ffmpeg -i source.mp4 -ss [start] -t [duration] -c copy -map 0 ...Contrainte : Pas de ré-encodage (Lossless).2. Annexe : Guide Opérationnel pour le CollaborateurVoici la note à transmettre à toute personne chargée de sélectionner les passages.📋 PROTOCOLE DE DÉRUSHAGE (Pour "AutoCut")Afin que le logiciel puisse découper automatiquement l'interview, merci de suivre cette procédure stricte pour l'annotation.1. L'Export depuis Subtitle EditSi vous générez vous-même le fichier, utilisez ces réglages d'export :Format : Text > Comma separated values (*.csv).Timecode format : HH:MM:SS,zzz (Ex: 00:01:23,500).Colonnes : Assurez-vous d'avoir Start time, End time, Text.2. La Règle de Sélection dans ExcelOuvrez le CSV dans Excel. Ajoutez une colonne nommée Selection (sans accent) à droite du texte.Comment annoter :Pour garder un passage : Mettez un caractère (ex: x, ok, v, ou un commentaire) dans la colonne Selection.Continuité : Si une personne parle sur plusieurs lignes de sous-titres, mettez un x sur CHAQUE ligne. Ne sélectionnez pas seulement la première et la dernière.3. La Fusion Automatique (Bon à savoir)Le logiciel est configuré pour "boucher les trous".Si vous sélectionnez deux phrases séparées par une petite hésitation (moins de 2 secondes), le logiciel créera un seul fichier vidéo continu.Inutile de chercher à être précis à l'image près : le logiciel ajoute automatiquement des poignées (marges) au début et à la fin.⚠️ Les InterditsNe touchez jamais aux colonnes de Timecode (Start / End).Ne changez pas l'ordre des lignes (triage).Enregistrez toujours votre fichier final au format CSV (Séparateur point-virgule ou virgule).Exemple de fichier valide :Start timeEnd timeTextSelection00:04:10,00000:04:12,000Alors, le projet a débuté...x00:04:12,00000:04:15,000...en 2023 exactement.x00:04:15,00000:04:20,000(silence, il boit son eau)00:04:20,00000:04:25,000C'était un gros défi.intro

Voici le Code Final Complet et Optimisé (AutoCut v3).

Il intègre tout ce que nous avons défini :

Interface Graphique (GUI) simple et propre.

Mode "Lossless" (Copie sans ré-encodage).

Algorithme de Fusion (Smart Merge) pour éviter les micro-coupures.

Gestion du Padding (Poignées).

Robustesse (Accepte les CSV avec virgules ou point-virgules, gère les accents).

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
        """Convertit HH:MM:SS,ms ou HH:MM:SS.ms en float secondes"""
        try:
            tc_str = str(tc_str).replace(',', '.').strip()
            parts = tc_str.split(':')
            h = int(parts[0])
            m = int(parts[1])
            s = float(parts[2])
            return h * 3600 + m * 60 + s
        except Exception:
            return -1.0

    @staticmethod
    def merge_intervals(df, col_start, col_end, gap_tolerance):
        """Fusionne les segments proches pour créer des séquences fluides"""
        intervals = []
        # Extraction des temps bruts
        for _, row in df.iterrows():
            s = AutoCutLogic.timecode_to_seconds(row[col_start])
            e = AutoCutLogic.timecode_to_seconds(row[col_end])
            if s >= 0 and e > s:
                intervals.append((s, e))
        
        if not intervals:
            return []

        # Tri chronologique
        intervals.sort(key=lambda x: x[0])

        merged = []
        curr_start, curr_end = intervals[0]

        for next_start, next_end in intervals[1:]:
            # Si le début du prochain est <= fin du courant + tolérance
            if next_start <= curr_end + gap_tolerance:
                curr_end = max(curr_end, next_end) # On étend la fin
            else:
                merged.append((curr_start, curr_end))
                curr_start, curr_end = next_start, next_end
        
        merged.append((curr_start, curr_end))
        return merged

class AutoCutApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AutoCut Pro - Dérushage Automatique")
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
        tk.Label(self.root, text="AutoCut : Dérushage Lossless", font=("Segoe UI", 16, "bold"), bg=self.bg_color).pack(pady=15)

        # Section 1 : Fichiers
        frame_files = tk.LabelFrame(self.root, text="Sources", font=("Segoe UI", 10, "bold"), bg=self.bg_color, padx=10, pady=10)
        frame_files.pack(fill="x", padx=20, pady=5)
        
        self._create_file_input(frame_files, "Vidéo Source :", self.video_path, "*.mp4 *.mov *.mkv *.mxf")
        self._create_file_input(frame_files, "CSV (Subtitle Edit) :", self.csv_path, "*.csv")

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
            # Lecture robuste (détection auto du séparateur)
            df = pd.read_csv(csv, sep=None, engine='python', encoding='utf-8-sig')
            
            # Nettoyage des noms de colonnes (retirer espaces)
            df.columns = df.columns.str.strip()
            
            # Identification des colonnes
            col_sel = next((c for c in df.columns if "selection" in c.lower() or "sélection" in c.lower()), None)
            col_start = next((c for c in df.columns if "start" in c.lower()), None)
            col_end = next((c for c in df.columns if "end" in c.lower()), None)

            if not all([col_sel, col_start, col_end]):
                raise ValueError(f"Colonnes introuvables.\nRequis: 'Start', 'End', 'Selection'.\nTrouvé: {list(df.columns)}")

            # Filtrage
            raw_clips = df[df[col_sel].notna()]
            if raw_clips.empty:
                raise ValueError("Aucune ligne n'est sélectionnée dans la colonne 'Selection'.")

            self.log(f"✅ {len(raw_clips)} lignes sélectionnées. Analyse pour fusion...")
            
            # FUSION
            sequences = AutoCutLogic.merge_intervals(raw_clips, col_start, col_end, gap)
            self.log(f"🎬 Résultat après fusion : {len(sequences)} séquences à exporter.")
            
            # Préparation Dossier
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
                
                # Exécution sans fenêtre console (creationflags pour Windows)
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
            self.log(f"⛔ ERREUR CRITIQUE : {str(e)}")
            messagebox.showerror("Erreur", str(e))
        
        finally:
            self.btn_run.config(state='normal', text="LANCER LE DÉCOUPAGE")

if __name__ == "__main__":
    root = tk.Tk()
    app = AutoCutApp(root)
    root.mainloop()