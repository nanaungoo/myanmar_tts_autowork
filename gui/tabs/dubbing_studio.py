import gradio as gr

def build_dubbing_studio_tab(ctx):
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
    with gr.Tab("🎬 Dubbing Studio (နောက်ခံစကားပြောစတူဒီယို)"):
        gr.Markdown("### 🎬 Subtitle Assembly, Tuning & Mastering Studio\nAdjust vocal pitch and speed locally and master the final dubbed timeline package.")
        with gr.Row(visible=False):
            db_proj_list = gr.Dropdown(label="📂 Select Project", choices=db_upd.get("choices", []), scale=4, allow_custom_value=True)
            refresh_proj_btn = gr.Button("🔄", scale=0, min_width=50)
            db_del_btn = gr.Button("🗑️", scale=0, min_width=50, variant="stop")
            load_db_btn = gr.Button("🗄️ Load Project", variant="primary", scale=2)
        
        with gr.Accordion("📥 Manual Import (Legacy)", open=False):
            with gr.Row():
                srt_file = gr.File(label="Upload SRT", file_types=[".srt"], height=100)
                proj_file_q = gr.File(label="Load JSON", file_types=[".json"], height=100)
            
            with gr.Accordion("🚀 Bulk Prosody Linker", open=False, visible=False) as bulk_prosody_area:
                gr.Markdown("### 📂 Folder-to-Line Auto-Linker\nUpload multiple audio files (e.g. `1.wav`, `L2.mp3`). The system will match them to SRT lines automatically.")
                with gr.Row():
                    bulk_prosody_input = gr.File(label="Select Reference Clips", file_count="multiple", file_types=["audio"])
                    bulk_prosody_btn = gr.Button("🔗 Auto-Link to Lines", variant="primary")
                bulk_prosody_status = gr.Markdown("Ready.")
        
        studio_area = gr.Column(visible=False)
        with studio_area:
            gr.Markdown("### Step 1 — Local Vocal Multipliers (Offline DSP)")
            with gr.Row():
                with gr.Column(scale=2):
                    with gr.Group():
                        line_sel = gr.Dropdown(label="Select Line Number to Edit", choices=[], scale=2, allow_custom_value=True)
                        voice_sel = gr.Dropdown(label="Voice Assigned", choices=HYBRID_VOICES, value=HYBRID_VOICES[0], scale=2, interactive=True, allow_custom_value=True)
                        text_edit = gr.Textbox(label="Subtitles Text (Myanmar) - target modification", lines=2, placeholder="Script text...", scale=2)
                        persona_edit = gr.Textbox(label="🧠 Voice Persona", lines=2, placeholder="Describe persona...", scale=1, interactive=True)
                        as_spoken_preview = gr.Textbox(label="🎙️ As-Spoken Script (Read-Only)", lines=2, placeholder="Exact performance text...", scale=2, interactive=False)
                        ref_audio_studio = gr.Audio(label="🌉 Prosody Bridge (Original Voice Ref)", type="filepath", visible=False, interactive=False)
                        dubbed_audio_studio = gr.Audio(label="🔊 AI Generated Dubbed Voice Playback", type="filepath", interactive=False)
                        open_dsp_btn = gr.Button("🔧 Open Vocal DSP Tuning Panel", variant="secondary")
                
                with gr.Column(scale=3, visible=False) as dsp_tuning_popup:
                    with gr.Group():
                        gr.Markdown("#### 🎹 DSP Tuning Controls")
                        vocal_pitch_slider = gr.Slider(minimum=-12, maximum=12, step=1, value=0, label="Vocal Pitch Shift (semitones)")
                        vocal_speed_slider = gr.Slider(minimum=0.5, maximum=2.0, step=0.05, value=1.0, label="Local Time-Stretching (Speed multiplier)")
                        
                        # Placeholders for old sliders to preserve backward-compatibility with handlers
                        with gr.Group(visible=False):
                            start_sel = gr.Number(label="Start", value=0.0)
                            dur_sel = gr.Number(label="Dur", value=1.0)
                            pitch_sel = gr.Number(label="Pitch Legacy", value=0)
                            vol_sel = gr.Number(label="Vol Legacy", value=1.0)
                            minus_p_s = gr.Button("➖")
                            plus_p_s = gr.Button("➕")
                            minus_v_s = gr.Button("➖")
                            plus_v_s = gr.Button("➕")
                            mode_studio = gr.Radio(["Hybrid 🔀", "Online 🌐", "AI-Mode 🤖", "Offline 💾", "Espeak 🔊", "AI-First 🚀"], value="Hybrid 🔀", label="Synthesis Strategy")
                            engine_studio = gr.Radio(["Standard", "Optimized"], value="Standard", label="Local Engine (Offline Only)")
                            mode_info = gr.Markdown("🔀 Hybrid Strategy: Cloud first with Local fallback.")
                            strip_spk_check = gr.Checkbox(label="✂️ Strip Names", value=True)
                            safe_mode_check = gr.Checkbox(label="🛡️ Safe Text", value=True)
                            librosa_studio = gr.Checkbox(label="🎹 HQ Stretching", value=True)
                            no_scale_check = gr.Checkbox(label="🔕 Raw Length", value=False)
                            preview_btn = gr.Button("👂 Preview")
                            render_btn = gr.Button("🚀 RENDER")
                            legacy_assignment_ui = gr.Column()
                            ai_first_ui = gr.Column()

                        with gr.Row():
                            apply_btn = gr.Button("✅ Update Line Text", variant="secondary", scale=1)
                            apply_multipliers_btn = gr.Button("🔊 Apply Vocal Multiplier & Preview", variant="primary", scale=2)
                        with gr.Row():
                            regenerate_btn = gr.Button("🔄 Regenerate Selected Voice Segment", variant="primary", scale=2)
                        with gr.Row():
                            close_dsp_btn = gr.Button("❌ Close Tuning Panel", variant="secondary", scale=1)
                            reset_voice_btn = gr.Button("🔄 Reset Timeline Settings", scale=1)
                            export_srt_btn = gr.Button("📄 Export Subtitles (SRT)", scale=1)
            
            # Bind dsp_tuning_popup toggle clicks
            open_dsp_btn.click(
                lambda: gr.update(visible=True),
                None,
                [dsp_tuning_popup],
                queue=False
            )
            close_dsp_btn.click(
                lambda: gr.update(visible=False),
                None,
                [dsp_tuning_popup],
                queue=False
            )
            
            gr.Markdown("### Step 2 — Unified Dubbing Timeline Board")
            with gr.Group():
                srt_table = gr.Dataframe(
                    headers=["Line", "Start", "Dur", "Speed", "Pitch", "Vol", "Text", "As-Spoken", "Voice", "Scene"],
                    interactive=True,
                    label="Timeline Editor (Double-click to modify timing, text, or scene mappings directly!)"
                )
            
            gr.Markdown("### Step 3 — Timeline Editorial Tools")
            with gr.Group():
                with gr.Row():
                    apply_all_btn = gr.Button("✨ Apply Settings to ALL")
                    conform_studio_btn = gr.Button("✍️ Conform Subtitles to Voice", variant="primary")
                    auto_alt_btn = gr.Button("🔀 Alternate Speakers", visible=False)
                    auto_spk_btn = gr.Button("👤 Auto Speaker Detect", visible=False)
                with gr.Row():
                    save_proj_btn = gr.Button("💾 Save Project State", scale=2)
                    proj_out = gr.DownloadButton("📥 Download Timeline File", visible=False, scale=2)
            
            with gr.Accordion("🎬 Scene Grouper", open=False):
                gr.Markdown("Assign a specific Scene ID to a range of consecutive lines quickly.")
                with gr.Row():
                    grouper_start = gr.Number(label="Start Line", value=1, precision=0, scale=1)
                    grouper_end = gr.Number(label="End Line", value=5, precision=0, scale=1)
                    grouper_scene_id = gr.Textbox(label="Scene ID", placeholder="e.g. Scene_1", scale=2)
                    grouper_apply_btn = gr.Button("🎬 Group as Scene", variant="secondary", scale=1)
                grouper_status = gr.Markdown("Ready.")
                
            gr.Markdown("### Step 4 — Timeline Mastering")
            with gr.Group():
                with gr.Accordion("Audio Settings & Backing Tracks", open=False):
                    with gr.Row():
                        format_studio = gr.Radio(["WAV", "MP3"], value="WAV", label="Export Audio Format")
                        cinematic_blend = gr.Checkbox(label="Cinematic Blend Mode (Allow natural overlapping of lines, no strict cutting-off)", value=True)
                    with gr.Row():
                        bgm_studio = gr.File(label="Background Music (BGM)", height=100)
                        bgm_vol = gr.Slider(0.0, 1.0, 0.1, label="BGM Volume")
                with gr.Row():
                    compile_timeline_btn = gr.Button("🚀 COMPILE DUBBED MASTER MIXDOWN", variant="primary")
                studio_audio_out = gr.Audio(label="Dubbed Master Track Playback", type="filepath")

    return {
        "ai_first_ui": ai_first_ui,
        "apply_all_btn": apply_all_btn,
        "apply_btn": apply_btn,
        "apply_multipliers_btn": apply_multipliers_btn,
        "as_spoken_preview": as_spoken_preview,
        "auto_alt_btn": auto_alt_btn,
        "auto_spk_btn": auto_spk_btn,
        "bgm_studio": bgm_studio,
        "bgm_vol": bgm_vol,
        "bulk_prosody_area": bulk_prosody_area,
        "bulk_prosody_btn": bulk_prosody_btn,
        "bulk_prosody_input": bulk_prosody_input,
        "bulk_prosody_status": bulk_prosody_status,
        "cinematic_blend": cinematic_blend,
        "compile_timeline_btn": compile_timeline_btn,
        "conform_studio_btn": conform_studio_btn,
        "db_del_btn": db_del_btn,
        "db_proj_list": db_proj_list,
        "dubbed_audio_studio": dubbed_audio_studio,
        "dur_sel": dur_sel,
        "engine_studio": engine_studio,
        "export_srt_btn": export_srt_btn,
        "format_studio": format_studio,
        "grouper_apply_btn": grouper_apply_btn,
        "grouper_end": grouper_end,
        "grouper_scene_id": grouper_scene_id,
        "grouper_start": grouper_start,
        "grouper_status": grouper_status,
        "interactive": interactive,
        "label": label,
        "legacy_assignment_ui": legacy_assignment_ui,
        "librosa_studio": librosa_studio,
        "line_sel": line_sel,
        "load_db_btn": load_db_btn,
        "minus_p_s": minus_p_s,
        "minus_v_s": minus_v_s,
        "mode_info": mode_info,
        "mode_studio": mode_studio,
        "no_scale_check": no_scale_check,
        "persona_edit": persona_edit,
        "pitch_sel": pitch_sel,
        "plus_p_s": plus_p_s,
        "plus_v_s": plus_v_s,
        "preview_btn": preview_btn,
        "proj_file_q": proj_file_q,
        "proj_out": proj_out,
        "queue": queue,
        "ref_audio_studio": ref_audio_studio,
        "refresh_proj_btn": refresh_proj_btn,
        "regenerate_btn": regenerate_btn,
        "render_btn": render_btn,
        "reset_voice_btn": reset_voice_btn,
        "safe_mode_check": safe_mode_check,
        "save_proj_btn": save_proj_btn,
        "srt_file": srt_file,
        "srt_table": srt_table,
        "start_sel": start_sel,
        "strip_spk_check": strip_spk_check,
        "studio_area": studio_area,
        "studio_audio_out": studio_audio_out,
        "text_edit": text_edit,
        "vocal_pitch_slider": vocal_pitch_slider,
        "vocal_speed_slider": vocal_speed_slider,
        "voice_sel": voice_sel,
        "vol_sel": vol_sel,
    }
