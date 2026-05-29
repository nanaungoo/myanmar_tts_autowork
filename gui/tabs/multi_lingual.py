import gradio as gr

def build_multi_lingual_tab():
        with gr.Tab("🌐 Multi-Lingual Orchestrator (ဘာသာစုံအသံစနစ်)"):
            gr.Markdown("### 🌐 Intelligent Multi-Lingual Text-To-Speech Orchestrator\nSegments and routes mixed-language text (Myanmar, English, Thai, Vietnamese, Korean, Chinese) to specialized regional neural engines offline or online.")
            with gr.Row():
                with gr.Column(scale=1):
                    multi_input_text = gr.Textbox(
                        label="Multi-Lingual Text (ဘာသာစုံစာသား)",
                        lines=6,
                        placeholder="Enter mixed language text, e.g.:\nHello world. မင်္ဂလာပါရှင်။ สวัสดีครับ. 안녕하세요. 你好. Xin chào.",
                        value="Hello world. မင်္ဂလာပါရှင်။ สวัสดีครับ. 안녕하세요. 你好. Xin chào."
                    )
                    with gr.Accordion("⚙️ Orchestrator Configuration", open=True):
                        multi_mode = gr.Radio(
                            choices=["Hybrid 🔀", "Online Neural 🌐", "Offline VITS 💾", "Espeak 🔊"],
                            value="Hybrid 🔀",
                            label="Synthesis Routing Strategy"
                        )
                        multi_output_path = gr.Textbox(
                            label="Output WAV Filename",
                            value="tts_output/multilingual_synthesis.wav"
                        )
                    orchestrate_btn = gr.Button("🚀 Compile Multi-Lingual Speech", variant="primary")
                with gr.Column(scale=1):
                    multi_audio_out = gr.Audio(label="🏆 Orchestrated Speech Output", type="filepath", interactive=False, autoplay=True)
                    multi_status_log = gr.Textbox(label="📊 Orchestration Status Log", value="Ready", interactive=False)

            async def trigger_orchestration(text, mode_str, out_path):
                import os
                from tts_orchestrator import run_orchestrator
                if not text.strip():
                    return None, "❌ Error: Please enter some text."
                strategy_map = {
                    "Hybrid 🔀": "hybrid",
                    "Online Neural 🌐": "online",
                    "Offline VITS 💾": "offline",
                    "Espeak 🔊": "espeak"
                }
                backend_mode = strategy_map.get(mode_str, "hybrid")
                if os.path.dirname(out_path):
                    os.makedirs(os.path.dirname(out_path), exist_ok=True)
                try:
                    await run_orchestrator(text, out_path, mode=backend_mode)
                    if os.path.exists(out_path):
                        return out_path, f"✅ Success! Multi-lingual speech compiled and saved to {out_path}"
                    else:
                        return None, "❌ Error: Synthesis finished but no output file was created."
                except Exception as e:
                    return None, f"❌ Error during orchestration: {str(e)}"

            orchestrate_btn.click(
                fn=trigger_orchestration,
                inputs=[multi_input_text, multi_mode, multi_output_path],
                outputs=[multi_audio_out, multi_status_log]
            )

