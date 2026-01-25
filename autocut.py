import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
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

# --- PARAMÈTRES PAR DÉFAUT ---
DEFAULT_PADDING = 1.5  # Ajoute 1.5 sec avant et après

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
    def extract_blocks_by_tag(df, col_sel, col_start, col_end):
        """
        LOGIQUE "TAG-SENSITIVE" + "SMART MERGE" :
        Groupe les lignes tant que le texte dans 'Selection' est IDENTIQUE.
        Fusionne les blocs si le gap est <= 2 secondes.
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
                    # SMART MERGE : Si le gap est <= 2s, on fusionne
                    if (t_start - current_end) <= 2.0:
                        current_end = max(current_end, t_end)
                    else:
                        # Gap trop grand, on ferme le bloc précédent et on en ouvre un nouveau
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
        self.root.title("AutoCut v8 - Custom & Prefix")
        self.root.geometry("680x750") # Fenêtre un peu plus haute
        self.root.resizable(False, False)
        self.bg_color = "#f4f6f7"
        self.root.configure(bg=self.bg_color)
        
        # Variables
        self.video_path = tk.StringVar()
        self.csv_path = tk.StringVar()
        self.output_folder = tk.StringVar() # Nouvelle variable dossier
        self.prefix_var = tk.StringVar()    # Nouvelle variable préfixe
        self.ffmpeg_path_var = tk.StringVar(value="ffmpeg") # Chemin FFmpeg manuel
        self.padding_var = tk.DoubleVar(value=DEFAULT_PADDING)

        self._build_interface()

    def _build_interface(self):
        # Header
        header = tk.Frame(self.root, bg="#2980b9", height=80)
        header.pack(fill="x")
        tk.Label(header, text="AutoCut Pro : Complet", font=("Arial", 20, "bold"), fg="white", bg="#2980b9").pack(pady=20)

        main_frame = tk.Frame(self.root, bg=self.bg_color, padx=20, pady=10)
        main_frame.pack(fill="both", expand=True)

        # 1. SOURCES
        self._create_section(main_frame, "1. Fichiers Sources")
        self._create_file_input(main_frame, "Vidéo :", self.video_path, "*.mp4 *.mov *.mkv", is_folder=False)
        self._create_file_input(main_frame, "CSV Excel :", self.csv_path, "*.csv", is_folder=False)

        # 2. SORTIE ET NOMMAGE (NOUVEAU)
        self._create_section(main_frame, "2. Destination & Nommage")
        
        # Dossier de sortie
        self._create_file_input(main_frame, "Dossier Sortie :", self.output_folder, "", is_folder=True)
        tk.Label(main_frame, text="(Laisser vide pour créer un dossier à côté de la vidéo)", 
                 font=("Arial", 8, "italic"), bg=self.bg_color, fg="gray").pack(anchor="e", padx=5)

        # Préfixe
        f_pref = tk.Frame(main_frame, bg="white", borderwidth=1, relief="solid")
        f_pref.pack(fill="x", pady=5)
        tk.Label(f_pref, text="Préfixe (Nom) :", width=15, anchor="e", bg="#ecf0f1").pack(side="left", fill="y")
        tk.Entry(f_pref, textvariable=self.prefix_var, relief="flat", bg="white").pack(side="left", fill="x", expand=True, padx=5)
        tk.Label(f_pref, text="_clip_001_TAG.mp4", fg="gray", bg="white").pack(side="right", padx=10)

        # 3. RÉGLAGES
        self._create_section(main_frame, "3. Réglages Techniques")
        
        # FFmpeg manuel
        f_ffmpeg = tk.Frame(main_frame, bg=self.bg_color)
        f_ffmpeg.pack(fill="x", pady=2)
        tk.Button(f_ffmpeg, text="Chercher FFmpeg", command=self._browse_ffmpeg, bg="#e0e0e0").pack(side="left", padx=(0, 10))
        tk.Entry(f_ffmpeg, textvariable=self.ffmpeg_path_var, width=40).pack(side="left")

        f_pad = tk.Frame(main_frame, bg=self.bg_color)
        f_pad.pack(fill="x", pady=5)
        tk.Label(f_pad, text="Padding (Poignées) :", width=18, anchor="w", bg=self.bg_color, font=("Arial", 10, "bold")).pack(side="left")
        tk.Spinbox(f_pad, from_=0.0, to=10.0, increment=0.1, textvariable=self.padding_var, width=6).pack(side="left")
        tk.Label(f_pad, text="sec (avant/après)", fg="gray", bg=self.bg_color).pack(side="left", padx=10)

        # 4. ACTION
        self.btn_run = tk.Button(main_frame, text="LANCER LE DÉCOUPAGE", bg="#27ae60", fg="white", 
                        font=("Arial", 12, "bold"), height=2, command=self.start_thread)
        self.btn_run.pack(fill="x", pady=20)

        # LOGS
        self.log_area = scrolledtext.ScrolledText(main_frame, height=8, state='disabled', font=("Consolas", 9))
        self.log_area.pack(fill="both", expand=True)

    def _create_section(self, parent, title):
        tk.Label(parent, text=title, font=("Arial", 11, "bold"), fg="#2c3e50", bg=self.bg_color, anchor="w").pack(fill="x", pady=(15, 5))

    def _create_file_input(self, parent, label, var, types, is_folder=False):
        f = tk.Frame(parent, bg="white", borderwidth=1, relief="solid")
        f.pack(fill="x", pady=3)
        tk.Label(f, text=label, width=15, anchor="e", bg="#ecf0f1").pack(side="left", fill="y")
        tk.Entry(f, textvariable=var, relief="flat").pack(side="left", fill="x", expand=True, padx=5)
        
        cmd = lambda: self._browse_folder(var) if is_folder else self._browse_file(var, types)
        icon = "📁" if is_folder else "📄"
        
        tk.Button(f, text=icon, command=cmd, relief="flat", bg="#bdc3c7", width=4).pack(side="right")

    def _browse_file(self, var, types):
        f = filedialog.askopenfilename(filetypes=[("Fichier", types)])
        if f: var.set(f)

    def _browse_folder(self, var):
        d = filedialog.askdirectory()
        if d: var.set(d)

    def _browse_ffmpeg(self):
        f = filedialog.askopenfilename(filetypes=[("Exécutable", "*.exe"), ("Tous", "*.*")])
        if f: self.ffmpeg_path_var.set(f)

    def log(self, msg):
        self.log_area.config(state='normal')
        self.log_area.insert(tk.END, msg + "\n")
        self.log_area.see(tk.END)
        self.log_area.config(state='disabled')

    def start_thread(self):
        if not self.video_path.get() or not self.csv_path.get():
            messagebox.showwarning("Info", "Sélectionnez au moins la vidéo et le CSV.")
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

            # LECTURE CSV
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

            # TRAITEMENT
            blocks = AutoCutLogic.extract_blocks_by_tag(df, col_sel, col_start, col_end)
            self.log(f"✅ {len(blocks)} clips identifiés (Smart Merge activé).")
            
            report_data = [] # Pour le rapport

            for i, (start, end, tag_name) in enumerate(blocks):
                final_start = max(0, start - padding)
                final_end = end + padding
                duration = final_end - final_start
                
                # Construction du nom de fichier : PREFIX_clip_001_TAG.mp4
                safe_tag = AutoCutLogic.sanitize_filename(tag_name)
                filename = f"{prefix_str}clip_{i+1:03d}_{safe_tag}.mp4"
                out_path = os.path.join(out_folder, filename)
                
                self.log(f"✂️ {filename} ({final_start:.2f}s -> {final_end:.2f}s)")
                
                # Exécutable FFmpeg choisi
                ffmpeg_exe = self.ffmpeg_path_var.get()
                
                cmd = [
                    ffmpeg_exe, "-ss", str(final_start), "-i", video, "-t", str(duration),
                    "-c", "copy", "-map", "0", "-y", "-avoid_negative_ts", "1", "-loglevel", "error", out_path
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
                    # On collecte : nom fichier, tag, TC in org, TC out org, durée
                    block_info = {
                        "file": filename,
                        "tag": tag_name,
                        "start_org": start,
                        "end_org": end,
                        "duration": duration
                    }
                    report_data.append(block_info)

            # GÉNÉRATION RAPPORT PDF (PAYSAGE)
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
                    
                    # Largeurs des colonnes (Total ~277mm pour A4 Paysage)
                    col_file = 120
                    col_tag = 50
                    col_dur = 35
                    col_tc = 70
                    
                    pdf.set_font("Arial", 'B', 10)
                    # En-têtes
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
                        
                        # Tronquer le nom de fichier si trop long pour éviter de casser la mise en page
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
                self.log("⚠️ FPDF non installé, pas de rapport PDF (pip install fpdf).")

            # GÉNÉRATION RAPPORT EXCEL
            try:
                # Préparation des données formatées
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
                 self.log(f"⚠️ Erreur Excel : {e_xlsx}")

            self.log("🎉 Terminé !")
            messagebox.showinfo("Succès", f"{len(blocks)} clips exportés dans :\n{out_folder}")

        except Exception as e:
            self.log(f"❌ Erreur : {e}")
        finally:
            self.btn_run.config(state='normal', text="LANCER LE DÉCOUPAGE", bg="#27ae60")

if __name__ == "__main__":
    root = tk.Tk()
    AutoCutApp(root)
    root.mainloop()