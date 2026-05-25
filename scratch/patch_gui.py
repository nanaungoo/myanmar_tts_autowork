import os

def main():
    file_path = "/home/nanaungoo/project/myanmar_tts_autowork/tts_gui.py"
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Update save_transcription_edits
    old_save = """        def save_transcription_edits(self, txc_df):
            if self.current_project_id is None: return "❌ No active project ID."
            try:
                data = self.db.load_project(self.current_project_id, 'base')
                lines = data["lines"]
                
                if isinstance(txc_df, dict):
                    headers = txc_df.get("headers", [])
                    data_rows = txc_df.get("data", [])
                    try:
                        transcription_idx = headers.index("Transcription")
                    except ValueError:
                        return "❌ Error: 'Transcription' column not found in table."
                        
                    for i, row in enumerate(data_rows):
                        if i < len(lines):
                            lines[i]["text"] = str(row[transcription_idx])
                elif hasattr(txc_df, "iterrows"):
                    for i, row in txc_df.iterrows():
                        if i < len(lines):
                            lines[i]["text"] = str(row["Transcription"])
                else:
                    return f"❌ Error: Unsupported format: {type(txc_df)}"

                self.db.save_project_state(self.current_project_id, lines, 'base')
                return f"💾 Saved transcription edits for project ID: {self.current_project_id}"
            except Exception as e: return f"❌ Save Error: {e}\""""

    # Let's adjust target to be less reliant on exact spacing or quotes
    target_save_edits = """        def save_transcription_edits(self, txc_df):
            if self.current_project_id is None: return "❌ No active project ID."
            try:
                data = self.db.load_project(self.current_project_id, 'base')
                lines = data["lines"]
                
                if isinstance(txc_df, dict):
                    headers = txc_df.get("headers", [])
                    data_rows = txc_df.get("data", [])
                    try:
                        transcription_idx = headers.index("Transcription")
                    except ValueError:
                        return "❌ Error: 'Transcription' column not found in table."
                        
                    for i, row in enumerate(data_rows):
                        if i < len(lines):
                            lines[i]["text"] = str(row[transcription_idx])
                elif hasattr(txc_df, "iterrows"):
                    for i, row in txc_df.iterrows():
                        if i < len(lines):
                            lines[i]["text"] = str(row["Transcription"])
                else:
                    return f"❌ Error: Unsupported format: {type(txc_df)}"

                self.db.save_project_state(self.current_project_id, lines, 'base')
                return f"💾 Saved transcription edits for project ID: {self.current_project_id}"""

    replacement_save_edits = """        def save_transcription_edits(self, txc_df):
            if self.current_project_id is None: return "❌ No active project ID."
            try:
                data = self.db.load_project(self.current_project_id, 'base')
                lines = data["lines"]
                
                # Keep a mapping of old text values before editing to check for untranslated rows
                old_texts = [l.get("text", "") for l in lines]
                
                if isinstance(txc_df, dict):
                    headers = txc_df.get("headers", [])
                    data_rows = txc_df.get("data", [])
                    try:
                        transcription_idx = headers.index("Transcription")
                    except ValueError:
                        return "❌ Error: 'Transcription' column not found in table."
                        
                    for i, row in enumerate(data_rows):
                        if i < len(lines):
                            lines[i]["text"] = str(row[transcription_idx])
                elif hasattr(txc_df, "iterrows"):
                    for i, row in txc_df.iterrows():
                        if i < len(lines):
                            lines[i]["text"] = str(row["Transcription"])
                else:
                    return f"❌ Error: Unsupported format: {type(txc_df)}"

                # Ensure source_text in base is updated as well
                for l in lines:
                    l["source_text"] = l["text"]

                self.db.save_project_state(self.current_project_id, lines, 'base')

                # Propagate edits downstream to translation, ai_first, standard, and dubbing contexts non-destructively
                for context in ['translation', 'ai_first', 'standard', 'dubbing']:
                    data_branch = self.db.load_project(self.current_project_id, context)
                    if data_branch:
                        lines_branch = data_branch["lines"]
                        for i, l_br in enumerate(lines_branch):
                            if i < len(lines):
                                old_text_val = old_texts[i]
                                # Correct the source reference text
                                l_br["source_text"] = lines[i]["text"]
                                # If the row was untranslated/unmodified (still equals old English text), update the text too
                                if l_br["text"] == old_text_val:
                                    l_br["text"] = lines[i]["text"]
                        self.db.save_project_state(self.current_project_id, lines_branch, context)

                return f"💾 Saved transcription edits and propagated corrections downstream for project ID: {self.current_project_id}"""

    # 2. Update run_transcription
    target_run_transcription = """        async def run_transcription(self, audio_file, lang, engine, gap_threshold=0.8, max_words=15):
            if not audio_file:
                yield gr.update(visible=False), "❌ Please upload an audio or video file first.", None
                return
            
            # Reset temporary mappings for a fresh transcription
            self.voice_persona_map = {}
            # self.temp_persona_mapping is NOT reset here because we want to USE what was scanned 
            # by SCAN AI ACTORS earlier in the same session.
            
            yield gr.update(visible=False), "🎙️ Transcription in progress... (this may take a minute)", None
            
            from tts_transcriber import process_transcription_to_srt, slice_audio_for_prosody
            
            ts = int(time.time())
            base = os.path.splitext(os.path.basename(audio_file))[0]
            srt_path = os.path.join(self.output_dir, f"{base}_{ts}.srt")
            clips_dir = os.path.join(self.output_dir, f"prosody_clips_{ts}")
            
            status, segments = process_transcription_to_srt(
                audio_file, srt_path, engine=engine, lang=lang,
                gap_threshold=float(gap_threshold), max_words=int(max_words)
            )
            if not status:
                yield gr.update(visible=False), "❌ Transcription failed. Check logs for details.", None
                return

            prosody_results = slice_audio_for_prosody(audio_file, segments, clips_dir)

            # --- Silent Mapping Pass ---
            # If we already have speaker profiles from a previous scan, map them to the new script
            if hasattr(self, "last_detected_profiles") and self.last_detected_profiles:
                yield gr.update(visible=False), "🎭 Mapping detected actors to script...", None
                from tts_translator import AITranslator
                config = self.get_ai_config("gemini", scope="translation")
                api_key = self._load_api_key()
                if api_key:
                    analyzer = AITranslator(api_key=api_key, rate_config=config, db=self.db)
                    script_for_mapping = [{"line_index": i, "text": s["text"]} for i, s in enumerate(segments)]
                    mapping_result, _ = await analyzer.analyze_speakers(audio_file, script_lines=script_for_mapping)
                    if mapping_result and isinstance(mapping_result, dict) and "mapping" in mapping_result:
                        mapping = mapping_result["mapping"]
                        profile_lookup = {p['name']: p['persona'] for p in mapping_result.get("profiles", self.last_detected_profiles)}
                        for line_id, spk_name in mapping.items():
                            try:
                                idx = int(line_id.replace("L", "")) - 1
                                self.temp_persona_mapping[idx] = profile_lookup.get(spk_name, "")
                            except: continue

            project_name = f"Transcribe_{base}_{ts}"
            pid = self.db.create_project(project_name, source_file=audio_file)
            
            lines_to_save = []
            for i, res in enumerate(prosody_results):
                lines_to_save.append({
                    "text": res["text"],
                    "voice": ONLINE_VOICES[0],
                    "pitch": 0,
                    "volume": 1.0,
                    "start_sec": res["start_sec"],
                    "duration_sec": res["duration_sec"],
                    "ref_audio": res["ref_audio"],
                    "persona": self.temp_persona_mapping.get(i, "")
                })
            
            self.db.save_project_state(pid, lines_to_save, 'base')
            self.db.save_project_state(pid, lines_to_save, 'translation')
            self.db.save_project_state(pid, lines_to_save, 'ai_first')
            self.db.save_project_state(pid, lines_to_save, 'standard')
            self.db.save_project_state(pid, lines_to_save, 'dubbing')
            self.current_project_id = pid
            
            rows = []
            for i, res in enumerate(prosody_results):
                rows.append([i+1, f"{res['start_sec']:.2f}s", f"{res['duration_sec']:.2f}s", res["text"]])
            txc_df = pd.DataFrame(rows, columns=["Line", "Start", "Dur", "Transcription"])

            info = f"✅ {len(segments)} lines transcribed → Project '{project_name}' saved to DB."
            yield gr.update(visible=True), info, txc_df"""

    replacement_run_transcription = """        async def run_transcription(self, audio_file, lang, engine, gap_threshold=0.8, max_words=15):
            if not audio_file:
                yield gr.update(visible=False), "❌ Please upload an audio or video file first.", None
                return
            
            # Resolve Gradio 4+ File wrapper to absolute string path safely
            if hasattr(audio_file, "name"):
                audio_path_str = audio_file.name
            elif isinstance(audio_file, dict) and "name" in audio_file:
                audio_path_str = audio_file["name"]
            else:
                audio_path_str = str(audio_file)

            # Reset temporary mappings for a fresh transcription
            self.voice_persona_map = {}
            # self.temp_persona_mapping is NOT reset here because we want to USE what was scanned 
            # by SCAN AI ACTORS earlier in the same session.
            
            yield gr.update(visible=False), "🎙️ Transcription in progress... (this may take a minute)", None
            
            from tts_transcriber import process_transcription_to_srt, slice_audio_for_prosody
            
            ts = int(time.time())
            base = os.path.splitext(os.path.basename(audio_path_str))[0]
            srt_path = os.path.join(self.output_dir, f"{base}_{ts}.srt")
            clips_dir = os.path.join(self.output_dir, f"prosody_clips_{ts}")
            
            status, segments = process_transcription_to_srt(
                audio_path_str, srt_path, engine=engine, lang=lang,
                gap_threshold=float(gap_threshold), max_words=int(max_words)
            )
            if not status:
                yield gr.update(visible=False), "❌ Transcription failed. Check logs for details.", None
                return

            prosody_results = slice_audio_for_prosody(audio_path_str, segments, clips_dir)

            # --- Silent Mapping Pass ---
            # If we already have speaker profiles from a previous scan, map them to the new script
            if hasattr(self, "last_detected_profiles") and self.last_detected_profiles:
                yield gr.update(visible=False), "🎭 Mapping detected actors to script...", None
                from tts_translator import AITranslator
                config = self.get_ai_config("gemini", scope="translation")
                api_key = self._load_api_key()
                if api_key:
                    analyzer = AITranslator(api_key=api_key, rate_config=config, db=self.db)
                    script_for_mapping = [{"line_index": i, "text": s["text"]} for i, s in enumerate(segments)]
                    mapping_result, _ = await analyzer.analyze_speakers(audio_path_str, script_lines=script_for_mapping)
                    if mapping_result and isinstance(mapping_result, dict) and "mapping" in mapping_result:
                        mapping = mapping_result["mapping"]
                        profile_lookup = {p['name']: p['persona'] for p in mapping_result.get("profiles", self.last_detected_profiles)}
                        for line_id, spk_name in mapping.items():
                            try:
                                idx = int(line_id.replace("L", "")) - 1
                                self.temp_persona_mapping[idx] = profile_lookup.get(spk_name, "")
                            except: continue

            project_name = f"Transcribe_{base}_{ts}"
            pid = self.db.create_project(project_name, source_file=audio_path_str)
            
            lines_to_save = []
            for i, res in enumerate(prosody_results):
                lines_to_save.append({
                    "text": res["text"],
                    "voice": ONLINE_VOICES[0],
                    "pitch": 0,
                    "volume": 1.0,
                    "start_sec": res["start_sec"],
                    "duration_sec": res["duration_sec"],
                    "ref_audio": res["ref_audio"],
                    "persona": self.temp_persona_mapping.get(i, "")
                })
            
            self.db.save_project_state(pid, lines_to_save, 'base')
            self.db.save_project_state(pid, lines_to_save, 'translation')
            self.db.save_project_state(pid, lines_to_save, 'ai_first')
            self.db.save_project_state(pid, lines_to_save, 'standard')
            self.db.save_project_state(pid, lines_to_save, 'dubbing')
            self.current_project_id = pid
            
            rows = []
            for i, res in enumerate(prosody_results):
                rows.append([i+1, f"{res['start_sec']:.2f}s", f"{res['duration_sec']:.2f}s", res["text"]])
            txc_df = pd.DataFrame(rows, columns=["Line", "Start", "Dur", "Transcription"])

            info = f"✅ {len(segments)} lines transcribed → Project '{project_name}' saved to DB."
            yield gr.update(visible=True), info, txc_df"""

    # 3. Unlock Whisper choices in UI
    target_engine_radio = 'txc_engine = gr.Radio(["vosk"], value="vosk", label="STT Engine Strategy")'
    replacement_engine_radio = 'txc_engine = gr.Radio(["vosk", "whisper"], value="vosk", label="STT Engine Strategy")'

    if target_save_edits in content:
        print("Found target_save_edits! Replacing...")
        content = content.replace(target_save_edits, replacement_save_edits)
    else:
        print("WARNING: target_save_edits not found!")

    if target_run_transcription in content:
        print("Found target_run_transcription! Replacing...")
        content = content.replace(target_run_transcription, replacement_run_transcription)
    else:
        print("WARNING: target_run_transcription not found!")

    if target_engine_radio in content:
        print("Found target_engine_radio! Replacing...")
        content = content.replace(target_engine_radio, replacement_engine_radio)
    else:
        print("WARNING: target_engine_radio not found!")

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Patch applied successfully!")

if __name__ == "__main__":
    main()
