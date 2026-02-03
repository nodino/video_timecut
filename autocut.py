import customtkinter as ctk
from tkinter import filedialog, messagebox
import pandas as pd
import subprocess
import os
import threading
import sys
import re
import datetime
try:
    from fpdf import FPDF
except ImportError:
    FPDF = None

# --- CONFIGURATION (CustomTkinter) ---
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

# --- PARAMÈTRES PAR DÉFAUT ---
DEFAULT_PADDING = 1.5

class AutoCutLogic:
    """Gère toute la logique métier"""
    
    @staticmethod
    def seconds_to_timecode(seconds):
        """Convertit des secondes en HH:MM:SS,mmm"""
        if seconds < 0: return "00:00:00,000"
        hours = int(seconds // 3600)
        remainder = seconds % 3600
        minutes = int(remainder // 60)
        secs = remainder % 60
        return f"{hours:02d}:{minutes:02d}:{secs:06.3f}".replace('.', ',')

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
        """Nettoie le texte pour qu'il soit un nom de fichier valide"""
        if not name: return ""
        # Garde seulement lettres, chiffres, tirets et underscores
        return re.sub(r'[^a-zA-Z0-9_\-]', '_', str(name))

    @staticmethod
    def extract_blocks_by_tag(df, col_sel, col_start, col_end, smart_merge=True, ignore_gap=False):
        """
        LOGIQUE "TAG-SENSITIVE" + "SMART MERGE" (Optionnel) :
        Groupe les lignes tant que le texte dans 'Selection' est IDENTIQUE.
        Fusionne les blocs si le gap est <= 2 secondes (si smart_merge=True).
        """
        blocks = []
        current_tag = None
        current_start = None
        current_end = None
        
        for index, row in df.iterrows():
            val = row[col_sel]
            has_content = pd.notna(val) and str(val).strip() != ""
            
            if has_content:
                tag = str(val).strip()
                t_start = AutoCutLogic.timecode_to_seconds(row[col_start])
                t_end = AutoCutLogic.timecode_to_seconds(row[col_end])
                
                if t_start < 0 or t_end < 0: continue

                if current_tag is None:
                    current_tag = tag
                    current_start = t_start
                    current_end = t_end
                elif tag == current_tag:
                    # SMART MERGE : Si le gap est <= 2s OU ignore_gap=True, on fusionne
                    if smart_merge and (ignore_gap or (t_start - current_end) <= 2.0):
                        current_end = max(current_end, t_end)
                    else:
                        # Gap trop grand ou Smart Merge OFF, on ferme et on ouvre un nouveau
                        blocks.append((current_start, current_end, current_tag))
                        current_start = t_start
                        current_end = t_end
                else:
                    blocks.append((current_start, current_end, current_tag))
                    current_tag = tag
                    current_start = t_start
                    current_end = t_end
            else:
                if current_tag is not None:
                    blocks.append((current_start, current_end, current_tag))
                    current_tag = None
                    current_start = None
                    current_end = None
        
        if current_tag is not None:
            blocks.append((current_start, current_end, current_tag))
            
        return blocks

class AutoCutApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AutoCut v9 - CustomTkinter Edition")
        self.root.geometry("700x850")
        self.root.resizable(True, True)
        
        # Variables
        self.video_path = ctk.StringVar()
        self.csv_path = ctk.StringVar()
        self.output_folder = ctk.StringVar()
        self.prefix_var = ctk.StringVar()
        self.ffmpeg_path_var = ctk.StringVar(value="ffmpeg")
        self.padding_var = ctk.DoubleVar(value=DEFAULT_PADDING)
        self.ignore_gap_var = ctk.BooleanVar(value=True) # Checkbox par défaut cochée

        self._build_interface()

    def _build_interface(self):
        # FRAME PRINCIPALE
        main_frame = ctk.CTkFrame(self.root, corner_radius=0)
        main_frame.pack(fill="both", expand=True)

        # HEADER
        header_frame = ctk.CTkFrame(main_frame, fg_color="#1f6aa5", corner_radius=0, height=80)
        header_frame.pack(fill="x")
        ctk.CTkLabel(header_frame, text="AutoCut Pro", font=("Roboto", 24, "bold"), text_color="white").pack(side="left", padx=20)
        
        # Bouton Documentation (Header)
        ctk.CTkButton(header_frame, text="📘 Aide", width=80, fg_color="transparent", border_width=1, border_color="white", 
                      text_color="white", command=self._open_docs).pack(side="right", padx=20)

        # CONTAINER PAD
        params_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        params_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # 1. SOURCES
        self._create_section_label(params_frame, "1. Fichiers Sources")
        self._create_file_input(params_frame, "Vidéo :", self.video_path, "*.mp4 *.mov *.mkv", is_folder=False)
        self._create_file_input(params_frame, "CSV Excel :", self.csv_path, "*.csv", is_folder=False)

        # 2. SORTIE ET NOMMAGE
        self._create_section_label(params_frame, "2. Destination & Nommage")
        self._create_file_input(params_frame, "Dossier Sortie :", self.output_folder, "", is_folder=True)
        ctk.CTkLabel(params_frame, text="(Laisser vide pour auto)", font=("Arial", 10, "italic"), text_color="gray").pack(anchor="e", padx=5)

        # Prefix row
        f_pref = ctk.CTkFrame(params_frame, fg_color="transparent")
        f_pref.pack(fill="x", pady=5)
        ctk.CTkLabel(f_pref, text="Préfixe (Nom) :", width=100, anchor="w").pack(side="left")
        ctk.CTkEntry(f_pref, textvariable=self.prefix_var, width=200).pack(side="left", fill="x", expand=True, padx=5)
        ctk.CTkLabel(f_pref, text="_clip_001_TAG.mp4", text_color="gray").pack(side="right", padx=10)

        # 3. RÉGLAGES
        self._create_section_label(params_frame, "3. Réglages Techniques")

        # FFmpeg
        f_ffmpeg = ctk.CTkFrame(params_frame, fg_color="transparent")
        f_ffmpeg.pack(fill="x", pady=5)
        ctk.CTkButton(f_ffmpeg, text="🔍 Chercher FFmpeg", command=self._browse_ffmpeg, width=120, fg_color="#555").pack(side="left", padx=(0, 10))
        ctk.CTkEntry(f_ffmpeg, textvariable=self.ffmpeg_path_var).pack(side="left", fill="x", expand=True)

        # Smart Merge & Padding
        f_opts = ctk.CTkFrame(params_frame, fg_color="transparent")
        f_opts.pack(fill="x", pady=10)
        
        # Padding (Spinbox like - Using Entry for simplicity in CTk or simple layout)
        # CustomTkinter doesn't have a Spinbox (v5), so we use a styled Entry + Label
        ctk.CTkLabel(f_opts, text="Padding:", width=60, anchor="e").pack(side="left", padx=(20, 5))
        # Note: Spinbox is tricky in pure CTk, defaulting to simple entry but Float is handled via DoubleVar
        # To make it robust, we could add +/- buttons, but let's stick to Entry for now as directed "CTkEntry".
        ctk.CTkEntry(f_opts, textvariable=self.padding_var, width=60).pack(side="left")
        ctk.CTkLabel(f_opts, text="sec", text_color="gray").pack(side="left", padx=5)

        # Force Merge Checkbox
        ctk.CTkCheckBox(f_opts, text="Fusionner tout (Même Tag)", variable=self.ignore_gap_var).pack(side="right", padx=10)

        # 4. ACTION
        self.btn_run = ctk.CTkButton(params_frame, text="LANCER LE DÉCOUPAGE", fg_color="#27ae60", hover_color="#2ecc71", 
                                     font=("Arial", 14, "bold"), height=50, command=self.start_thread, corner_radius=8)
        self.btn_run.pack(fill="x", pady=30)

        # PROGRESS BAR
        self.progress_bar = ctk.CTkProgressBar(params_frame)
        self.progress_bar.set(0)
        self.progress_bar.pack(fill="x", pady=(0, 10))

        # LOGS
        self.log_area = ctk.CTkTextbox(params_frame, height=150, font=("Consolas", 12))
        self.log_area.pack(fill="both", expand=True)
        self.log_area.configure(state="disabled")

    def _create_section_label(self, parent, text):
        ctk.CTkLabel(parent, text=text, font=("Arial", 14, "bold"), anchor="w", text_color="#3498db").pack(fill="x", pady=(15, 5))

    def _create_file_input(self, parent, label, var, types, is_folder=False):
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.pack(fill="x", pady=5)
        ctk.CTkLabel(f, text=label, width=100, anchor="w").pack(side="left")
        ctk.CTkEntry(f, textvariable=var).pack(side="left", fill="x", expand=True, padx=5)
        
        cmd = lambda: self._browse_folder(var) if is_folder else self._browse_file(var, types)
        icon = "📁" if is_folder else "📄"
        
        # Petit bouton carré
        ctk.CTkButton(f, text=icon, command=cmd, width=40, height=28, fg_color="#555").pack(side="right")

    def _browse_file(self, var, types):
        f = filedialog.askopenfilename(filetypes=[("Fichier", types)])
        if f: var.set(f)

    def _browse_folder(self, var):
        d = filedialog.askdirectory()
        if d: var.set(d)

    def _browse_ffmpeg(self):
        f = filedialog.askopenfilename(filetypes=[("Exécutable", "*.exe"), ("Tous", "*.*")])
        if f: self.ffmpeg_path_var.set(f)

    def _open_docs(self):
        """Ouvre le manuel utilisateur dans une fenêtre interne"""
        try:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            doc_path = os.path.join(base_dir, "docs", "AUTOCUT_USER_MANUAL.md")
            
            if not os.path.exists(doc_path):
                messagebox.showerror("Erreur", "Documentation introuvable.")
                return

            # Création fenêtre
            doc_window = ctk.CTkToplevel(self.root)
            doc_window.title("Aide - AutoCut")
            doc_window.geometry("800x600")
            
            # Zone de texte
            textbox = ctk.CTkTextbox(doc_window, font=("Consolas", 12))
            textbox.pack(fill="both", expand=True, padx=10, pady=10)
            
            # Lecture et insertion
            with open(doc_path, "r", encoding="utf-8") as f:
                content = f.read()
                
            textbox.insert("0.0", content)
            textbox.configure(state="disabled") # Lecture seule
            
            # Focus
            doc_window.focus()
            
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible d'ouvrir la doc : {e}")

    def log(self, msg):
        self.log_area.configure(state="normal")
        self.log_area.insert("end", msg + "\n")
        self.log_area.see("end")
        self.log_area.configure(state="disabled")

    def start_thread(self):
        if not self.video_path.get() or not self.csv_path.get():
            messagebox.showwarning("Info", "Sélectionnez au moins la vidéo et le CSV.")
            return
        threading.Thread(target=self.run_process, daemon=True).start()

    def run_process(self):
        self.btn_run.configure(state="disabled", text="Traitement en cours...", fg_color="#7f8c8d")
        self.progress_bar.set(0)
        self.log_area.configure(state="normal")
        self.log_area.delete("1.0", "end")
        self.log_area.configure(state="disabled")
        
        try:
            video = self.video_path.get()
            csv = self.csv_path.get()
            padding = self.padding_var.get()
            ignore_gap = self.ignore_gap_var.get()
            
            # Gestion du dossier de sortie
            custom_out = self.output_folder.get().strip()
            if custom_out:
                out_folder = custom_out
            else:
                out_folder = os.path.join(os.path.dirname(video), "Rushes_AutoCut_Exports")
            
            if not os.path.exists(out_folder):
                os.makedirs(out_folder)

            # Gestion du préfixe
            raw_prefix = self.prefix_var.get().strip()
            safe_prefix = AutoCutLogic.sanitize_filename(raw_prefix)
            # Ajoute un underscore si un préfixe existe
            prefix_str = f"{safe_prefix}_" if safe_prefix else ""

            self.log(f"🚀 Dossier cible : {out_folder}")
            self.log(f"🏷️ Préfixe : {safe_prefix if safe_prefix else '(Aucun)'}")
            self.log(f"🔗 Smart Auto-Merge : {'FORCÉ (Gap illimité)' if ignore_gap else 'ACTIVÉ (Max 2s)'}")

            # LECTURE CSV
            if not os.path.exists(csv):
                raise FileNotFoundError(f"Le fichier CSV est introuvable : {csv}")

            # Stratégie de lecture multi-encodage (pour gérer Excel FR/ANSI)
            encodings_to_try = ['utf-8-sig', 'cp1252', 'latin-1']
            df = None
            last_err = None

            for enc in encodings_to_try:
                try:
                    # On essaie d'abord avec point-virgule
                    df = pd.read_csv(csv, sep=';', encoding=enc)
                    if len(df.columns) < 2: 
                        df = pd.read_csv(csv, sep=None, engine='python', encoding=enc)
                    break # Succès !
                except UnicodeDecodeError:
                    continue # On tente l'encodage suivant
                except Exception as e:
                    last_err = e
                    break 

            if df is None:
                err_msg = f"Erreur de lecture : {last_err}" if last_err else "Encodage non supporté (testés: UTF8, CP1252, Latin1)"
                raise ValueError(f"Erreur technique lors de la lecture du CSV : {err_msg}")

            df.columns = df.columns.str.strip()
            col_sel = next((c for c in df.columns if "sel" in c.lower()), None)
            col_start = next((c for c in df.columns if "start" in c.lower()), None)
            col_end = next((c for c in df.columns if "end" in c.lower()), None)

            if not all([col_sel, col_start, col_end]):
                raise ValueError(f"Colonnes Start/End/Selection introuvables. Colonnes détectées : {list(df.columns)}")

            # TRAITEMENT
            blocks = AutoCutLogic.extract_blocks_by_tag(df, col_sel, col_start, col_end, smart_merge=True, ignore_gap=ignore_gap)
            self.log(f"✅ {len(blocks)} clips identifiés.")
            
            report_data = [] # Pour le rapport
            
            total_blocks = len(blocks)

            for i, (start, end, tag_name) in enumerate(blocks):
                final_start = max(0, start - padding)
                final_end = end + padding
                duration = final_end - final_start
                
                # Mise à jour barre de progression
                if total_blocks > 0:
                    prog = (i + 1) / total_blocks
                    self.progress_bar.set(prog)

                # Construction du nom de fichier : PREFIX_clip_001_TAG.mp4
                safe_tag = AutoCutLogic.sanitize_filename(tag_name)
                filename = f"{prefix_str}clip_{i+1:03d}_{safe_tag}.mp4"
                out_path = os.path.join(out_folder, filename)
                
                self.log(f"✂️ {filename} ({final_start:.2f}s -> {final_end:.2f}s)")
                
                # Exécutable FFmpeg choisi
                ffmpeg_exe = self.ffmpeg_path_var.get()
                
                # Fallback basics si vide
                if not ffmpeg_exe.strip(): ffmpeg_exe = "ffmpeg"

                cmd = [
                    ffmpeg_exe, "-ss", str(final_start), "-i", video, "-t", str(duration),
                    "-c", "copy", "-map", "0:v", "-map", "0:a?", "-y", "-avoid_negative_ts", "1", "-loglevel", "error", out_path
                ]
                
                startupinfo = None
                if os.name == 'nt':
                    startupinfo = subprocess.STARTUPINFO()
                    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                
                res = subprocess.run(cmd, capture_output=True, text=True, startupinfo=startupinfo)
                if res.returncode != 0: 
                    self.log(f"⚠️ Erreur FFmpeg : {res.stderr}")
                else:
                    # Succès : on enregistre pour le rapport
                    block_info = {
                        "file": filename,
                        "tag": tag_name,
                        "start_org": start,
                        "end_org": end,
                        "duration": duration
                    }
                    report_data.append(block_info)

            # --- GÉNÉRATION RAPPORTS (PDF & Excel) ---
            
            # 1. Excel
            try:
                excel_data = []
                for info in report_data:
                     excel_data.append({
                        "Fichier": info['file'],
                        "Tag": info['tag'],
                        "Durée": AutoCutLogic.seconds_to_timecode(info['duration']),
                        "Début Original": AutoCutLogic.seconds_to_timecode(info['start_org']),
                        "Fin Original": AutoCutLogic.seconds_to_timecode(info['end_org'])
                     })
                
                df_report = pd.DataFrame(excel_data)
                report_path_xlsx = os.path.join(out_folder, "rapport_derushage.xlsx")
                df_report.to_excel(report_path_xlsx, index=False)
                self.log(f"📊 Rapport Excel généré : {report_path_xlsx}")
            except Exception as e_xlsx:
                # On ne bloque pas si excel échoue
                self.log(f"⚠️ Erreur Excel : {e_xlsx}")

            # 2. PDF (Paysage)
            if FPDF:
                try:
                    pdf = FPDF(orientation='L', unit='mm', format='A4')
                    pdf.add_page()
                    pdf.set_font("Arial", size=12)
                    
                    pdf.set_font("Arial", 'B', 16)
                    pdf.cell(275, 10, txt="Rapport de Dérushage AutoCut", ln=1, align='C')
                    
                    pdf.set_font("Arial", size=10)
                    date_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    pdf.cell(275, 10, txt=f"Généré le : {date_str}", ln=1, align='C')
                    pdf.ln(10)
                    
                    # Colonnes
                    col_file = 120
                    col_tag = 50
                    col_dur = 35
                    col_tc = 70
                    
                    pdf.set_font("Arial", 'B', 10)
                    pdf.cell(col_file, 8, "Fichier", 1)
                    pdf.cell(col_tag, 8, "Tag", 1)
                    pdf.cell(col_dur, 8, "Durée", 1)
                    pdf.cell(col_tc, 8, "TC Original", 1)
                    pdf.ln()
                    
                    pdf.set_font("Arial", size=10)
                    for info in report_data:
                        start_str = AutoCutLogic.seconds_to_timecode(info['start_org'])
                        end_str = AutoCutLogic.seconds_to_timecode(info['end_org'])
                        dur_str = AutoCutLogic.seconds_to_timecode(info['duration'])
                        
                        filename_display = (info['file'][:55] + '...') if len(info['file']) > 58 else info['file']
                        
                        pdf.cell(col_file, 8, filename_display, 1)
                        pdf.cell(col_tag, 8, info['tag'], 1)
                        pdf.cell(col_dur, 8, dur_str, 1)
                        pdf.cell(col_tc, 8, f"{start_str} > {end_str}", 1)
                        pdf.ln()

                    report_path_pdf = os.path.join(out_folder, "rapport_derushage.pdf")
                    pdf.output(report_path_pdf)
                    self.log(f"📄 Rapport PDF généré : {report_path_pdf}")
                except Exception as e_pdf:
                    self.log(f"⚠️ Erreur PDF : {e_pdf}")
            else:
                self.log("⚠️ FPDF non installé.")

            self.log("🎉 Terminé !")
            messagebox.showinfo("Succès", f"{len(blocks)} clips exportés dans :\n{out_folder}")

        except Exception as e:
            self.log(f"❌ Erreur : {e}")
        finally:
            self.btn_run.configure(state="normal", text="LANCER LE DÉCOUPAGE", fg_color="#27ae60")
            self.progress_bar.set(0)

if __name__ == "__main__":
    app = ctk.CTk()
    AutoCutApp(app)
    app.mainloop()