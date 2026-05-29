import gradio as gr

def build_video_processing_tab(ctx):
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
    with gr.Tab("🎞️ Video Processing (ဗီဒီယိုပေါင်းစပ်စတူဒီယို)"):
        gr.Markdown("### 🎞️ Native Rust-Powered Video Compositing Studio")
        gr.Markdown("Conforms and compiles final cinematic releases at bare-metal speeds by leveraging PyO3 asynchronous bindings.")
        
        # --- COBALT WEB MEDIA INGESTION ACCORDION (VIDEO COMPOSITING) ---
        with gr.Accordion("🌐 အင်တာနက်မှ ဗီဒီယို တိုက်ရိုက်ရယူရန် (Download Video from Web Link)", open=False):
            gr.Markdown("YouTube, TikTok, Vimeo စသည့် လင့်ခ်များမှ ဗီဒီယိုဖိုင်များကို ဒေါင်းလုဒ်လုပ်ကာ အောက်ပါ Video Source ထဲသို့ တိုက်ရိုက် ထည့်သွင်းနိုင်ပါသည်။")
            with gr.Row():
                cobalt_vid_url_input = gr.Textbox(
                    label="🌐 ဗီဒီယို လင့်ခ် (Video Link)", 
                    placeholder="https://www.youtube.com/watch?v=..."
                )
                cobalt_vid_api_setting = gr.Textbox(
                    label="Cobalt Service API Node", 
                    value="https://api.dl.woof.monster", 
                    placeholder="https://api.dl.woof.monster",
                    info="Local Docker သို့မဟုတ် Public Cobalt server ကို သတ်မှတ်ပါ"
                )
            with gr.Row():
                cobalt_vid_download_btn = gr.Button("📥 ဗီဒီယို တိုက်ရိုက်ဒေါင်းလုဒ်လုပ်မည် (Ingest Video)", variant="secondary")
            cobalt_vid_download_status = gr.Markdown("Ready to ingest video.")

        def ingest_video_via_cobalt(url, api_node, progress=gr.Progress()):
            try:
                import os
                from tts_cobalt import CobaltDownloader
                downloader = CobaltDownloader(api_url=api_node)
                
                # Determine paths
                cache_dir = os.path.join(OUTPUT_DIR, "cache")
                
                def update_gradio_progress(pct, text):
                    progress(pct, desc=text)
                    
                success, result_path = downloader.download_media(
                    media_url=url,
                    output_dir=cache_dir,
                    is_audio_only=False,
                    progress_callback=update_gradio_progress
                )
                
                if success:
                    return result_path, f"### ✅ Video Ingestion Complete!\nSaved locally to: `{os.path.basename(result_path)}`\nFile is loaded below in the Original Video File Source uploader!"
                else:
                    return None, f"### ❌ Ingestion Failed!\nError: {result_path}"
                    
            except Exception as e:
                return None, f"### ❌ Client Execution Error!\nDetails: {str(e)}"

        with gr.Row():
            with gr.Column(scale=1):
                with gr.Group():
                    gr.Markdown("#### 📹 Source Media Inputs")
                    vid_input = gr.Video(label="📹 Original Video File Source", sources=["upload"])
                    aud_input = gr.Audio(label="🎙️ Dubbed Audio File Source (WAV)", type="filepath")
                    sub_input = gr.File(label="📄 Myanmar Subtitles File (SRT)", file_types=[".srt"])

                    cobalt_vid_download_btn.click(
                        fn=ingest_video_via_cobalt,
                        inputs=[cobalt_vid_url_input, cobalt_vid_api_setting],
                        outputs=[vid_input, cobalt_vid_download_status]
                    )
                
                with gr.Group():
                    gr.Markdown("#### ⚙️ Video Render Settings")
                    burn_subs_chk = gr.Checkbox(label="🔥 Burn Subtitles onto Video (Hardsub)", value=True)
                    video_preset = gr.Dropdown(
                        label="⚡ Render Encoding Speed Preset",
                        choices=["ultrafast", "superfast", "veryfast", "medium", "slow"],
                        value="veryfast"
                    )
                    render_btn = gr.Button("🎬 Compile Final Dubbed Video", variant="primary")
                
            with gr.Column(scale=1):
                with gr.Group():
                    gr.Markdown("#### 🏆 Output Cinematic Release")
                    video_output = gr.Video(label="🏆 Final Compiled Cinematic Output", interactive=False)
                    render_status = gr.Textbox(label="📊 Compilation Status Log", value="Ready", interactive=False)

        def trigger_video_compile(vid, aud, srt, burn, preset):
            from tts_utils import trigger_rust_video_mux
            out_path, status = trigger_rust_video_mux(vid, aud, srt, burn, preset)
            return out_path, status

        render_btn.click(
            fn=trigger_video_compile,
            inputs=[vid_input, aud_input, sub_input, burn_subs_chk, video_preset],
            outputs=[video_output, render_status]
        )

    return {
        "choices": choices,
        "label": label,
        "render_btn": render_btn,
        "status": status,
        "value": value,
    }
