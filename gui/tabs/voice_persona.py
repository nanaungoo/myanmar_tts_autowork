import gradio as gr

def build_voice_persona_tab(db_upd, CINEMATIC_VOICES, HYBRID_VOICES, PERSONA_PRESETS):
    with gr.Tab("🎭 Voice & Persona Test (အသံနှင့် စရိုက်လက္ခဏာ စမ်းသပ်ခန်း)"):
        gr.Markdown("### 🎭 Voice Character & Persona Audition Sandbox")
        gr.Markdown("သတ်မှတ်ထားသော အသံဇာတ်ကောင် (Voice Character) နှင့် စရိုက်လက္ခဏာ (Persona) တို့ကို စိတ်ကြိုက် စမ်းသပ်နားဆင်နိုင်သည့် နေရာဖြစ်သည်။ database မှ ဇာတ်ကောင်များကို တိုက်ရိုက်ခေါ်ယူ၍သော်လည်းကောင်း၊ စိတ်ကြိုက်အသံသစ်များ ဖန်တီး၍သော်လည်းကောင်း စမ်းသပ်နိုင်သည်။")
        
        with gr.Accordion("📂 Load Character Registry from Database Project", open=True):
            with gr.Row():
                vp_proj_list = gr.Dropdown(label="Select Project (ပရောဂျက် ရွေးချယ်ရန်)", choices=db_upd.get("choices", []), scale=3, allow_custom_value=True)
                vp_refresh_btn = gr.Button("🔄", scale=0, min_width=50)
                vp_char_list = gr.Dropdown(label="Select Voice Character (ဇာတ်ကောင် ရွေးချယ်ရန်)", choices=[], scale=3, interactive=True, allow_custom_value=True)
                vp_load_char_btn = gr.Button("🗄️ Load Character Details", variant="primary", scale=1)
        
        with gr.Row():
            with gr.Column(scale=1):
                gr.Markdown("#### ⚙️ Audition Settings (စမ်းသပ်မှု ဆက်တင်များ)")
                with gr.Group():
                    vp_char_name = gr.Textbox(label="Character Name (ဇာတ်ကောင်အမည်)", value="Audition Tester", placeholder="e.g. Elderly Sage")
                    vp_char_gender = gr.Dropdown(label="Gender (ကျား/မ)", choices=["Male", "Female", "Unknown"], value="Female")
                    vp_voice = gr.Dropdown(label="Base Voice (အခြေခံအသံ)", choices=CINEMATIC_VOICES + HYBRID_VOICES, value=CINEMATIC_VOICES[0])
                    vp_persona_preset = gr.Dropdown(label="Vocal Character Persona Preset", choices=PERSONA_PRESETS, value=PERSONA_PRESETS[0])
                    vp_persona_custom = gr.Textbox(label="Custom Persona Instructions (စိတ်ကြိုက် စရိုက်လက္ခဏာ)", placeholder="Type a custom voice character description (e.g. A feeble old wizard speaking slowly)...", visible=False)
                    vp_ref_audio = gr.Audio(label="Reference Audio Uploader (cloning style)", type="filepath")
                    
                with gr.Accordion("🏃 DSP & Strategy Adjustments", open=True):
                    vp_strategy = gr.Radio(["AI-Mode 🤖", "Online Neural 🌐", "Offline Auto 💾"], value="AI-Mode 🤖", label="Synthesis Strategy")
                    with gr.Row():
                        vp_speed = gr.Slider(minimum=0.5, maximum=2.0, value=1.0, step=0.1, label="Vocal Speed Stretch")
                        vp_pitch = gr.Slider(minimum=-8, maximum=8, value=0, step=1, label="Vocal Pitch Shift")
                        
            with gr.Column(scale=1):
                gr.Markdown("#### 📝 Audition Script & Output (အသံဖတ်ကြားခြင်းနှင့် ရလဒ်)")
                vp_text = gr.Textbox(
                    label="Test Script Text (စမ်းသပ်ဖတ်ကြားမည့် စာသား - မြန်မာစာလုံး ဦးစားပေး)", 
                    lines=6, 
                    value="မင်္ဂလာပါ၊ ကျွန်ုပ်သည် သင့်အတွက် အထူးဒီဇိုင်းပြုလုပ်ထားသော အသံဇာတ်ကောင် ဖြစ်ပါတယ်။ အသံနှင့် စရိုက်လက္ခဏာ စမ်းသပ်မှု အဆင်ပြေပါစေ။"
                )
                
                vp_run_btn = gr.Button("🔊 Test Listen (စမ်းသပ်နားဆင်မည်)", variant="primary", scale=1)
                vp_audio_out = gr.Audio(label="🏆 Audition Playback (နားဆင်ရန်)", type="filepath", interactive=False, autoplay=True)
                vp_status = gr.Textbox(label="📊 Audition Status Log", value="Ready", interactive=False)

    return {
        "vp_proj_list": vp_proj_list,
        "vp_refresh_btn": vp_refresh_btn,
        "vp_char_list": vp_char_list,
        "vp_load_char_btn": vp_load_char_btn,
        "vp_char_name": vp_char_name,
        "vp_char_gender": vp_char_gender,
        "vp_voice": vp_voice,
        "vp_persona_preset": vp_persona_preset,
        "vp_persona_custom": vp_persona_custom,
        "vp_ref_audio": vp_ref_audio,
        "vp_strategy": vp_strategy,
        "vp_speed": vp_speed,
        "vp_pitch": vp_pitch,
        "vp_text": vp_text,
        "vp_run_btn": vp_run_btn,
        "vp_audio_out": vp_audio_out,
        "vp_status": vp_status
    }
