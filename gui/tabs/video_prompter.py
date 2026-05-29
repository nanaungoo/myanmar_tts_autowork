import gradio as gr

def build_video_prompter_tab(ctx):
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
    with gr.Tab("🎞️ Video Prompter (ဗီဒီယိုညွှန်ကြားချက်ထုတ်စနစ်)"):
        gr.Markdown("### 1. Generate Scene Video Prompts & Recaps")
        gr.Markdown("Groups your Dubbing Studio lines by `Scene ID` and automatically generates Video Generation prompts and narrative recaps based on the original audio emotions.")
        with gr.Group():
            with gr.Row():
                recap_lang_sel = gr.Dropdown(["Myanmar", "English", "Thai", "Chinese"], value="Myanmar", label="Recap Language")
                gen_scene_btn = gr.Button("🎬 Generate Prompts for Scenes", variant="primary")
                gen_recap_btn = gr.Button("🎙️ Generate Scene Recap", variant="secondary")
            
            with gr.Accordion("🎬 Scene Analysis System Prompts", open=False):
                prompter_prompt = gr.Textbox(
                    label="Video Prompter System Prompt Instructions",
                    lines=4,
                    value=service.get_ai_config("gemini", scope="prompter").get("system_prompt", ""),
                    placeholder="Rules for scene analysis and video prompt/recap generation..."
                )
                with gr.Row():
                    save_prompter_prompt_btn = gr.Button("💾 Save Prompt", variant="secondary", size="sm")
                    reset_prompter_prompt_btn = gr.Button("🔄 Reset to Default", variant="stop", size="sm")
        
        with gr.Group():
            recap_audio_out = gr.Audio(label="🎙️ Recap Playback (Latest Scene)", type="filepath")
            prompter_table = gr.Dataframe(headers=["Scene", "AI Video Prompt", "AI Narrative Recap", "AI Emotion Tags"], interactive=True)
            prompter_status = gr.Markdown("Assign Scene IDs in the Dubbing Studio or in the board below then click Generate.")
            with gr.Row():
                export_prompts_txt = gr.Button("💾 Export to TXT / Copy to Clipboard")
                export_prompts_json = gr.Button("💾 Export to JSON")
                export_package_btn = gr.Button("📦 Export Production Package", variant="primary")
            export_package_file = gr.File(label="⬇️ Download Production Package (ZIP)", visible=False)
        
        gr.Markdown("### 2. Unified Dubbing Timeline Board")
        gr.Markdown("Double-click the 'Scene' column to assign Scene IDs to your lines directly, then click 'Save Timeline State' to persist changes.")
        with gr.Group():
            prompter_srt_table = gr.Dataframe(
                headers=["Scene", "Line", "Text", "Persona", "Start", "Dur", "Voice"],
                interactive=True,
                label="Unified Dubbing Timeline Board (Double-click to modify timing, text, or scene mappings directly!)"
            )
            with gr.Row():
                prompter_save_btn = gr.Button("💾 Save Timeline State", variant="primary")

    return {
        "export_package_btn": export_package_btn,
        "export_package_file": export_package_file,
        "export_prompts_json": export_prompts_json,
        "export_prompts_txt": export_prompts_txt,
        "gen_recap_btn": gen_recap_btn,
        "gen_scene_btn": gen_scene_btn,
        "interactive": interactive,
        "label": label,
        "lines": lines,
        "prompter_prompt": prompter_prompt,
        "prompter_save_btn": prompter_save_btn,
        "prompter_srt_table": prompter_srt_table,
        "prompter_status": prompter_status,
        "prompter_table": prompter_table,
        "recap_audio_out": recap_audio_out,
        "recap_lang_sel": recap_lang_sel,
        "reset_prompter_prompt_btn": reset_prompter_prompt_btn,
        "save_prompter_prompt_btn": save_prompter_prompt_btn,
        "value": value,
    }
