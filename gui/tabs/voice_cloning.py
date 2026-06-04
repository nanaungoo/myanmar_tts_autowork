import gradio as gr

def build_voice_cloning_tab(db_upd, ALL_VOICES, PERSONA_PRESETS):
    with gr.Tab("🧬 Voice Cloning (အသံပွားစနစ်) [Experimental]"):
        gr.Markdown("## OmniVoice: Zero-Shot Voice Cloning Integration (Powered by k2-fsa)")
        gr.Markdown("Upload a short 3-10 second audio clip of any speaker, and generate Burmese speech sounding exactly like them!")
        
        with gr.Row():
            with gr.Column(scale=1):
                vc_ref_audio = gr.Audio(label="Reference Audio (3-10s)", type="filepath")
                vc_target_lang = gr.Dropdown(label="Target Language", choices=["Burmese (my)", "English (en)"], value="Burmese (my)")
                vc_voice_design = gr.Textbox(label="Voice Design Prompt (Optional)", placeholder="e.g. Young man with deep voice speaking slowly...")
            with gr.Column(scale=2):
                vc_input_text = gr.Textbox(label="Text to Synthesize", lines=5, placeholder="ရိုက်ပါ (or paste Burmese text)...")
                vc_generate_btn = gr.Button("🧬 Clone Voice & Generate", variant="primary", size="lg")
                vc_output_audio = gr.Audio(label="Cloned Voice Output", autoplay=True)
                vc_status = gr.Markdown("Status: Ready.")
                
    return {
        "vc_ref_audio": vc_ref_audio,
        "vc_target_lang": vc_target_lang,
        "vc_voice_design": vc_voice_design,
        "vc_input_text": vc_input_text,
        "vc_generate_btn": vc_generate_btn,
        "vc_output_audio": vc_output_audio,
        "vc_status": vc_status
    }
