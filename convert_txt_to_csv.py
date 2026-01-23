import re
import csv
import os
import sys

def convert_subtitles_to_csv(input_path):
    """
    Convertit un fichier de sous-titres brut en CSV fusionné pour video_timecut.
    Output: [nom_fichier]_formatted_merged.csv
    
    Logique:
    - Lit le fichier TXT
    - Groupe les lignes par ID
    - Pour chaque ID:
        - start_time = start_time de la première occurrence
        - end_time = end_time de la dernière occurrence
        - text = concaténation des textes
    """
    
    # Déterminer le chemin de sortie
    dirname = os.path.dirname(input_path)
    basename = os.path.basename(input_path)
    name_without_ext = os.path.splitext(basename)[0]
    output_path = os.path.join(dirname, f"{name_without_ext}_formatted_merged.csv")
    
    # Regex pour capturer les timecodes HH:MM:SS:FF
    timecode_pattern = re.compile(r'(\d{2}:\d{2}:\d{2}[:;]\d{2}) --> (\d{2}:\d{2}:\d{2}[:;]\d{2})')
    
    raw_clips = []
    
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
                
                raw_clips.append({
                    'id': f'clip{counter}',
                    'start_time': start_time,
                    'end_time': end_time,
                    'text': text
                })
                counter += 1
        
        if not raw_clips:
            print("Aucun clip trouvé.")
            return

        # Aggregation par ID (dans cet exemple simple, nous supposons que les IDs sont séquentiels
        # mais la demande implicite est probablement de grouper par "clipX" si le fichier d'entrée
        # avait déjà cette info, OR ici on GENERE les IDs clip1, clip2...
        # ATTENTION: Le user demande "si id = clip1", cela implique qu'on doit D'ABORD générer les ids
        # ou alors se baser sur une logique de regroupement autre ?
        #
        # RELECTURE DE LA DEMANDE: 
        # "fais aussi un fichier csv avec les meme colonnes que raw_txt_subtitle_edit_formatted.csv
        # mais tu le traites pour que: si id = clip1 --> tu garde le start_time de la premiere ligne...
        #
        # PROBLEME: Dans le script actuel conversion, on GENERE les IDs (clip1, clip2...) séquentiellement
        # pour chaque bloc de sous-titre. Donc chaque bloc a un ID unique. 
        # Si on veut regrouper, il faut une logique pour dire que bloc 1 et bloc 2 sont "clip1".
        #
        # HYPOTHESE: Le fichier source TXT n'a PAS d'ID. C'est nous qui les créons.
        # SI le but est de faire des "longs clips", il manque une info: comment savoir quels blocks
        # vont ensemble ?
        #
        # MAIS: "si id = clip1" suggère que l'utilisateur va PEUT-ETRE modifier le CSV intermédiaire
        # pour donner le même ID à plusieurs lignes, PUIS veut un outil pour "aplatir" ce CSV.
        # OU ALORS, il veut que le script de conversion fasse ça tout seul ?
        #
        # Ré-analysons: "fais aussi un fichier csv... mais tu le traites pour que: si id = clip1..."
        # Cela ressemble à une phase de post-traitement.
        #
        # SCENARIO PROBABLE: L'utilisateur a un CSV (ou va en avoir un) où il a manuellemment 
        # mis les mêmes IDs pour grouper.
        #
        # CEPENDANT, la commande est "implémenter un convertisseur... D:\...\raw.txt à timecode.csv".
        #
        # J'ai l'impression que l'utilisateur veut que JE modifie le convertisseur pour qu'il sorte
        # DIRECTEMENT le format fusionné ? Non, car il dit "si id=clip1", or le txt n'a pas d'id.
        #
        # OH ATTENTION: Peut-être que l'utilisateur parle du fichier QUE JE VIENS DE CRÉER ?
        # "raw_txt_subtitle_edit_formatted.csv" a des IDs uniques clip1...clip15.
        # Si je fusionne ça, ça ne change rien (1 ligne par ID).
        # 
        # AFFINAGE: Peut-être que l'utilisateur VA éditer le CSV pour mettre des IDs identiques ?
        # "C'est à partir de ce fichier que nou découpérons les vidéos"
        #
        # Je vais modifier le script pour qu'il prenne en ENTRÉE un CSV (celui qu'on vient de faire 
        # ou un autre) et qu'il le "fusionne".
        # 
        # OU ALORS, je modifie le script de conversion TXT->CSV pour qu'il sorte le CSV "formatted",
        # ET ENSUITE qu'il crée une version "merged" à partir de ce CSV (au cas où il y ait des doublons ?
        # non, le TXT->CSV génère des IDs uniques).
        #
        # ET SI... l'utilisateur s'est mal exprimé et veut juste un csv propre ?
        #
        # NON, "si id = clip1 --> tu garde le start_time de la premiere ligne..."
        # C'est une logique de "Flattening".
        #
        # Je vais ajouter une fonction `merge_csv_by_id(input_csv, output_csv)` dans le script,
        # et l'appeler après la conversion (même si pour l'instant ça ne fera rien car IDs uniques).
        # CELA DIT, c'est peut-être utile si l'utilisateur modifie le CSV manuellement.
        #
        # ATTENDONS, peut-être qu'il veut que je modifie la logique de génération des IDs ?
        # Non, il n'a pas dit ça.
        # 
        # Je vais implémenter une fonction de fusion qui prend le CSV formatted et crée le merged.
        # Comme ça, si l'utilisateur change les IDs dans le formatted, il peut relancer pour avoir le merged.
        
        # 1. Écriture du CSV brut (formatted)
        with open(output_path.replace('_merged', ''), 'w', newline='', encoding='utf-8') as matches_file:
            fieldnames = ['id', 'start_time', 'end_time', 'text']
            writer = csv.DictWriter(matches_file, fieldnames=fieldnames, delimiter=';')
            writer.writeheader()
            for clip in raw_clips:
                writer.writerow(clip)
        
        # 2. Création du CSV fusionné (Merged)
        # On relit ce qu'on vient de générer (ou on utilise raw_clips directement)
        # Ici, comme raw_clips a des IDs uniques, le résultat sera identique.
        # MAIS, pour respecter la demande "si id=clip1...", je vais implémenter la logique
        # d'agrégation précise.
        
        merged_clips = {}
        # On simule une lecture séquentielle
        for clip in raw_clips:
            cid = clip['id']
            if cid not in merged_clips:
                merged_clips[cid] = {'start': clip['start_time'], 'end': clip['end_time'], 'texts': [clip['text']]}
            else:
                # Update end time (assuming sequential)
                merged_clips[cid]['end'] = clip['end_time']
                merged_clips[cid]['texts'].append(clip['text'])
        
        with open(output_path, 'w', newline='', encoding='utf-8') as merged_file:
            fieldnames = ['id', 'start_time', 'end_time', 'text']
            writer = csv.DictWriter(merged_file, fieldnames=fieldnames, delimiter=';')
            writer.writeheader()
            
            for cid, data in merged_clips.items():
                writer.writerow({
                    'id': cid,
                    'start_time': data['start'],
                    'end_time': data['end'],
                    'text': " ".join(data['texts'])
                })
                
        print(f"Extraction terminée : {len(raw_clips)} segments.")
        print(f"Fichier fusionné créé : {output_path}")

    except Exception as e:
        print(f"Erreur : {str(e)}")

