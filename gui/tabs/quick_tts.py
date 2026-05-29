import gradio as gr

def build_quick_tts_tab(db_upd, ALL_VOICES, PERSONA_PRESETS):
    with gr.Tab("🎙️ Quick TTS (အမြန်စာသားမှအသံပြောင်းစနစ်)") as tab:
        with gr.Accordion("📂 Resume Project from Database", open=False):
            with gr.Row():
                q_proj_list = gr.Dropdown(label="Select Project", choices=db_upd.get("choices", []), scale=3, allow_custom_value=True)
                q_refresh_btn = gr.Button("🔄", scale=0, min_width=50)
                q_del_btn = gr.Button("🗑️", scale=0, min_width=50, variant="stop")
                q_load_btn = gr.Button("🗄️ Load to Studio", variant="primary", scale=1)
        input_text = gr.Textbox(label="Text", lines=5, placeholder="ရိုက်ပါ...")
        with gr.Row():
            mode_q = gr.Radio(["Hybrid 🔀", "Online 🌐", "AI-Mode 🤖", "Offline 💾", "Espeak 🔊"], value="Hybrid 🔀", label="Synthesis Strategy")
            engine_q = gr.Radio(["Standard", "Optimized"], value="Standard", label="Local Engine (Offline Only)")
        with gr.Row():
            voice_q = gr.Dropdown(ALL_VOICES, value=ALL_VOICES[0], label="Voice")
            format_q = gr.Radio(["WAV", "MP3"], value="WAV", label="Format")
        with gr.Row(visible=False) as ai_persona_row_q:
            q_persona_preset = gr.Dropdown(label="Vocal Character Persona (Preset)", choices=PERSONA_PRESETS, value=PERSONA_PRESETS[0])
            q_persona_custom = gr.Textbox(label="Custom Persona Input", placeholder="Type a custom voice character description (e.g. A feeble old wizard...)")
        quick_btn = gr.Button("🚀 GENERATE", variant="primary")
        quick_audio_out = gr.Audio(label="Quick Playback", type="filepath", autoplay=True)
        
        with gr.Accordion("💾 Save Quick TTS to Database Project", open=False):
            with gr.Row():
                quick_db_name = gr.Textbox(label="Project Name", placeholder="e.g. natural_voice_project")
                save_quick_to_db_btn = gr.Button("💾 Save as Project", variant="primary")
            save_quick_status = gr.Markdown("")
            
    return {
        "tab": tab,
        "q_proj_list": q_proj_list,
        "q_refresh_btn": q_refresh_btn,
        "q_del_btn": q_del_btn,
        "q_load_btn": q_load_btn,
        "input_text": input_text,
        "mode_q": mode_q,
        "engine_q": engine_q,
        "voice_q": voice_q,
        "format_q": format_q,
        "ai_persona_row_q": ai_persona_row_q,
        "q_persona_preset": q_persona_preset,
        "q_persona_custom": q_persona_custom,
        "quick_btn": quick_btn,
        "quick_audio_out": quick_audio_out,
        "quick_db_name": quick_db_name,
        "save_quick_to_db_btn": save_quick_to_db_btn,
        "save_quick_status": save_quick_status
    }
