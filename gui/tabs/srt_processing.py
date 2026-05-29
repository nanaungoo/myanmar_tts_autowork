import gradio as gr

def build_srt_processing_tab(ctx):
    gr = ctx.get('gr')
    service = ctx.get('service')
    db_text = ctx.get('db_text')
    db_upd = ctx.get('db_upd')
    VENDOR_MODELS = ctx.get('VENDOR_MODELS')
    ALL_VOICES = ctx.get('ALL_VOICES')
    ONLINE_VOICES = ctx.get('ONLINE_VOICES')
    OFFLINE_VOICES = ctx.get('OFFLINE_VOICES')
    CINEMATIC_VOICES = ctx.get('CINEMATIC_VOICES')
    HYBRID_VOICES = ctx.get('HYBRID_VOICES')
    PERSONA_PRESETS = ctx.get('PERSONA_PRESETS')
    with gr.Tab("📄 SRT Processing (စာတန်းထိုးချိန်ညှိစနစ်)"):
        gr.Markdown("### 📄 Native Subtitle Timing & Notepad Calibration Studio")
        
        with gr.Tabs():
            with gr.Tab("⏱️ Subtitle Calibrator"):
                gr.Markdown("Calibrates timing offsets (time-shifts) and rescale speeds of SRT files at bare-metal speeds using compiled PyO3 memory buffers.")
                
                with gr.Row():
                    with gr.Column(scale=1):
                        with gr.Group():
                            gr.Markdown("#### 📂 Subtitle Input Source")
                            srt_file_input = gr.File(label="📂 Upload SRT Subtitles File", file_types=[".srt"])
                            
                            with gr.Accordion("⚙️ Subtitle Timing Calibration Settings", open=True):
                                shift_sec_input = gr.Number(
                                    label="⏱️ Timing Shift Offset (Seconds)",
                                    value=0.0,
                                    step=0.1,
                                    info="Positive values delay subtitles (+1.5s); negative values pull them forward (-0.5s)."
                                )
                                speed_scale_input = gr.Number(
                                    label="🏃 Timing Speed Rescale Factor",
                                    value=1.0,
                                    step=0.01,
                                    info="1.0 = unchanged, 1.05 = stretch times by 5% (slower), 0.95 = compress times by 5% (faster)."
                                )
                                
                            srt_process_btn = gr.Button("⚡ Calibrate & Offset Subtitles", variant="primary")
                        
                    with gr.Column(scale=1):
                        with gr.Group():
                            gr.Markdown("#### 🏆 Calibrated Outputs")
                            srt_file_output = gr.File(label="🏆 Download Calibrated SRT File", interactive=False)
                            srt_status_log = gr.Textbox(label="📊 Status Report Log", value="Ready", interactive=False)
                        
                gr.Markdown("### 👀 Calibrated Subtitles Preview (First 15 Entries)")
                with gr.Group():
                    srt_preview_table = gr.Dataframe(
                        headers=["Index", "Start (s)", "End (s)", "Duration (s)", "Subtitles Text"],
                        interactive=False,
                        label="Calibrated Subtitles Preview Board"
                    )

                def trigger_srt_process(srt_file, shift_sec, speed_scale):
                    import os
                    from tts_utils import process_srt_with_rust
                    
                    if not srt_file:
                        return None, "❌ Error: Please upload an SRT file first.", []
                        
                    out_srt, status = process_srt_with_rust(srt_file, shift_sec, speed_scale)
                    
                    preview_data = []
                    if out_srt and os.path.exists(out_srt):
                        try:
                            import my_rust_audio_engine
                            entries = my_rust_audio_engine.parse_srt_to_dict(out_srt)
                            for e in entries[:15]:
                                preview_data.append([
                                    e['index'],
                                    f"{e['start_sec']:.3f}s",
                                    f"{e['end_sec']:.3f}s",
                                    f"{e['duration_sec']:.3f}s",
                                    e['text']
                                ])
                        except Exception as err:
                            print(f"Error parsing preview in Rust: {err}")
                            
                    return out_srt, status, preview_data

                srt_process_btn.click(
                    fn=trigger_srt_process,
                    inputs=[srt_file_input, shift_sec_input, speed_scale_input],
                    outputs=[srt_file_output, srt_status_log, srt_preview_table],
                    queue=False
                )
                
            with gr.Tab("📝 Subtitle Notepad Editor"):
                gr.Markdown("Directly edit, validate, and save raw subtitle SRT files in a fluid notepad-style interface with real-time parser diagnostics.")
                
                with gr.Row():
                    with gr.Column(scale=2):
                        with gr.Group():
                            srt_editor_textbox = gr.Textbox(
                                label="📝 Raw SRT Subtitle Content",
                                lines=20,
                                max_lines=30,
                                placeholder="Select an uploaded SRT file in the Calibrator, paste subtitle content here, or upload directly...",
                                interactive=True
                            )
                            with gr.Row():
                                srt_editor_load_btn = gr.Button("🔄 Sync / Load from Calibrator Upload", variant="secondary")
                                srt_editor_load_cal_btn = gr.Button("🔄 Sync / Load from Calibrator Output", variant="secondary")
                                srt_editor_save_btn = gr.Button("💾 Validate, Save & Download SRT", variant="primary")
                                open_db_sync_btn = gr.Button("🗄️ Link DB Workspace", variant="secondary")
                            
                            with gr.Group(visible=False) as db_linker_popup:
                                gr.Markdown("### 🗄️ Active DB Workspace Linker")
                                with gr.Row():
                                    srt_editor_load_db_btn = gr.Button("🗄️ Load from Active DB Workspace", variant="secondary")
                                    srt_editor_save_db_btn = gr.Button("💾 Sync & Save to Active DB Workspace", variant="primary")
                                    close_db_linker_btn = gr.Button("❌ Close Linker", variant="secondary")
                            
                    with gr.Column(scale=1):
                        with gr.Group():
                            gr.Markdown("#### 📥 File Source & Diagnostics")
                            srt_editor_upload = gr.File(label="📂 Upload SRT Directly to Notepad", file_types=[".srt"])
                            srt_editor_download = gr.File(label="🏆 Download Edited SRT File", interactive=False)
                            srt_editor_status_log = gr.Textbox(label="📊 Editor Status Log", value="Ready. No edits processed yet.", interactive=False)
                        with gr.Accordion("⚡ Subtitle Assistant tools", open=True):
                            gr.Markdown("Optimized automated assistants to clean and calibrate SRT timing gaps, overlaps, and splits.")
                            btn_resolve_overlaps = gr.Button("🎯 Auto-Resolve Overlaps", variant="secondary")
                            btn_calc_blanks = gr.Button("⏳ Auto-Calculate Blank Durations", variant="secondary")
                            btn_rebalance = gr.Button("⚖️ Proportional Re-balance", variant="secondary")
                        
                gr.Markdown("### 👀 Saved Subtitles Preview (First 15 Entries)")
                with gr.Group():
                    srt_editor_preview_table = gr.Dataframe(
                        headers=["Index", "Start (s)", "End (s)", "Duration (s)", "Voice / Actor", "Subtitles Text"],
                        interactive=False,
                        label="Editor Preview Board"
                    )

                
                def parse_raw_srt_text(text: str) -> list[dict]:
                    import re
                    blocks = text.strip().split("\n\n")
                    entries = []
                    RE_TIMESTAMP = re.compile(r"(\d{2}:\d{2}:\d{2}[,\.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,\.]\d{3})")
                    
                    for block in blocks:
                        lines = block.strip().split("\n")
                        if len(lines) < 2: continue
                        
                        time_match = RE_TIMESTAMP.search(lines[0])
                        text_start = 1
                        if not time_match and len(lines) >= 2:
                            time_match = RE_TIMESTAMP.search(lines[1])
                            text_start = 2
                            
                        if not time_match: continue
                        
                        from tts_utils import timestamp_to_seconds
                        start_sec = timestamp_to_seconds(time_match.group(1))
                        end_sec = timestamp_to_seconds(time_match.group(2))
                        
                        raw_text = " ".join(lines[text_start:])
                        
                        entries.append({
                            "start_sec": start_sec,
                            "end_sec": end_sec,
                            "duration_sec": end_sec - start_sec,
                            "text": raw_text.strip()
                        })
                    return entries

                def write_raw_srt_text(entries: list[dict]) -> str:
                    from tts_utils import seconds_to_timestamp
                    lines = []
                    for i, e in enumerate(entries):
                        lines.append(str(i + 1))
                        start_str = seconds_to_timestamp(e["start_sec"])
                        end_str = seconds_to_timestamp(e["start_sec"] + e["duration_sec"])
                        lines.append(f"{start_str} --> {end_str}")
                        lines.append(e["text"])
                        lines.append("")
                    return "\n".join(lines)

                def resolve_overlaps_algo(entries):
                    if not entries: return entries, 0
                    entries.sort(key=lambda x: x["start_sec"])
                    
                    resolved_count = 0
                    for i in range(1, len(entries)):
                        prev = entries[i - 1]
                        curr = entries[i]
                        
                        if curr["start_sec"] < prev["start_sec"] + prev["duration_sec"]:
                            target_end = curr["start_sec"] - 0.05
                            if target_end > prev["start_sec"]:
                                prev["duration_sec"] = round(target_end - prev["start_sec"], 3)
                                prev["end_sec"] = prev["start_sec"] + prev["duration_sec"]
                            else:
                                target_start = prev["start_sec"] + prev["duration_sec"] + 0.05
                                curr["start_sec"] = round(target_start, 3)
                                curr["end_sec"] = curr["start_sec"] + curr["duration_sec"]
                            resolved_count += 1
                    return entries, resolved_count

                def calculate_blanks_algo(entries):
                    filled_count = 0
                    for i, curr in enumerate(entries):
                        is_blank = (curr["start_sec"] == 0.0 and curr["duration_sec"] == 0.0) or (curr["duration_sec"] <= 0.05)
                        
                        if is_blank:
                            clean_t = "".join(curr["text"].split())
                            char_count = len(clean_t) if clean_t else 10
                            est_dur = max(1.5, round(char_count / 14.0, 3))
                            
                            if i == 0:
                                curr["start_sec"] = 0.0
                            else:
                                prev = entries[i - 1]
                                curr["start_sec"] = round(prev["start_sec"] + prev["duration_sec"] + 0.3, 3)
                                
                            curr["duration_sec"] = est_dur
                            curr["end_sec"] = curr["start_sec"] + est_dur
                            filled_count += 1
                    return entries, filled_count

                def rebalance_algo(entries):
                    if len(entries) < 2: return entries, 0
                    
                    rebalanced_count = 0
                    i = 0
                    n = len(entries)
                    new_entries = []
                    
                    while i < n:
                        group = [entries[i]]
                        j = i + 1
                        while j < n and abs(entries[j]["start_sec"] - entries[i]["start_sec"]) < 0.05 and abs(entries[j]["end_sec"] - entries[i]["end_sec"]) < 0.05:
                            group.append(entries[j])
                            j += 1
                            
                        if len(group) > 1:
                            start_sec = group[0]["start_sec"]
                            end_sec = group[0]["end_sec"]
                            total_duration = end_sec - start_sec
                            
                            char_counts = []
                            for g in group:
                                clean_t = "".join(g["text"].split())
                                char_counts.append(max(1, len(clean_t)))
                            total_chars = sum(char_counts)
                            
                            curr_start = start_sec
                            for idx, g in enumerate(group):
                                allocated_dur = (char_counts[idx] / total_chars) * total_duration
                                g["start_sec"] = round(curr_start, 3)
                                g["duration_sec"] = round(allocated_dur, 3)
                                g["end_sec"] = g["start_sec"] + g["duration_sec"]
                                curr_start = g["end_sec"]
                                rebalanced_count += 1
                                
                            new_entries.extend(group)
                            i = j
                        else:
                            new_entries.append(entries[i])
                            i += 1
                            
                    return new_entries, rebalanced_count

                def assistant_resolve_overlaps(content):
                    if not content or not content.strip():
                        return "", "⚠️ Notepad is empty."
                    try:
                        entries = parse_raw_srt_text(content)
                        if not entries:
                            return content, "⚠️ No valid subtitle blocks parsed."
                        resolved_entries, count = resolve_overlaps_algo(entries)
                        new_content = write_raw_srt_text(resolved_entries)
                        return new_content, f"✅ Snap Sweep complete! Resolved {count} overlapping segments successfully."
                    except Exception as e:
                        return content, f"❌ Error resolving overlaps: {str(e)}"

                def assistant_calculate_blanks(content):
                    if not content or not content.strip():
                        return "", "⚠️ Notepad is empty."
                    try:
                        entries = parse_raw_srt_text(content)
                        if not entries:
                            return content, "⚠️ No valid subtitle blocks parsed."
                        filled_entries, count = calculate_blanks_algo(entries)
                        new_content = write_raw_srt_text(filled_entries)
                        return new_content, f"✅ Auto-Calculate complete! Allocated timing for {count} blank segments (using 14-CPS Burmese reading rate)."
                    except Exception as e:
                        return content, f"❌ Error calculating blank durations: {str(e)}"

                def assistant_rebalance_splits(content):
                    if not content or not content.strip():
                        return "", "⚠️ Notepad is empty."
                    try:
                        entries = parse_raw_srt_text(content)
                        if not entries:
                            return content, "⚠️ No valid subtitle blocks parsed."
                        balanced_entries, count = rebalance_algo(entries)
                        new_content = write_raw_srt_text(balanced_entries)
                        return new_content, f"✅ Proportional Re-balance complete! Adjusted timing weights for {count} split segments successfully."
                    except Exception as e:
                        return content, f"❌ Error re-balancing splits: {str(e)}"

                def auto_load_srt_to_editor(srt_file):
                    if not srt_file:
                        return ""
                    try:
                        with open(srt_file.name, "r", encoding="utf-8") as f:
                            return f.read()
                    except Exception:
                        return ""
                        
                def load_direct_upload(srt_file):
                    if not srt_file:
                        return "", "⚠️ No file uploaded."
                    try:
                        with open(srt_file.name, "r", encoding="utf-8") as f:
                            content = f.read()
                        return content, f"✅ Loaded direct SRT upload: {len(content)} characters."
                    except Exception as e:
                        return "", f"❌ Error reading uploaded file: {str(e)}"
                        
                def manual_load_from_calibrator(srt_file):
                    if not srt_file:
                        return "", "⚠️ No input file found in the Calibrator tab."
                    try:
                        with open(srt_file.name, "r", encoding="utf-8") as f:
                            content = f.read()
                        return content, f"✅ Synced from calibrator upload: {len(content)} characters."
                    except Exception as e:
                        return "", f"❌ Error loading calibrator input: {str(e)}"
                        
                def manual_load_from_calibrator_out(srt_file_out):
                    if not srt_file_out:
                        return "", "⚠️ No output file found. Please run the calibration first."
                    try:
                        with open(srt_file_out.name, "r", encoding="utf-8") as f:
                            content = f.read()
                        return content, f"✅ Synced from calibrated output: {len(content)} characters."
                    except Exception as e:
                        return "", f"❌ Error loading calibrated output: {str(e)}"
                        
                def manual_load_from_db_project():
                    if not service.current_project_id:
                        return "", "⚠️ No active database project loaded. Please go to the Dubbing Studio or Transcriber tab and open/create a project first.", []
                    try:
                        # Prefer 'translation' state (Myanmar translated text);
                        # fall back to 'base' (raw transcription) if not translated yet.
                        proj = service.db.load_project(service.current_project_id, 'translation')
                        if not proj or not proj.get("lines"):
                            proj = service.db.load_project(service.current_project_id, 'base')
                        if not proj or not proj.get("lines"):
                            return "", "⚠️ The active database project has no subtitle lines yet.", []

                        # Also load base lines to detect untranslated lines
                        proj_base = service.db.load_project(service.current_project_id, 'base')
                        base_lines = proj_base.get("lines", []) if proj_base else []
                        
                        from tts_utils import seconds_to_timestamp
                        lines_str = []
                        preview_data = []
                        for i, line in enumerate(proj["lines"]):
                            start = seconds_to_timestamp(line['start_sec'])
                            end = seconds_to_timestamp(line['start_sec'] + line['duration_sec'])
                            
                            # Use translated text; if identical to original (untranslated), fall back to base
                            trans_text = line.get('text', '')
                            orig_text = base_lines[i].get('text', '') if i < len(base_lines) else ''
                            text = trans_text if (trans_text and trans_text != orig_text) else orig_text
                            
                            lines_str.append(f"{i+1}\n{start} --> {end}\n{text}\n\n")
                            
                            if i < 15:
                                start_val = line.get('start_sec')
                                dur_val = line.get('duration_sec')
                                start_str = f"{start_val:.3f}s" if start_val is not None else "N/A"
                                dur_str = f"{dur_val:.3f}s" if dur_val is not None else "N/A"
                                end_str = f"{(start_val + dur_val):.3f}s" if start_val is not None and dur_val is not None else "N/A"
                                preview_data.append([
                                    i+1,
                                    start_str,
                                    end_str,
                                    dur_str,
                                    line.get('voice', 'Default'),
                                    text
                                ])
                            
                        content = "".join(lines_str)
                        return content, f"✅ Loaded {len(proj['lines'])} lines (translated) from Active DB Project: '{proj['name']}'.", preview_data
                    except Exception as e:
                        return "", f"❌ Error loading active project from DB: {str(e)}", []

                        
                def manual_save_to_db_project(content):
                    if not service.current_project_id:
                        return None, "❌ Error: No active database project loaded. Please open or create a project first.", []
                    if not content or not content.strip():
                        return None, "❌ Error: Notepad content is empty.", []
                        
                    import os
                    import time
                    from tts_utils import parse_srt
                    
                    os.makedirs(OUTPUT_DIR, exist_ok=True)
                    out_srt = os.path.join(OUTPUT_DIR, f"edited_notepad_{int(time.time())}.srt")
                    
                    try:
                        with open(out_srt, "w", encoding="utf-8") as f:
                            f.write(content.strip() + "\n")
                            
                        parsed_lines = parse_srt(out_srt)
                        if not parsed_lines:
                            return None, "❌ Validation Error: Could not parse any valid subtitle blocks.", []
                            
                        # Non-destructive merge to preserve voice profiles & metadata by index
                        existing_proj = service.db.load_project(service.current_project_id, 'base')
                        existing_lines = existing_proj.get("lines", []) if existing_proj else []
                        
                        merged_lines = []
                        for i, parsed in enumerate(parsed_lines):
                            if i < len(existing_lines):
                                line = existing_lines[i].copy()
                                line['start_sec'] = parsed['start_sec']
                                line['duration_sec'] = parsed['duration_sec']
                                line['text'] = parsed['text']
                                if line.get('source_text') == existing_lines[i].get('text'):
                                    line['source_text'] = parsed['text']
                            else:
                                line = {
                                    'start_sec': parsed['start_sec'],
                                    'duration_sec': parsed['duration_sec'],
                                    'text': parsed['text'],
                                    'voice': CINEMATIC_VOICES[0],
                                    'pitch': 0,
                                    'volume': 1.0,
                                    'ref_audio': "",
                                    'source_text': parsed['text'],
                                    'scene_id': "",
                                    'persona': "",
                                    'speed': 1.0,
                                    'as_spoken_text': ""
                                }
                            merged_lines.append(line)
                            
                        service.db.save_project_state(service.current_project_id, merged_lines, 'base')
                        # Propagate notepad edits (timing AND text) to all rendering branches.
                        # Text always overwrites all branches since the notepad is the user's
                        # explicit edit. source_text separately preserves the English original.
                        for ctx in ['dubbing', 'ai_first', 'standard', 'translation']:
                            branch_data = service.db.load_project(service.current_project_id, ctx)
                            if branch_data:
                                b_lines = branch_data.get("lines", [])
                                for i2, parsed2 in enumerate(merged_lines):
                                    if i2 < len(b_lines):
                                        # Always sync timing from notepad
                                        b_lines[i2]['start_sec'] = parsed2['start_sec']
                                        b_lines[i2]['duration_sec'] = parsed2['duration_sec']
                                        # Always sync text — user explicitly edited it in the notepad
                                        b_lines[i2]['text'] = parsed2['text']
                                        # source_text tracks the original English reference separately
                                        b_lines[i2]['source_text'] = parsed2['text']
                                service.db.save_project_state(service.current_project_id, b_lines, ctx)
                        service.current_srt_entries = merged_lines
                        
                        preview_data = []
                        for i, e in enumerate(merged_lines[:15]):
                            start_val = e.get('start_sec')
                            dur_val = e.get('duration_sec')
                            start_str = f"{start_val:.3f}s" if start_val is not None else "N/A"
                            end_str = f"{(start_val + dur_val):.3f}s" if start_val is not None and dur_val is not None else "N/A"
                            dur_str = f"{dur_val:.3f}s" if dur_val is not None else "N/A"
                            preview_data.append([
                                i+1,
                                start_str,
                                end_str,
                                dur_str,
                                e.get('voice', 'Default'),
                                e.get('text', '')
                            ])
                            
                        return out_srt, f"✅ Successfully synced & saved {len(merged_lines)} lines to Active DB Project: '{existing_proj['name']}'. All voice mappings preserved!", preview_data
                    except Exception as e:
                        return None, f"❌ System Error syncing to active database project: {str(e)}", []
                        
                def validate_and_save_editor(content):
                    import os
                    import time
                    from tts_utils import parse_srt
                    
                    if not content or not content.strip():
                        return None, "❌ Error: Notepad content is empty. Write or paste SRT subtitles first.", []
                        
                    os.makedirs(OUTPUT_DIR, exist_ok=True)
                    out_srt = os.path.join(OUTPUT_DIR, f"edited_notepad_{int(time.time())}.srt")
                    
                    try:
                        with open(out_srt, "w", encoding="utf-8") as f:
                            f.write(content.strip() + "\n")
                            
                        entries = parse_srt(out_srt)
                        if not entries:
                            return None, "❌ Validation Error: Could not parse any valid subtitle blocks. Please ensure valid standard SRT formatting (Index, Timestamps '-->', Subtitle Text, followed by blank line).", []
                            
                        preview_data = []
                        for i, e in enumerate(entries[:15]):
                            start_val = e.get('start_sec')
                            dur_val = e.get('duration_sec')
                            
                            start_str = f"{start_val:.3f}s" if start_val is not None else "N/A"
                            end_str = f"{(start_val + dur_val):.3f}s" if start_val is not None and dur_val is not None else "N/A"
                            dur_str = f"{dur_val:.3f}s" if dur_val is not None else "N/A"
                            
                            preview_data.append([
                                i + 1,
                                start_str,
                                end_str,
                                dur_str,
                                "Default",
                                e['text']
                            ])

                            
                        return out_srt, f"✅ Successfully validated & saved! Parsed {len(entries)} subtitle blocks.", preview_data
                        
                    except Exception as e:
                        return None, f"❌ Validation/System Error: {str(e)}", []
                        
                srt_file_input.change(
                    fn=auto_load_srt_to_editor,
                    inputs=[srt_file_input],
                    outputs=[srt_editor_textbox],
                    queue=False
                )
                
                srt_editor_upload.change(
                    fn=load_direct_upload,
                    inputs=[srt_editor_upload],
                    outputs=[srt_editor_textbox, srt_editor_status_log],
                    queue=False
                )
                
                srt_editor_load_btn.click(
                    fn=manual_load_from_calibrator,
                    inputs=[srt_file_input],
                    outputs=[srt_editor_textbox, srt_editor_status_log],
                    queue=False
                )
                
                srt_editor_load_cal_btn.click(
                    fn=manual_load_from_calibrator_out,
                    inputs=[srt_file_output],
                    outputs=[srt_editor_textbox, srt_editor_status_log],
                    queue=False
                )
                
                srt_editor_save_btn.click(
                    fn=validate_and_save_editor,
                    inputs=[srt_editor_textbox],
                    outputs=[srt_editor_download, srt_editor_status_log, srt_editor_preview_table],
                    queue=False
                )
                
                srt_editor_load_db_btn.click(
                    fn=manual_load_from_db_project,
                    inputs=[],
                    outputs=[srt_editor_textbox, srt_editor_status_log, srt_editor_preview_table],
                    queue=False
                )

                
                srt_editor_save_db_btn.click(
                    fn=manual_save_to_db_project,
                    inputs=[srt_editor_textbox],
                    outputs=[srt_editor_download, srt_editor_status_log, srt_editor_preview_table],
                    queue=False
                )
                
                # Bind db_linker_popup toggle buttons
                open_db_sync_btn.click(
                    lambda: gr.update(visible=True),
                    None,
                    [db_linker_popup],
                    queue=False
                )
                close_db_linker_btn.click(
                    lambda: gr.update(visible=False),
                    None,
                    [db_linker_popup],
                    queue=False
                )

                btn_resolve_overlaps.click(
                    fn=assistant_resolve_overlaps,
                    inputs=[srt_editor_textbox],
                    outputs=[srt_editor_textbox, srt_editor_status_log],
                    queue=False
                )
                btn_calc_blanks.click(
                    fn=assistant_calculate_blanks,
                    inputs=[srt_editor_textbox],
                    outputs=[srt_editor_textbox, srt_editor_status_log],
                    queue=False
                )
                btn_rebalance.click(
                    fn=assistant_rebalance_splits,
                    inputs=[srt_editor_textbox],
                    outputs=[srt_editor_textbox, srt_editor_status_log],
                    queue=False
                )

    return {
        "f": f,
        "i": i,
        "interactive": interactive,
        "label": label,
        "line": line,
        "lines": lines,
        "queue": queue,
        "status": status,
        "text": text,
        "value": value,
    }
