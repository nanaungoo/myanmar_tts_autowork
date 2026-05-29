import gradio as gr

def build_ai_auto_tab(ctx):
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
    with gr.Tab("🚀 AI-Auto (AI အလိုအလျောက်စနစ်)"):
        gr.Markdown("### 🚀 AI-First Multimodal Dubbing Studio\nZero-Typing character casting and automated speech synthesis powered by Gemini Live SDK.")
        with gr.Row(visible=False):
            aia_proj_list = gr.Dropdown(label="📂 Select AI-Auto Project", choices=db_upd.get("choices", []), scale=3, allow_custom_value=True)
            refresh_aia_btn = gr.Button("🔄", scale=0, min_width=50)
            aia_del_btn = gr.Button("🗑️", scale=0, min_width=50, variant="stop")
            load_aia_btn = gr.Button("📂 Load to AI-Auto Studio", variant="primary", scale=2)
        
        aia_studio_area = gr.Column(visible=False)
        with aia_studio_area:
            gr.Markdown("### Step 1 — AI Speaker Discovery & Auto-Casting")
            with gr.Group():
                gr.Markdown("First, let Gemini analyze the subtitle script file to dynamically scan and identify all speaking actors, gender categories, and suggest appropriate voice personas.")
                ai_actor_scan_btn = gr.Button("🎭 Scan Subtitles & Auto-Map Actors", variant="primary")
            
            # --- 👤 AI Discovered Actors Proposal Board ---
            with gr.Group(visible=False) as ai_proposal_popup:
                gr.Markdown("### 👤 AI Discovered Actors Proposal")
                gr.Markdown("Gemini has scanned your script and identified the following speakers and vocal personas. You can edit their names, genders, suggested voices, or personas directly in the table below before registering.")
                ai_proposal_table = gr.Dataframe(
                    headers=["Name", "Gender", "Suggested Voice", "Persona", "Line Indices"],
                    interactive=True,
                    label="Proposed Actor Board (Double-click cells to modify name, gender, voice, or persona)"
                )
                # ── Inline Voice Audition & Quick Apply ──
                with gr.Group():
                    gr.Markdown("#### 🎙️ Audition a Voice & Apply to Selected Row")
                    gr.Markdown("Select a row in the table above, then press a voice button to hear a sample. Click **🎯 Apply Voice to Row** to inject that voice into the selected row's _Suggested Voice_ column.")
                    with gr.Row():
                        proposal_btn_aoede  = gr.Button("🔊 Aoede (F)",  variant="secondary", size="sm")
                        proposal_btn_kore   = gr.Button("🔊 Kore (F)",   variant="secondary", size="sm")
                        proposal_btn_puck   = gr.Button("🔊 Puck (M)",   variant="secondary", size="sm")
                        proposal_btn_charon = gr.Button("🔊 Charon (M)", variant="secondary", size="sm")
                        proposal_btn_fenrir = gr.Button("🔊 Fenrir (M)", variant="secondary", size="sm")
                        proposal_apply_voice_btn = gr.Button("🎯 Apply Voice to Row", variant="primary", size="sm")
                    with gr.Row():
                        proposal_audition_voice  = gr.State("Aoede")
                        proposal_selected_row    = gr.Number(value=-1, visible=False)
                        proposal_audition_player = gr.Audio(label="Voice Preview", interactive=False, visible=False, type="filepath", autoplay=True)
                    proposal_audition_status = gr.Markdown("▶ Select a row, audition a voice, then click Apply.")
                with gr.Row():
                    register_proposed_btn = gr.Button("➕ Register Proposed Actors & Auto-Map", variant="primary")
                    close_proposal_btn = gr.Button("❌ Close Proposal Board", variant="secondary")

            # Step 2 — Review Board placed right after Proposal so cast assignments
            # are immediately visible after clicking "Register Proposed Actors".
            gr.Markdown("### Step 2 — Multimodal Review & Translation Editorial Board")
            with gr.Group():
                gr.Markdown("#### 🎭 Quick-Cast: Select Actor to Assign")
                actor_radio = gr.Radio(
                    label="Casted Actors (auto-refreshes from Registry)",
                    choices=[],
                    interactive=True,
                    info="Select an actor here, check lines in the table below, then click ’🎯 Assign Actor to Line’."
                )
                with gr.Row():
                    selected_line_txt = gr.Textbox(label="Selected SRT Line", value="None Selected", interactive=False, scale=3)
                    assign_actor_line_btn = gr.Button("🎯 Assign Actor to Line", variant="primary", scale=2)
                    undo_cast_btn = gr.Button("↩️ Undo", variant="stop", scale=1)
            review_table = gr.Dataframe(
                headers=["Select", "Line", "Start", "Dur", "Voice", "Character", "Myanmar Text", "As-Spoken", "Ratio", "Status", "Audio Path"],
                datatype=["bool", "str", "number", "number", "str", "str", "str", "str", "number", "str", "str"],
                interactive=True,
                column_widths=[60, 65, 80, 80, 110, 110, 320, 260, 80, 95, 180],
                label="Review & Edit Board (Check boxes under 'Select' column to batch-cast multiple lines at once!)"
            )
            with gr.Row():
                re_render_btn = gr.Button("🔄 Re-synthesize Edited Lines Only", variant="secondary")
                scan_pacing_btn = gr.Button("⏳ Scan Pacing Safety (CPS)", variant="secondary")
                conform_auto_btn = gr.Button("✍️ CONFORM SUBTITLES TO VOICE", variant="primary")

            with gr.Group():
                gr.Markdown("### 🎙️ Google AI Voice Audition & Quick Cast")
                with gr.Row():
                    btn_aoede = gr.Button("🔊 Aoede (Female)", variant="secondary", size="sm")
                    btn_kore = gr.Button("🔊 Kore (Female)", variant="secondary", size="sm")
                    btn_puck = gr.Button("🔊 Puck (Male)", variant="secondary", size="sm")
                    btn_charon = gr.Button("🔊 Charon (Male)", variant="secondary", size="sm")
                    btn_fenrir = gr.Button("🔊 Fenrir (Male)", variant="secondary", size="sm")
                with gr.Row():
                    current_audition_voice = gr.State("Aoede")
                    aia_quick_cast_btn = gr.Button("➕ QUICK CAST NEW CHARACTER", variant="primary")
                    open_char_manager_btn = gr.Button("➕ MANAGE CUSTOM ACTORS", variant="secondary")
                    aia_audition_player = gr.Audio(label="Voice Sample Playback", interactive=False, visible=False, type="filepath", autoplay=True)
                aia_audition_status = gr.Markdown("Select a voice button above to listen to a baseline preview sample.")
            
            with gr.Group(visible=False) as add_del_popup:
                gr.Markdown("### ➕ Custom Character Management Panel")
                new_actor_name = gr.Textbox(label="New Actor Name")
                new_actor_gender = gr.Dropdown(label="Gender", choices=["Male", "Female"])
                new_actor_voice = gr.Dropdown(label="Voice", choices=CINEMATIC_VOICES, value=CINEMATIC_VOICES[0], allow_custom_value=True)
                new_actor_preset = gr.Dropdown(label="Preset", choices=PERSONA_PRESETS, value=PERSONA_PRESETS[0])
                new_actor_custom = gr.Textbox(
                    label="Custom Prompt",
                    lines=2,
                    visible=True,
                    interactive=True,
                    placeholder="(Select 'Custom Prompt' preset above to enable)",
                    render=True
                )
                with gr.Row():
                    add_actor_btn = gr.Button("➕ Add Character", variant="secondary")
                    delete_actor_btn = gr.Button("🗑️ Delete Character", variant="stop")
                    close_char_manager_btn = gr.Button("❌ Close Panel", variant="primary")

            gr.Markdown("### Step 3 — Casted Actor Registry")
            with gr.Group():
                character_registry_table = gr.Dataframe(
                    headers=["Name", "Gender", "Voice", "Persona", "Line Count"],
                    interactive=False,
                    label="Casted Actor Registry (Double-click cells is disabled to prevent typographical errors)"
                )
            
            with gr.Column(scale=2, visible=False):
                with gr.Group():
                    gr.Markdown("#### 🎭 Selected Actor Creative Profile")
                    cast_actor_name = gr.Textbox(label="Character Name (Read-Only)", interactive=False)
                    cast_actor_gender = gr.Dropdown(label="Gender", choices=["Male", "Female"], value="Female", interactive=True)
                    cast_voice_dropdown = gr.Dropdown(label="Cinematic Voice Assigned", choices=CINEMATIC_VOICES, value=CINEMATIC_VOICES[0], interactive=True)
                    cast_persona_preset = gr.Dropdown(
                        label="Voice Persona Preset",
                        choices=PERSONA_PRESETS,
                        value=PERSONA_PRESETS[0],
                        interactive=True
                    )
                    cast_persona_custom = gr.Textbox(label="Custom Voice Persona Prompt", lines=3, visible=False, placeholder="Enter custom prompt...", interactive=True)
                    
                    with gr.Accordion("🎙️ Cross-Engine Voice Cloning Profile", open=False):
                        gr.Markdown("Sync your physical reference WAV to AI-Mode using offline DSP pitch or online Gemini Multimodal analysis.")
                        with gr.Row():
                            char_ref_audio = gr.File(label="WAV Reference Audio (Leave blank to auto-slice from timeline)", file_types=["audio"], file_count="single", scale=3)
                            sync_ref_btn = gr.Button("✨ Sync Reference to AI-Mode", variant="primary", scale=2)
                    
                    apply_cast_btn = gr.Button("🎯 Apply Cast Settings to Character", variant="secondary")
            
            gr.Markdown("### Step 4 — Automated Pipeline Synthesis Strategy")
            with gr.Row():
                cast_mode_toggle = gr.Radio(["Single Character", "Multi Character (AI Scan)"], value="Multi Character (AI Scan)", label="Casting Mode Strategy")
                aia_length_adjust = gr.Radio([
                    "Adjust Speed to Fit Original Duration", 
                    "Keep Natural AI Voice Speed (Disable Length Adjustment)",
                    "Pure Natural AI Voice (No Local Crop/Pad/Stretch)"
                ], value="Adjust Speed to Fit Original Duration", label="Length Alignment Strategy")
            with gr.Row():
                ai_thinking_level = gr.Dropdown(
                    label="Dynamic AI Thinking Level",
                    choices=["minimal", "low", "medium", "high"],
                    value="medium",
                    interactive=True,
                    info="Determines reasoning depth at the API level (Medium is recommended for speech, High for creative writing/Prompter)."
                )
            with gr.Row():
                run_ai_first_btn = gr.Button("🚀 RUN AI-FIRST MULTIMODAL RENDER BATCH", variant="primary")
            with gr.Accordion("🎭 AI Vocal Emotion Prompt Tuning", open=False):
                prosody_prompt = gr.Textbox(
                    label="Prosody System Prompt Instructions",
                    lines=4,
                    value=service.get_ai_config("gemini", scope="prosody").get("system_prompt", ""),
                    placeholder="Rules for vocal style transfer..."
                )
                with gr.Row():
                    save_prosody_prompt_btn = gr.Button("💾 Save Prompt", variant="secondary", size="sm")
                    reset_prosody_prompt_btn = gr.Button("🔄 Reset to Default", variant="stop", size="sm")
            
            # Hidden groups to preserve backward-compatibility with handlers
            selected_line_idx = gr.Number(value=-1, visible=False)
            with gr.Group(visible=False):
                single_char_group = gr.Group(visible=True)
                with single_char_group:
                    single_voice_sel = gr.Dropdown(label="Voice", choices=CINEMATIC_VOICES, value=CINEMATIC_VOICES[0])
                    single_persona_edit = gr.Textbox(label="🧠 Voice Persona", lines=1)
                    single_char_name = gr.Textbox(label="Character Name")
                multi_char_group = gr.Group(visible=True)
                

    return {
        "actor_radio": actor_radio,
        "add_actor_btn": add_actor_btn,
        "add_del_popup": add_del_popup,
        "ai_actor_scan_btn": ai_actor_scan_btn,
        "ai_proposal_popup": ai_proposal_popup,
        "ai_proposal_table": ai_proposal_table,
        "ai_thinking_level": ai_thinking_level,
        "aia_audition_player": aia_audition_player,
        "aia_audition_status": aia_audition_status,
        "aia_del_btn": aia_del_btn,
        "aia_length_adjust": aia_length_adjust,
        "aia_proj_list": aia_proj_list,
        "aia_quick_cast_btn": aia_quick_cast_btn,
        "aia_studio_area": aia_studio_area,
        "apply_cast_btn": apply_cast_btn,
        "assign_actor_line_btn": assign_actor_line_btn,
        "btn_aoede": btn_aoede,
        "btn_charon": btn_charon,
        "btn_fenrir": btn_fenrir,
        "btn_kore": btn_kore,
        "btn_puck": btn_puck,
        "cast_actor_gender": cast_actor_gender,
        "cast_actor_name": cast_actor_name,
        "cast_mode_toggle": cast_mode_toggle,
        "cast_persona_custom": cast_persona_custom,
        "cast_persona_preset": cast_persona_preset,
        "cast_voice_dropdown": cast_voice_dropdown,
        "char_ref_audio": char_ref_audio,
        "character_registry_table": character_registry_table,
        "choices": choices,
        "close_char_manager_btn": close_char_manager_btn,
        "close_proposal_btn": close_proposal_btn,
        "conform_auto_btn": conform_auto_btn,
        "current_audition_voice": current_audition_voice,
        "delete_actor_btn": delete_actor_btn,
        "interactive": interactive,
        "label": label,
        "lines": lines,
        "load_aia_btn": load_aia_btn,
        "multi_char_group": multi_char_group,
        "new_actor_custom": new_actor_custom,
        "new_actor_gender": new_actor_gender,
        "new_actor_name": new_actor_name,
        "new_actor_preset": new_actor_preset,
        "new_actor_voice": new_actor_voice,
        "open_char_manager_btn": open_char_manager_btn,
        "proposal_apply_voice_btn": proposal_apply_voice_btn,
        "proposal_audition_player": proposal_audition_player,
        "proposal_audition_status": proposal_audition_status,
        "proposal_audition_voice": proposal_audition_voice,
        "proposal_btn_aoede": proposal_btn_aoede,
        "proposal_btn_charon": proposal_btn_charon,
        "proposal_btn_fenrir": proposal_btn_fenrir,
        "proposal_btn_kore": proposal_btn_kore,
        "proposal_btn_puck": proposal_btn_puck,
        "proposal_selected_row": proposal_selected_row,
        "prosody_prompt": prosody_prompt,
        "re_render_btn": re_render_btn,
        "refresh_aia_btn": refresh_aia_btn,
        "register_proposed_btn": register_proposed_btn,
        "render": render,
        "reset_prosody_prompt_btn": reset_prosody_prompt_btn,
        "review_table": review_table,
        "run_ai_first_btn": run_ai_first_btn,
        "save_prosody_prompt_btn": save_prosody_prompt_btn,
        "scan_pacing_btn": scan_pacing_btn,
        "selected_line_idx": selected_line_idx,
        "selected_line_txt": selected_line_txt,
        "single_char_group": single_char_group,
        "sync_ref_btn": sync_ref_btn,
        "undo_cast_btn": undo_cast_btn,
        "value": value,
        "visible": visible,
    }
