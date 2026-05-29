import gradio as gr

def build_standard_render_tab(ctx):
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
    with gr.Tab("🎤 Standard Render (စံနှုန်းကိုက်အသံထုတ်စနစ်)"):
        gr.Markdown("### 🎤 Standard Batch Audio Rendering\nBulk-synthesize dubbed audio using traditional High-Quality Online (Edge-TTS) or Robust Offline (Meta MMS) voice strategies.")
        with gr.Row(visible=False):
            std_proj_list = gr.Dropdown(label="📂 Select Standard Project", choices=db_upd.get("choices", []), scale=3, allow_custom_value=True)
            refresh_std_btn = gr.Button("🔄", scale=0, min_width=50)
            std_del_btn = gr.Button("🗑️", scale=0, min_width=50, variant="stop")
            load_std_btn = gr.Button("📂 Load to Standard Studio", variant="primary", scale=2)
        
        std_studio_area = gr.Column(visible=False)
        with std_studio_area:
            with gr.Row():
                with gr.Column(scale=1):
                    with gr.Group():
                        gr.Markdown("### Step 1 — Traditional Synthesis Strategy")
                        mode_std = gr.Radio(["Online (Edge-TTS) 🌐", "Offline (Meta MMS) 📴", "Espeak-NG 🔊"], value="Online (Edge-TTS) 🌐", label="Synthesis Engine Strategy")
                        engine_std = gr.Radio(["Standard", "Optimized"], value="Standard", label="Local Model Optimization")
                        std_mode_info = gr.Markdown("🌐 Online Strategy: High-quality Microsoft Edge-TTS voice generation.")
                    
                    with gr.Group():
                        gr.Markdown("### Step 2 — Advanced Parameters")
                        std_strip_spk_check = gr.Checkbox(label="✂️ Strip Speaker Names from subtitles", value=True)
                        std_safe_mode_check = gr.Checkbox(label="🛡️ Safe Text filtering", value=True)
                        std_librosa_check = gr.Checkbox(label="🎹 HQ Stretching (Librosa)", value=True)
                        std_no_scale_check = gr.Checkbox(label="🔕 Raw Unscaled Duration", value=False)
                        
                with gr.Column(scale=1):
                    with gr.Group():
                        gr.Markdown("### Step 3 — Subtitle Scripts Review")
                        std_review_table = gr.Dataframe(
                            headers=["Line", "Text", "Voice", "Pitch", "Vol", "Start", "Dur"],
                            interactive=False,
                            label="Subtitle Render List"
                        )
                        run_std_batch_btn = gr.Button("🚀 BULK RENDER STANDARD SPEECH", variant="primary")

    return {
        "engine_std": engine_std,
        "interactive": interactive,
        "label": label,
        "load_std_btn": load_std_btn,
        "mode_std": mode_std,
        "refresh_std_btn": refresh_std_btn,
        "run_std_batch_btn": run_std_batch_btn,
        "std_del_btn": std_del_btn,
        "std_librosa_check": std_librosa_check,
        "std_no_scale_check": std_no_scale_check,
        "std_proj_list": std_proj_list,
        "std_review_table": std_review_table,
        "std_safe_mode_check": std_safe_mode_check,
        "std_strip_spk_check": std_strip_spk_check,
        "std_studio_area": std_studio_area,
    }