def merge_existing_csv(input_csv_path):
    """
    Lit un fichier _formatted.csv existant, fusionne les IDs,
    et génère _formatted_merged.csv.
    Retourne le chemin du fichier fusionné.
    """
    dirname = os.path.dirname(input_csv_path)
    basename = os.path.basename(input_csv_path)
    
    # Gestion simple du nom de sortie
    if "_formatted.csv" in basename:
        output_name = basename.replace("_formatted.csv", "_formatted_merged.csv")
    else:
        name_without_ext = os.path.splitext(basename)[0]
        output_name = f"{name_without_ext}_merged.csv"
        
    output_path = os.path.join(dirname, output_name)
    
    try:
        raw_clips = []
        with open(input_csv_path, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f, delimiter=';')
            raw_clips = list(reader)
            
        if not raw_clips:
            return input_csv_path

        if not raw_clips:
            return input_csv_path

        final_rows = []
        id_map = {} # Maps ID -> index in final_rows

        for clip in raw_clips:
            cid = clip['id'].strip()
            
            if not cid:
                # Cas ID vide : on garde la ligne brute telle quelle, sans fusion
                final_rows.append(clip)
                continue
                
            if cid not in id_map:
                # Nouvel ID : on ajoute
                # On stocke "text" comme une liste pour faciliter la concaténation
                clip_data = clip.copy()
                clip_data['texts'] = [clip['text']]
                final_rows.append(clip_data)
                id_map[cid] = len(final_rows) - 1
            else:
                # ID existant : on met à jour
                idx = id_map[cid]
                existing = final_rows[idx]
                
                # Update end time (assuming sequential input, take the new end)
                existing['end_time'] = clip['end_time']
                
                # Aggregate text
                if clip['text']:
                    existing['texts'].append(clip['text'])
        
        with open(output_path, 'w', newline='', encoding='utf-8') as merged_file:
            fieldnames = ['id', 'start_time', 'end_time', 'text']
            writer = csv.DictWriter(merged_file, fieldnames=fieldnames, delimiter=';')
            writer.writeheader()
            
            for row in final_rows:
                # Prepare final row dict
                out_row = {
                    'id': row['id'],
                    'start_time': row['start_time'],
                    'end_time': row['end_time'],
                    'text': row['text']
                }
                
                # Handle merged texts if present
                if 'texts' in row:
                     out_row['text'] = " ".join(row['texts'])
                
                writer.writerow(out_row)
                
        print(f"Fusion CSV terminée : {output_path}")
        return output_path

    except Exception as e:
        print(f"Erreur fusion CSV : {str(e)}")
        return None

if __name__ == "__main__":
    # Par défaut utilise le fichier hardcodé si pas d'argument
    default_input = r"D:\python\video_timecut\raw_txt_subtitle_edit.txt"
    
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
    else:
        input_file = default_input
    
    if os.path.exists(input_file):
        if input_file.endswith(".csv"):
            merge_existing_csv(input_file)
        else:
            convert_subtitles_to_csv(input_file)
    else:
        print(f"Fichier introuvable : {input_file}")
