import os
import sys

def main():
    gui_path = "/home/nanaungoo/project/myanmar_tts_autowork/tts_gui.py"
    if not os.path.exists(gui_path):
        print(f"Error: {gui_path} not found.")
        sys.exit(1)

    with open(gui_path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Patch connect_global_workspace
    old_workspace_load = """                # 2. Translator Load
                trl_rows = []
                for i, l in enumerate(lines_trl):
                    trl_rows.append([i+1, l.get("source_text", l.get("text", "")), l.get("text", "")])
                trl_df = pd.DataFrame(trl_rows, columns=["Line", "Original Text", "Myanmar Translation"])"""

    new_workspace_load = """                # 2. Translator Load
                trl_rows = []
                for i, l in enumerate(lines_trl):
                    orig_text = l.get("source_text") or l.get("text", "")
                    base_text = ""
                    if i < len(lines_base):
                        base_text = lines_base[i].get("text", "")
                    orig_compare = orig_text if orig_text else base_text
                    
                    trans_text = l.get("text", "")
                    # If translation matches the base original text, render as "" (untranslated)
                    if trans_text == orig_compare:
                        display_text = ""
                    else:
                        display_text = trans_text
                    trl_rows.append([f"L{l.get('line_index', i)+1}", orig_compare, display_text])
                trl_df = pd.DataFrame(trl_rows, columns=["Line", "Original Text", "Myanmar Translation"])"""

    if old_workspace_load in content:
        content = content.replace(old_workspace_load, new_workspace_load)
        print("✅ Patched connect_global_workspace translator load!")
    else:
        print("❌ Warning: Could not find target block for connect_global_workspace!")

    # 2. Patch load_for_translation
    old_load_for_translation = """        def load_for_translation(self, project_choice: str) -> Tuple[Optional[pd.DataFrame], str, gr.update]:
            if not project_choice: 
                return None, "❌ Select a project.", gr.update(visible=False)
            try:
                pid = int(project_choice.split(":")[0][1:])
                data = self.db.load_project(pid)
                if not data: 
                    return None, "❌ Project not found.", gr.update(visible=False)
                
                self.current_project_id = pid
                rows = [[f"L{l['line_index']+1}", l["text"], ""] for l in data["lines"]]
                df = pd.DataFrame(rows, columns=["Line", "Original Text", "Myanmar Translation"])
                return df, f"✅ Loaded for Translation: {data['name']}", gr.update(visible=True)
            except Exception as e: 
                logger.error(f"Failed to load for translation: {e}")
                return None, f"❌ Error: {e}", gr.update(visible=False)"""

    new_load_for_translation = """        def load_for_translation(self, project_choice: str) -> Tuple[Optional[pd.DataFrame], str, gr.update]:
            if not project_choice: 
                return None, "❌ Select a project.", gr.update(visible=False)
            try:
                pid = int(project_choice.split(":")[0][1:])
                data_base = self.db.load_project(pid, 'base')
                data_trl = self.db.load_project(pid, 'translation')
                if not data_base: 
                    return None, "❌ Project not found.", gr.update(visible=False)
                
                self.current_project_id = pid
                lines_base = data_base.get("lines", [])
                lines_trl = data_trl.get("lines", []) if data_trl else lines_base
                
                rows = []
                for i, l in enumerate(lines_trl):
                    orig_text = l.get("source_text") or l.get("text", "")
                    base_text = ""
                    if i < len(lines_base):
                        base_text = lines_base[i].get("text", "")
                    orig_compare = orig_text if orig_text else base_text
                    
                    trans_text = l.get("text", "")
                    # Render untranslated lines as "" for clarity
                    if trans_text == orig_compare:
                        display_text = ""
                    else:
                        display_text = trans_text
                    rows.append([f"L{l.get('line_index', i)+1}", orig_compare, display_text])
                df = pd.DataFrame(rows, columns=["Line", "Original Text", "Myanmar Translation"])
                return df, f"✅ Loaded for Translation: {data_base['name']}", gr.update(visible=True)
            except Exception as e: 
                logger.error(f"Failed to load for translation: {e}")
                return None, f"❌ Error: {e}", gr.update(visible=False)"""

    if old_load_for_translation in content:
        content = content.replace(old_load_for_translation, new_load_for_translation)
        print("✅ Patched load_for_translation function!")
    else:
        print("❌ Warning: Could not find target block for load_for_translation!")

    # 3. Patch bulk_translate_gemini incremental check
    old_bulk_loop = """            all_lines = []
            for i, row in trl_df.iterrows():
                if str(i) in checkpoint: continue
                all_lines.append((i, row["Original Text"]))"""

    new_bulk_loop = """            all_lines = []
            for i, row in trl_df.iterrows():
                if str(i) in checkpoint: continue
                
                # Intelligent incremental skip: only translate actually blank or unchanged lines
                existing_trans = str(row.get("Myanmar Translation") or "").strip()
                original_txt = str(row.get("Original Text") or "").strip()
                if existing_trans and existing_trans != original_txt:
                    logger.info(f"Skipping line {i+1} as it already has a saved translation: {existing_trans}")
                    continue
                all_lines.append((i, row["Original Text"]))"""

    if old_bulk_loop in content:
        content = content.replace(old_bulk_loop, new_bulk_loop)
        print("✅ Patched bulk_translate_gemini loop!")
    else:
        print("❌ Warning: Could not find target block for bulk_translate_gemini!")

    # 4. Patch save_translations function
    old_save_translations = """                # 2. Save translation to 'translation' context branch
                data_trl = self.db.load_project(self.current_project_id, 'translation')
                lines_trl = data_trl["lines"]
                for i in range(len(lines_trl)):
                    if i in trans_map:
                        lines_trl[i]["text"] = trans_map[i]
                self.db.save_project_state(self.current_project_id, lines_trl, 'translation')

                # 3. Propagate translations to downstream branches non-destructively
                for context in ['ai_first', 'standard', 'dubbing']:
                    data_branch = self.db.load_project(self.current_project_id, context)
                    if data_branch:
                        lines_branch = data_branch["lines"]
                        for i in range(len(lines_branch)):
                            if i in trans_map:
                                lines_branch[i]["text"] = trans_map[i]
                        self.db.save_project_state(self.current_project_id, lines_branch, context)"""

    new_save_translations = """                # 2. Save translation to 'translation' context branch
                data_trl = self.db.load_project(self.current_project_id, 'translation')
                lines_trl = data_trl["lines"]
                for i in range(len(lines_trl)):
                    if i in trans_map:
                        new_val = trans_map[i].strip()
                        if new_val:
                            lines_trl[i]["text"] = new_val
                            # Ensure source_text is retained or populated
                            if not lines_trl[i].get("source_text"):
                                data_base = self.db.load_project(self.current_project_id, 'base')
                                if data_base and i < len(data_base["lines"]):
                                    lines_trl[i]["source_text"] = data_base["lines"][i].get("text", "")
                self.db.save_project_state(self.current_project_id, lines_trl, 'translation')

                # 3. Propagate translations to downstream branches non-destructively
                for context in ['ai_first', 'standard', 'dubbing']:
                    data_branch = self.db.load_project(self.current_project_id, context)
                    if data_branch:
                        lines_branch = data_branch["lines"]
                        for i in range(len(lines_branch)):
                            if i in trans_map:
                                new_val = trans_map[i].strip()
                                if new_val:
                                    lines_branch[i]["text"] = new_val
                                    # Update downstream source_text too to maintain full integrity
                                    if not lines_branch[i].get("source_text"):
                                        data_base = self.db.load_project(self.current_project_id, 'base')
                                        if data_base and i < len(data_base["lines"]):
                                            lines_branch[i]["source_text"] = data_base["lines"][i].get("text", "")
                        self.db.save_project_state(self.current_project_id, lines_branch, context)"""

    if old_save_translations in content:
        content = content.replace(old_save_translations, new_save_translations)
        print("✅ Patched save_translations function!")
    else:
        print("❌ Warning: Could not find target block for save_translations!")

    with open(gui_path, "w", encoding="utf-8") as f:
        f.write(content)
    print("All patches attempted!")

if __name__ == "__main__":
    main()
