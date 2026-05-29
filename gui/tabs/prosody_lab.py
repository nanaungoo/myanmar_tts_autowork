import gradio as gr

def build_prosody_lab_tab(service, db_upd, ONLINE_VOICES):
        with gr.Tab("🌉 Prosody Lab (စိတ်ခံစားမှုသံဝါဓာတ်ခွဲခန်း)"):
            with gr.Accordion("📂 Resume Project from Database", open=False):
                with gr.Row():
                    p_proj_list = gr.Dropdown(label="Select Project", choices=db_upd.get("choices", []), scale=3, allow_custom_value=True)
                    p_refresh_btn = gr.Button("🔄", scale=0, min_width=50)
                    p_del_btn = gr.Button("🗑️", scale=0, min_width=50, variant="stop")
                    p_load_btn = gr.Button("🗄️ Load Project", variant="primary", scale=1)
            
            gr.Markdown("### 🧪 Emotional Style Transfer Laboratory")
            with gr.Row():
                p_line_sel = gr.Dropdown(label="3. Select Line to Experiment", choices=[], scale=2, allow_custom_value=True)
                lab_voice = gr.Dropdown(ONLINE_VOICES, value=ONLINE_VOICES[0], label="Base Voice Persona", scale=2)
            with gr.Row():
                lab_ref = gr.Audio(label="1. Reference Audio (Original English Voice)", type="filepath")
                with gr.Column():
                    lab_source_text = gr.Textbox(label="🔍 Original Text (Reference)", interactive=False, lines=2)
                    lab_lang_status = gr.Markdown("### Script Status: Loading...")
                    lab_text = gr.Textbox(label="2. Input Text (Myanmar preferred for synthesis)", lines=3, placeholder="Enter Myanmar text here...")
            with gr.Row():
                lab_style = gr.Dropdown(["Cinematic", "Whisper", "Excited", "Professional", "Reflective"], value="Cinematic", label="Gemini Emotional Intent")
                lab_btn = gr.Button("🔮 SYNTHESIZE EMOTION", variant="primary")
            lab_out = gr.Audio(label="Generated Myanmar Voice (Cloned Style)", type="filepath", autoplay=True)
            gr.Markdown("> **Note:** This mode uses Gemini 3.1 Flash's native audio-to-audio understanding to bridge the emotional gap between the reference and the target language.")
            
            with gr.Accordion("🎭 AI Vocal Emotion Prompt Tuning", open=False):
                lab_prosody_prompt = gr.Textbox(
                    label="Prosody System Prompt Instructions",
                    lines=4,
                    value=service.get_ai_config("gemini", scope="prosody").get("system_prompt", ""),
                    placeholder="Rules for vocal style transfer..."
                )
                with gr.Row():
                    save_lab_prosody_prompt_btn = gr.Button("💾 Save Prompt", variant="secondary", size="sm")
                    reset_lab_prosody_prompt_btn = gr.Button("🔄 Reset to Default", variant="stop", size="sm")

    return {
        "p_proj_list": p_proj_list,
        "p_refresh_btn": p_refresh_btn,
        "p_del_btn": p_del_btn,
        "p_load_btn": p_load_btn,
        "p_line_sel": p_line_sel,
        "lab_voice": lab_voice,
        "lab_ref": lab_ref,
        "lab_source_text": lab_source_text,
        "lab_lang_status": lab_lang_status,
        "lab_text": lab_text,
        "lab_style": lab_style,
        "lab_btn": lab_btn,
        "lab_out": lab_out,
        "lab_prosody_prompt": lab_prosody_prompt,
        "save_lab_prosody_prompt_btn": save_lab_prosody_prompt_btn,
        "reset_lab_prosody_prompt_btn": reset_lab_prosody_prompt_btn
    }
