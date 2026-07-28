import gradio as gr
import os
import time
from tts_utils import OUTPUT_DIR

def build_transcriber_tab(ctx):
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
    with gr.Tab("🎤 Transcriber (အသံမှစာသားပြောင်းစနစ်)"):
        with gr.Accordion("📂 Resume Project from Database", open=False, visible=False):
            with gr.Row():
                t_proj_list = gr.Dropdown(label="Select Project", choices=db_upd.get("choices", []), scale=3, allow_custom_value=True)
                t_refresh_btn = gr.Button("🔄", scale=0, min_width=50)
                t_del_btn = gr.Button("🗑️", scale=0, min_width=50, variant="stop")
                t_load_btn = gr.Button("🗄️ Load to Studio", variant="primary", scale=1)
        gr.Markdown("### 🎤 Audio/Video → SRT Generator")

        with gr.Row():
            with gr.Column(scale=2):
                with gr.Group():
                    txc_file = gr.File(label="Upload Media (MP4, MKV, WAV, MP3)", file_types=[".mp4", ".mkv", ".wav", ".mp3", ".m4a"])
                    cobalt_toggle_btn = gr.Button("🌐 Import Media from Web Link (YouTube/TikTok/etc.)", variant="secondary")
                    
                    with gr.Group(visible=False) as cobalt_popup:
                        gr.Markdown("### 📥 Import Media from Web Link")
                        gr.Markdown("YouTube, TikTok, Facebook, Twitter, SoundCloud စသည့် လင့်ခ်များမှ ဗီဒီယို သို့မဟုတ် အသံဖိုင်များကို တိုက်ရိုက် ဒေါင်းလုဒ်လုပ်ကာ Ingest ပြုလုပ်နိုင်ပါသည်။")
                        with gr.Row():
                            cobalt_url_input = gr.Textbox(
                                label="🌐 ဗီဒီယို / အသံ လင့်ခ် (Video / Audio Link)", 
                                placeholder="https://www.youtube.com/watch?v=..."
                            )
                            cobalt_api_setting = gr.Textbox(
                                label="Cobalt Service API Node", 
                                value="https://api.dl.woof.monster", 
                                placeholder="https://api.dl.woof.monster",
                                info="Local Docker သို့မဟုတ် Public Cobalt server ကို သတ်မှတ်ပါ"
                            )
                        with gr.Row():
                            cobalt_media_type = gr.Radio(
                                choices=[("အသံသီးသန့် (WAV)", "audio"), ("ဗီဒီယို (MP4)", "video")], 
                                value="audio", 
                                label="ဒေါင်းလုဒ် ရယူမည့် အမျိုးအစား (Download Type)"
                            )
                            with gr.Row():
                                cobalt_download_btn = gr.Button("📥 Ingest Web Media", variant="primary")
                                close_cobalt_btn = gr.Button("❌ Close Ingestor", variant="secondary")
                        cobalt_download_status = gr.Markdown("Ready to ingest.")

            with gr.Column(scale=1):
                with gr.Group():
                    gr.Markdown("#### ⚙️ Ingestion & STT Configuration")
                    txc_lang = gr.Dropdown(
                        label="Source Language",
                        choices=[("English (en)", "en"), ("Chinese (cn)", "cn"), ("French (fr)", "fr")],
                        value="en"
                    )
                    txc_engine = gr.Radio(["vosk", "whisper", "sherpa-onnx"], value="vosk", label="STT Engine Strategy")
                    txc_vosk_model = gr.Dropdown(
                        label="Vosk Model Configuration (မော်ဒယ်ဗားရှင်း)",
                        choices=[
                            ("Small (~40MB - Fast/Mobile)", "vosk-model-small-en-us-0.15"),
                            ("Large (~1.8GB - Accurate/Desktop)", "vosk-model-en-us-0.22")
                        ],
                        value="vosk-model-small-en-us-0.15",
                        visible=True,
                        info="Select larger model for higher accuracy (requires more RAM)."
                    )
                    txc_whisper_model = gr.Dropdown(
                        label="Whisper Model Configuration (မော်ဒယ်ဗားရှင်း)",
                        choices=[
                            ("Tiny (~150MB)", "openai/whisper-tiny"),
                            ("Base (~290MB)", "openai/whisper-base"),
                            ("Small (~960MB)", "openai/whisper-small"),
                            ("Medium (~3.0GB)", "openai/whisper-medium")
                        ],
                        value="openai/whisper-tiny",
                        visible=False,
                        info="Select larger models for higher accuracy (requires more RAM)."
                    )
                    txc_sherpa_model = gr.Dropdown(
                        label="Sherpa-ONNX Model Configuration",
                        choices=[
                            ("Nemotron Speech (en-US) - INT8", "csukuangfj/sherpa-onnx-nemotron-speech-streaming-en-0.6b-int8-2026-01-14"),
                            ("SenseVoice (Multilingual) - INT8", "csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17")
                        ],
                        value="csukuangfj/sherpa-onnx-nemotron-speech-streaming-en-0.6b-int8-2026-01-14",
                        visible=False,
                        info="Select INT8 optimized conformer models for offline CPU inference."
                    )
                    
                    def update_engine_ui(engine):
                        return (
                            gr.update(visible=(engine == "vosk")), 
                            gr.update(visible=(engine == "whisper")),
                            gr.update(visible=(engine == "sherpa-onnx"))
                        )
                        
                    txc_engine.change(
                        fn=update_engine_ui,
                        inputs=[txc_engine],
                        outputs=[txc_vosk_model, txc_whisper_model, txc_sherpa_model],
                        queue=False
                    )

                    def update_vosk_choices(lang):
                        if lang == "en":
                            choices = [
                                ("Small (~40MB - Fast/Mobile)", "vosk-model-small-en-us-0.15"),
                                ("Large (~1.8GB - Accurate/Desktop)", "vosk-model-en-us-0.22")
                            ]
                            value = "vosk-model-small-en-us-0.15"
                        elif lang == "cn":
                            choices = [
                                ("Small (~42MB)", "vosk-model-small-cn-0.22"),
                                ("Large (~1.3GB)", "vosk-model-cn-0.22")
                            ]
                            value = "vosk-model-small-cn-0.22"
                        elif lang == "fr":
                            choices = [
                                ("Small (~39MB)", "vosk-model-small-fr-0.22"),
                                ("Large (~1.4GB)", "vosk-model-fr-0.22")
                            ]
                            value = "vosk-model-small-fr-0.22"
                        else:
                            choices = []
                            value = None
                        return gr.update(choices=choices, value=value)

                    txc_lang.change(
                        fn=update_vosk_choices,
                        inputs=[txc_lang],
                        outputs=[txc_vosk_model],
                        queue=False
                    )
                    
                    with gr.Accordion("⚙️ Advanced Segmentation Settings", open=False):
                        txc_gap_threshold = gr.Slider(
                            minimum=0.3, maximum=3.0, value=0.8, step=0.1,
                            label="Silence Gap Threshold (seconds)",
                            info="Splits sentences when silence exceeds this duration."
                        )
                        txc_max_words = gr.Slider(
                            minimum=5, maximum=50, value=15, step=1,
                            label="Max Words per Segment",
                            info="Forces a split when a segment reaches this length."
                        )
                    txc_btn = gr.Button("🎤 START TRANSCRIPTION", variant="primary")
                    txc_status = gr.Markdown("Upload a file and click Start.")

        def ingest_via_cobalt(url, api_node, media_type, progress=gr.Progress()):
            try:
                import os
                from tts_cobalt import CobaltDownloader
                downloader = CobaltDownloader(api_url=api_node)
                
                # Determine paths
                cache_dir = os.path.join(OUTPUT_DIR, "cache")
                is_audio = (media_type == "audio")
                
                def update_gradio_progress(pct, text):
                    progress(pct, desc=text)
                    
                success, result_path = downloader.download_media(
                    media_url=url,
                    output_dir=cache_dir,
                    is_audio_only=is_audio,
                    audio_format="wav",
                    progress_callback=update_gradio_progress
                )
                
                if success:
                    return result_path, f"### ✅ Ingestion Complete!\nSaved locally to: `{os.path.basename(result_path)}`\nFile is loaded below. You can now select your language and click 'START TRANSCRIPTION'!"
                else:
                    return None, f"### ❌ Ingestion Failed!\nError: {result_path}"
                    
            except Exception as e:
                return None, f"### ❌ Client Execution Error!\nDetails: {str(e)}"

        cobalt_download_btn.click(
            fn=ingest_via_cobalt,
            inputs=[cobalt_url_input, cobalt_api_setting, cobalt_media_type],
            outputs=[txc_file, cobalt_download_status]
        )
        
        # Bind cobalt_popup toggle buttons
        cobalt_toggle_btn.click(
            lambda: gr.update(visible=True),
            None,
            [cobalt_popup],
            queue=False
        )
        close_cobalt_btn.click(
            lambda: gr.update(visible=False),
            None,
            [cobalt_popup],
            queue=False
        )
        
        txc_area = gr.Column(visible=True)
        with txc_area:
            with gr.Group():
                txc_table = gr.Dataframe(headers=["Line", "Start", "Dur", "Transcription"], interactive=True)
                txc_save_btn = gr.Button("💾 Save Edits to DB", variant="secondary")

            with gr.Accordion("📝 SRT Fine-Tuning Editor (Add/Delete/Split lines with full ref_audio re-slicing)", open=False):
                gr.Markdown(
                    "Edit the SRT content below — you can **add new lines**, **delete lines**, or **adjust timing**. "
                    "Click **💾 Save & Re-slice Audio** to re-slice the original source audio for every line, "
                    "so ALL lines (including new ones) get a valid reference audio clip for AI dubbing.\n\n"
                    "> ⚠️ **Important:** The source media file must still be loaded above (or the project must be connected via Workspace). "
                    "New lines whose timing falls in silence gaps will get a silence clip — use real speech timestamps for best results."
                )
                with gr.Group():
                    txc_srt_editor = gr.Textbox(
                        label="📝 SRT Content Editor",
                        lines=20,
                        max_lines=40,
                        placeholder="Click '📤 Load Transcription to Editor' to populate this notepad...",
                        interactive=True
                    )
                    txc_srt_diff_html = gr.HTML(visible=False)
                    txc_srt_history = gr.State([])
                    txc_srt_original = gr.State("")
                    txc_srt_diff_active = gr.State(False)
                    with gr.Row():
                        txc_srt_load_btn = gr.Button("📤 Load Transcription", variant="secondary")
                        txc_srt_save_btn = gr.Button("💾 Save & Re-slice Audio", variant="primary")
                        txc_srt_undo_btn = gr.Button("↩️ Undo", variant="secondary")
                        txc_srt_toggle_diff_btn = gr.Button("🔍 Toggle Diff View", variant="secondary")
                    
                    with gr.Accordion("⚡ SRT Assistant Tools (Auto-fix timing issues)", open=False):
                        with gr.Row():
                            txc_srt_resolve_btn = gr.Button("🎯 Auto-Resolve Overlaps", variant="secondary")
                            txc_srt_blanks_btn = gr.Button("⏳ Auto-Calculate Blank Durations", variant="secondary")
                            txc_srt_rebalance_btn = gr.Button("⚖️ Proportional Re-balance", variant="secondary")
                            txc_srt_autofix_btn = gr.Button("🪄 Auto-Fix Orphaned Lines", variant="primary")
                            
                    txc_srt_status = gr.Markdown("Ready. Load the transcription first.")

                gr.Markdown("### 👀 Preview (First 15 Lines After Save)")
                txc_srt_preview = gr.Dataframe(
                    headers=["Line", "Start (s)", "End (s)", "Dur (s)", "Has Ref Audio", "Transcription"],
                    interactive=False,
                    label="Re-sliced Lines Preview"
                )

        # ── SRT Fine-Tuning Editor: Handler Functions ──────────────────

        def _push_history(content, history):
            if history is None:
                history = []
            if not history or history[-1] != content:
                history.append(content)
            if len(history) > 50:
                history = history[-50:]
            return history

        def _pop_history(current_content, history):
            if history is None:
                history = []
            if not history:
                return current_content, history, "⚠️ No history to undo."
            if history[-1] == current_content:
                history.pop()
            if not history:
                return current_content, history, "⚠️ Reached oldest state."
            prev = history.pop()
            return prev, history, "↩️ Undid last change."

        def txc_srt_load_editor(current_content, history):
            """Load current DB base state lines into the SRT notepad as raw SRT text."""
            if current_content:
                history = _push_history(current_content, history)
            if not service.current_project_id:
                return "", "⚠️ No active project. Connect a workspace or run transcription first.", history, ""
            try:
                from tts_utils import seconds_to_timestamp
                proj = service.db.load_project(service.current_project_id, 'base')
                if not proj or not proj.get("lines"):
                    return "", "⚠️ No lines found in the active project.", history, ""
                lines_str = []
                for i, line in enumerate(proj["lines"]):
                    start = seconds_to_timestamp(line['start_sec'])
                    end = seconds_to_timestamp(line['start_sec'] + line['duration_sec'])
                    lines_str.append(f"{i+1}\n{start} --> {end}\n{line.get('text', '')}\n\n")
                content = "".join(lines_str)
                return content, f"✅ Loaded {len(proj['lines'])} lines into editor.", history, content
            except Exception as e:
                return "", f"❌ Error loading: {str(e)}", history, ""

        def txc_srt_toggle_diff(current_text, original_text, is_diff_visible):
            import difflib
            if is_diff_visible:
                return gr.update(visible=True), gr.update(visible=False), False, "👀 Diff View closed."
            if original_text is None: original_text = ""
            if current_text is None: current_text = ""
            diff = difflib.HtmlDiff().make_table(
                original_text.splitlines(),
                current_text.splitlines(),
                fromdesc="Original Loaded SRT",
                todesc="Current Edited SRT",
                context=True,
                numlines=3
            )
            styled_diff = f"""
            <div style='background-color: #1e1e1e; color: #d4d4d4; padding: 10px; border-radius: 5px; overflow-x: auto; font-family: monospace; max-height: 500px;'>
                <style>
                    table.diff {{font-family:Courier; border:medium; width: 100%; border-collapse: collapse;}}
                    .diff_header {{background-color:#2d2d2d; color:#858585; padding: 2px 5px;}}
                    td.diff_header {{text-align:right}}
                    .diff_next {{background-color:#2d2d2d}}
                    .diff_add {{background-color:#1e3a1e; color:#4caf50;}}
                    .diff_chg {{background-color:#3a3a1e; color:#ffeb3b;}}
                    .diff_sub {{background-color:#3a1e1e; color:#f44336;}}
                    td {{padding: 2px 5px;}}
                </style>
                {diff}
            </div>
            """
            return gr.update(visible=False), gr.update(visible=True, value=styled_diff), True, "🔍 Showing Diff View. Click toggle again to edit."

        def txc_srt_save_and_reslice(content, source_file_obj, history):
            """
            Parse edited SRT, re-slice the source audio for EVERY line (including new ones),
            and save all DB states with proper ref_audio paths.
            """
            if not service.current_project_id:
                return content, "❌ No active project. Connect a workspace first.", [], history

            if not content or not content.strip():
                return content, "❌ Editor is empty. Load transcription first.", [], history
                
            # Auto-fix orphaned lines before saving
            content, autofix_msg, history = txc_srt_autofix_orphans(content, history)

            # Resolve source audio path from uploaded file or DB project record
            audio_path = None
            if source_file_obj:
                if hasattr(source_file_obj, "name"):
                    audio_path = source_file_obj.name
                elif isinstance(source_file_obj, dict) and "name" in source_file_obj:
                    audio_path = source_file_obj["name"]
                else:
                    audio_path = str(source_file_obj)

            if not audio_path or not os.path.exists(audio_path):
                # Try falling back to the project's stored source_file
                try:
                    proj_check = service.db.load_project(service.current_project_id, 'base')
                    stored = proj_check.get("source_file", "") if proj_check else ""
                    if stored and os.path.exists(stored):
                        audio_path = stored
                except Exception:
                    pass

            if not audio_path or not os.path.exists(audio_path):
                return content, "❌ Source audio file not found. Please upload the original media file above first.", [], history

            try:
                from tts_utils import parse_srt, seconds_to_timestamp
                from pydub import AudioSegment

                # Write temp SRT
                os.makedirs(OUTPUT_DIR, exist_ok=True)
                tmp_srt = os.path.join(OUTPUT_DIR, f"txc_edit_{int(time.time())}.srt")
                with open(tmp_srt, "w", encoding="utf-8") as f:
                    f.write(content.strip() + "\n")

                parsed_lines = parse_srt(tmp_srt)
                if not parsed_lines:
                    return content, "❌ Could not parse any valid SRT blocks. Check the format.", [], history

                # Load source audio once
                source_audio = AudioSegment.from_file(audio_path)
                source_duration_ms = len(source_audio)

                # Prepare output dir for new ref clips
                clips_dir = os.path.join(
                    OUTPUT_DIR,
                    f"prosody_clips_{service.current_project_id}_edit"
                )
                os.makedirs(clips_dir, exist_ok=True)

                # Load existing base lines to preserve voice/persona metadata
                existing_proj = service.db.load_project(service.current_project_id, 'base')
                existing_lines = existing_proj.get("lines", []) if existing_proj else []

                merged_lines = []
                preview_data = []
                resliced_count = 0
                used_indices = set()

                for i, parsed in enumerate(parsed_lines):
                    start_ms = int(parsed['start_sec'] * 1000)
                    end_ms   = int((parsed['start_sec'] + parsed['duration_sec']) * 1000)

                    # Clamp to source duration
                    start_ms = max(0, min(start_ms, source_duration_ms))
                    end_ms   = max(start_ms + 10, min(end_ms, source_duration_ms))

                    # Slice audio
                    clip = source_audio[start_ms:end_ms]
                    clip_path = os.path.join(clips_dir, f"ref_clip_{i:04d}.wav")
                    clip.export(clip_path, format="wav")
                    resliced_count += 1

                    # Build merged line: preserve metadata from existing line by matching start_sec
                    best_match_idx = -1
                    min_diff = 1.0
                    for ei, ex_line in enumerate(existing_lines):
                        if ei in used_indices: continue
                        diff = abs(ex_line['start_sec'] - parsed['start_sec'])
                        if diff < min_diff:
                            min_diff = diff
                            best_match_idx = ei
                            
                    if best_match_idx != -1:
                        line = existing_lines[best_match_idx].copy()
                        used_indices.add(best_match_idx)
                    else:
                        line = {
                            'voice': ONLINE_VOICES[0] if ONLINE_VOICES else "",
                            'pitch': 0,
                            'volume': 1.0,
                            'scene_id': "",
                            'persona': "",
                            'speed': 1.0,
                            'as_spoken_text': ""
                        }

                    line['start_sec']    = parsed['start_sec']
                    line['duration_sec'] = parsed['duration_sec']
                    line['text']         = parsed['text']
                    line['source_text']  = parsed['text']
                    line['ref_audio']    = clip_path
                    line['line_index']   = i
                    merged_lines.append(line)

                    if i < 15:
                        preview_data.append([
                            i + 1,
                            f"{parsed['start_sec']:.3f}s",
                            f"{(parsed['start_sec'] + parsed['duration_sec']):.3f}s",
                            f"{parsed['duration_sec']:.3f}s",
                            "✅" if os.path.exists(clip_path) else "❌",
                            parsed['text']
                        ])

                # Save to ALL DB states
                for ctx in ['base', 'translation', 'ai_first', 'standard', 'dubbing']:
                    branch = service.db.load_project(service.current_project_id, ctx)
                    if ctx == 'base' or not branch:
                        # For base (or missing branch), use merged_lines directly
                        service.db.save_project_state(service.current_project_id, merged_lines, ctx)
                    else:
                        # For downstream branches: update timing, text, ref_audio
                        b_lines = branch.get("lines", [])
                        for i2, ml in enumerate(merged_lines):
                            if i2 < len(b_lines):
                                b_lines[i2]['start_sec']   = ml['start_sec']
                                b_lines[i2]['duration_sec'] = ml['duration_sec']
                                b_lines[i2]['ref_audio']   = ml['ref_audio']
                                b_lines[i2]['text']        = ml['text']
                                b_lines[i2]['source_text'] = ml['source_text']
                            else:
                                # New line — append with full metadata
                                b_lines.append(ml.copy())
                        # Trim if lines were deleted
                        b_lines = b_lines[:len(merged_lines)]
                        service.db.save_project_state(service.current_project_id, b_lines, ctx)

                # Update txc_table too so UI reflects the new lines
                status_msg = (
                    f"✅ Saved {len(merged_lines)} lines | "
                    f"Re-sliced {resliced_count} audio clips | "
                    f"All DB states updated."
                )
                if "Auto-fixed" in autofix_msg:
                    status_msg = autofix_msg + " | " + status_msg
                    
                return content, status_msg, preview_data, history

            except Exception as e:
                import traceback
                traceback.print_exc()
                return content, f"❌ Error: {str(e)}", [], history

        # ── Wire up assistant tools (reuse the same algos from SRT Processing notepad) ──
        def _txc_srt_parse(text):
            import re
            from tts_utils import timestamp_to_seconds
            blocks = text.strip().split("\n\n")
            entries = []
            RE_TS = re.compile(r"(\d{2}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,.]\d{3})")
            for block in blocks:
                lines_b = block.strip().split("\n")
                if len(lines_b) < 2: continue
                m = RE_TS.search(lines_b[0])
                text_start = 1
                if not m and len(lines_b) >= 2:
                    m = RE_TS.search(lines_b[1])
                    text_start = 2
                if not m: continue
                start_sec = timestamp_to_seconds(m.group(1))
                end_sec   = timestamp_to_seconds(m.group(2))
                raw_text  = " ".join(lines_b[text_start:])
                entries.append({"start_sec": start_sec, "end_sec": end_sec,
                                "duration_sec": end_sec - start_sec, "text": raw_text.strip()})
            return entries

        def _txc_srt_write(entries):
            from tts_utils import seconds_to_timestamp
            out = []
            for i, e in enumerate(entries):
                out.append(str(i + 1))
                out.append(f"{seconds_to_timestamp(e['start_sec'])} --> {seconds_to_timestamp(e['start_sec'] + e['duration_sec'])}")
                out.append(e['text'])
                out.append("")
            return "\n".join(out)

        def txc_srt_resolve_overlaps(content, history):
            history = _push_history(content, history)
            if not content or not content.strip(): return content, "⚠️ Empty.", history
            try:
                entries = _txc_srt_parse(content)
                if not entries: return content, "⚠️ No valid blocks found.", history
                entries.sort(key=lambda x: x["start_sec"])
                count = 0
                for i in range(1, len(entries)):
                    prev, curr = entries[i-1], entries[i]
                    if curr["start_sec"] < prev["start_sec"] + prev["duration_sec"]:
                        target_end = curr["start_sec"] - 0.05
                        if target_end > prev["start_sec"]:
                            prev["duration_sec"] = round(target_end - prev["start_sec"], 3)
                        else:
                            curr["start_sec"] = round(prev["start_sec"] + prev["duration_sec"] + 0.05, 3)
                            curr["end_sec"]   = curr["start_sec"] + curr["duration_sec"]
                        count += 1
                return _txc_srt_write(entries), f"✅ Resolved {count} overlaps.", history
            except Exception as e:
                return content, f"❌ Error: {e}", history

        def txc_srt_autofix_orphans(content, history):
            history = _push_history(content, history)
            if not content or not content.strip(): return content, "⚠️ Empty.", history
            try:
                import re
                from tts_utils import timestamp_to_seconds, seconds_to_timestamp
                
                blocks = content.strip().split('\n\n')
                RE_TS = re.compile(r"(\d{2}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,.]\d{3})")
                
                entries = []
                fixed_count = 0
                
                for block in blocks:
                    lines = block.strip().split('\n')
                    if not lines: continue
                    
                    m = None
                    if len(lines) >= 2:
                        m = RE_TS.search(lines[1])
                    elif len(lines) >= 1:
                        m = RE_TS.search(lines[0])
                        
                    if m:
                        start_sec = timestamp_to_seconds(m.group(1))
                        end_sec = timestamp_to_seconds(m.group(2))
                        
                        text_lines = []
                        for line in lines:
                            if RE_TS.search(line) or line.strip().isdigit():
                                continue
                            text_lines.append(line)
                        
                        entries.append({
                            "start_sec": start_sec,
                            "end_sec": end_sec,
                            "duration_sec": end_sec - start_sec,
                            "text": "\n".join(text_lines).strip()
                        })
                    else:
                        if entries:
                            prev = entries[-1]
                            orphan_text = "\n".join(lines).strip()
                            if not orphan_text: continue
                            
                            prev_text = prev["text"]
                            total_dur = prev["duration_sec"]
                            
                            char_count_prev = max(1, len(prev_text.replace(" ", "").replace("\n", "")))
                            char_count_orphan = max(1, len(orphan_text.replace(" ", "").replace("\n", "")))
                            total_chars = char_count_prev + char_count_orphan
                            
                            dur_prev = round(total_dur * (char_count_prev / total_chars), 3)
                            dur_orphan = round(total_dur * (char_count_orphan / total_chars), 3)
                            
                            prev["duration_sec"] = dur_prev
                            prev["end_sec"] = prev["start_sec"] + dur_prev
                            
                            entries.append({
                                "start_sec": prev["end_sec"],
                                "end_sec": prev["end_sec"] + dur_orphan,
                                "duration_sec": dur_orphan,
                                "text": orphan_text
                            })
                            fixed_count += 1
                            
                out = []
                for i, e in enumerate(entries):
                    out.append(str(i + 1))
                    start_str = seconds_to_timestamp(e["start_sec"])
                    end_str = seconds_to_timestamp(e["end_sec"])
                    out.append(f"{start_str} --> {end_str}")
                    out.append(e["text"])
                    out.append("")
                    
                if fixed_count > 0:
                    return "\n".join(out), f"✅ Auto-fixed and proportioned {fixed_count} orphaned lines.", history
                else:
                    return content, "✅ No orphaned lines found.", history
            except Exception as e:
                import traceback
                traceback.print_exc()
                return content, f"❌ Error: {e}", history

        def txc_srt_calc_blanks(content, history):
            history = _push_history(content, history)
            if not content or not content.strip(): return content, "⚠️ Empty.", history
            try:
                entries = _txc_srt_parse(content)
                if not entries: return content, "⚠️ No valid blocks found.", history
                count = 0
                for i, curr in enumerate(entries):
                    if (curr["start_sec"] == 0.0 and curr["duration_sec"] == 0.0) or curr["duration_sec"] <= 0.05:
                        chars = max(1, len("".join(curr["text"].split())))
                        est   = max(1.5, round(chars / 14.0, 3))
                        curr["start_sec"]   = 0.0 if i == 0 else round(entries[i-1]["start_sec"] + entries[i-1]["duration_sec"] + 0.3, 3)
                        curr["duration_sec"] = est
                        curr["end_sec"]     = curr["start_sec"] + est
                        count += 1
                return _txc_srt_write(entries), f"✅ Calculated {count} blank durations.", history
            except Exception as e:
                return content, f"❌ Error: {e}", history

        def txc_srt_rebalance(content, history):
            history = _push_history(content, history)
            if not content or not content.strip(): return content, "⚠️ Empty.", history
            try:
                entries = _txc_srt_parse(content)
                if len(entries) < 2: return content, "⚠️ Need at least 2 entries.", history
                count = 0; i = 0; new_entries = []
                while i < len(entries):
                    group = [entries[i]]; j = i + 1
                    while j < len(entries) and abs(entries[j]["start_sec"] - entries[i]["start_sec"]) < 0.05 and abs(entries[j]["end_sec"] - entries[i]["end_sec"]) < 0.05:
                        group.append(entries[j]); j += 1
                    if len(group) > 1:
                        total_dur = group[0]["end_sec"] - group[0]["start_sec"]
                        chars = [max(1, len("".join(g["text"].split()))) for g in group]
                        total_c = sum(chars); cur = group[0]["start_sec"]
                        for idx2, g in enumerate(group):
                            g["start_sec"]   = round(cur, 3)
                            g["duration_sec"] = round((chars[idx2] / total_c) * total_dur, 3)
                            g["end_sec"]     = g["start_sec"] + g["duration_sec"]
                            cur = g["end_sec"]; count += 1
                    new_entries.extend(group); i = j
                return _txc_srt_write(new_entries), f"✅ Re-balanced {count} entries.", history
            except Exception as e:
                return content, f"❌ Error: {e}", history

        # ── Event bindings for the Fine-Tuning Editor ──
        txc_srt_editor.blur(
            fn=_push_history,
            inputs=[txc_srt_editor, txc_srt_history],
            outputs=[txc_srt_history],
            queue=False
        )
        
        txc_srt_undo_btn.click(
            fn=_pop_history,
            inputs=[txc_srt_editor, txc_srt_history],
            outputs=[txc_srt_editor, txc_srt_history, txc_srt_status],
            queue=False
        )

        txc_srt_load_btn.click(
            fn=txc_srt_load_editor,
            inputs=[txc_srt_editor, txc_srt_history],
            outputs=[txc_srt_editor, txc_srt_status, txc_srt_history, txc_srt_original],
            queue=False
        )
        
        txc_srt_toggle_diff_btn.click(
            fn=txc_srt_toggle_diff,
            inputs=[txc_srt_editor, txc_srt_original, txc_srt_diff_active],
            outputs=[txc_srt_editor, txc_srt_diff_html, txc_srt_diff_active, txc_srt_status],
            queue=False
        )
        txc_srt_save_btn.click(
            fn=txc_srt_save_and_reslice,
            inputs=[txc_srt_editor, txc_file, txc_srt_history],
            outputs=[txc_srt_editor, txc_srt_status, txc_srt_preview, txc_srt_history]
        )
        txc_srt_autofix_btn.click(
            fn=txc_srt_autofix_orphans,
            inputs=[txc_srt_editor, txc_srt_history],
            outputs=[txc_srt_editor, txc_srt_status, txc_srt_history],
            queue=False
        )
        txc_srt_resolve_btn.click(
            fn=txc_srt_resolve_overlaps,
            inputs=[txc_srt_editor, txc_srt_history],
            outputs=[txc_srt_editor, txc_srt_status, txc_srt_history],
            queue=False
        )
        txc_srt_blanks_btn.click(
            fn=txc_srt_calc_blanks,
            inputs=[txc_srt_editor, txc_srt_history],
            outputs=[txc_srt_editor, txc_srt_status, txc_srt_history],
            queue=False
        )
        txc_srt_rebalance_btn.click(
            fn=txc_srt_rebalance,
            inputs=[txc_srt_editor, txc_srt_history],
            outputs=[txc_srt_editor, txc_srt_status, txc_srt_history],
            queue=False
        )

    return {
        "t_del_btn": t_del_btn,
        "t_load_btn": t_load_btn,
        "t_proj_list": t_proj_list,
        "t_refresh_btn": t_refresh_btn,
        "txc_area": txc_area,
        "txc_btn": txc_btn,
        "txc_engine": txc_engine,
        "txc_file": txc_file,
        "txc_gap_threshold": txc_gap_threshold,
        "txc_lang": txc_lang,
        "txc_max_words": txc_max_words,
        "txc_save_btn": txc_save_btn,
        "txc_status": txc_status,
        "txc_table": txc_table,
        "txc_vosk_model": txc_vosk_model,
        "txc_whisper_model": txc_whisper_model,
        "txc_sherpa_model": txc_sherpa_model,
    }
