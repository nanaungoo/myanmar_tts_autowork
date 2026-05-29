import gradio as gr

def build_translator_tab(ctx):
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
    with gr.Tab("🌍 Translator (ဘာသာပြန်စတူဒီယို)"):
        gr.Markdown("### 🌍 English → Myanmar Neural Translation\nLoad a project to translate all lines at once using Gemini AI.")
        with gr.Row(visible=False):
            trl_proj_list = gr.Dropdown(label="📂 Select Project to Translate", choices=db_upd.get("choices", []), scale=3, allow_custom_value=True)
            refresh_trl_btn = gr.Button("🔄", scale=0, min_width=50)
            trl_del_btn = gr.Button("🗑️", scale=0, min_width=50, variant="stop")
            load_trl_btn = gr.Button("📂 Load Project", variant="primary", scale=1)
        
        trl_area = gr.Column(visible=False)
        with trl_area:
            with gr.Group():
                gr.Markdown("#### 🧠 Neural Translation Strategy")
                with gr.Row():
                    trl_gemini_key = gr.Textbox(label="Gemini API Key", placeholder="Enter key to override .env...", type="password", scale=3)
                    enable_multimodal_context = gr.Checkbox(label="🌉 Enable Multimodal Tone Alignment", value=True, scale=2, info="Feeds original WAV voice clips to Gemini to align translating tone and emotions.")
                    bulk_translate_btn = gr.Button("🌍 BULK TRANSLATE ALL", variant="primary", scale=2)
                with gr.Accordion("🤖 Translation AI Instructions", open=False):
                    trl_prompt = gr.Textbox(
                        label="System Prompt Instructions",
                        lines=4,
                        value=service.get_ai_config("gemini", scope="translation").get("system_prompt", ""),
                        placeholder="Rules for the translator..."
                    )
                    with gr.Row():
                        save_trl_prompt_btn = gr.Button("💾 Save Prompt", variant="secondary", size="sm")
                        reset_trl_prompt_btn = gr.Button("🔄 Reset to Default", variant="stop", size="sm")
            
            with gr.Group():
                trl_table = gr.Dataframe(headers=["Line", "Original Text", "Myanmar Translation"], interactive=True)
                save_trl_btn = gr.Button("💾 Save Translations to DB", variant="secondary")
        
        gr.Markdown("---")
        with gr.Accordion("🌍 Quick Translator", open=False):
            with gr.Group():
                gr.Markdown("### Ad-hoc Neural Translation\nTranslate single sentences or paragraphs quickly.")
                with gr.Row():
                    quick_in = gr.Textbox(label="Source Text (English)", lines=3)
                    quick_out = gr.Textbox(label="Translated Text (Myanmar)", lines=3, interactive=True)
                quick_trl_btn = gr.Button("🌍 Translate", variant="primary")

    return {
        "bulk_translate_btn": bulk_translate_btn,
        "enable_multimodal_context": enable_multimodal_context,
        "label": label,
        "lines": lines,
        "load_trl_btn": load_trl_btn,
        "quick_in": quick_in,
        "quick_out": quick_out,
        "quick_trl_btn": quick_trl_btn,
        "refresh_trl_btn": refresh_trl_btn,
        "reset_trl_prompt_btn": reset_trl_prompt_btn,
        "save_trl_btn": save_trl_btn,
        "save_trl_prompt_btn": save_trl_prompt_btn,
        "trl_area": trl_area,
        "trl_del_btn": trl_del_btn,
        "trl_gemini_key": trl_gemini_key,
        "trl_proj_list": trl_proj_list,
        "trl_prompt": trl_prompt,
        "trl_table": trl_table,
        "value": value,
    }
