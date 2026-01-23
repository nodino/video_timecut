import re
import csv
import os
import sys

def convert_subtitles_to_csv(input_path):
    """
    Convertit un fichier de sous-titres brut en CSV pour video_timecut.
    Output: [nom_fichier]_formatted.csv
    
    Format CSV: id;start_time;end_time;text
    """
    
    # Déterminer le chemin de sortie
    dirname = os.path.dirname(input_path)
    basename = os.path.basename(input_path)
    name_without_ext = os.path.splitext(basename)[0]
    output_path = os.path.join(dirname, f"{name_without_ext}_formatted.csv")
    
    # Regex pour capturer les timecodes HH:MM:SS:FF
    timecode_pattern = re.compile(r'(\d{2}:\d{2}:\d{2}[:;]\d{2}) --> (\d{2}:\d{2}:\d{2}[:;]\d{2})')
    
    clips = []
    
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Séparer par double saut de ligne pour avoir des blocs
        blocks = content.strip().split('\n\n')
        
        counter = 1
        for block in blocks:
            lines = block.strip().split('\n')
            if not lines:
                continue
                
            # Chercher le timecode dans la première ligne
            match = timecode_pattern.search(lines[0])
            if match:
                start_time = match.group(1)
                end_time = match.group(2)
                
                # Le reste est du texte
                text_lines = lines[1:]
                text = " ".join(text_lines).strip()
                
                clips.append({
                    'id': f'clip{counter}',
                    'start_time': start_time,
                    'end_time': end_time,
                    'text': text
                })
                counter += 1
        
        if not clips:
            print("Aucun clip trouvé.")
            return

        # Écriture du CSV
        with open(output_path, 'w', newline='', encoding='utf-8') as matches_file:
            fieldnames = ['id', 'start_time', 'end_time', 'text']
            # delimiter ';' as requested
            writer = csv.DictWriter(matches_file, fieldnames=fieldnames, delimiter=';')
            
            writer.writeheader()
            for clip in clips:
                writer.writerow(clip)
                
        print(f"Conversion terminée. {len(clips)} clips.")
        print(f"Fichier créé : {output_path}")

    except Exception as e:
        print(f"Erreur : {str(e)}")

if __name__ == "__main__":
    # Par défaut utilise le fichier hardcodé si pas d'argument
    default_input = r"D:\python\video_timecut\raw_txt_subtitle_edit.txt"
    
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
    else:
        input_file = default_input
    
    if os.path.exists(input_file):
        convert_subtitles_to_csv(input_file)
    else:
        print(f"Fichier introuvable : {input_file}")
