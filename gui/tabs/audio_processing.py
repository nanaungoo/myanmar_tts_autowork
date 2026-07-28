import gradio as gr

def build_audio_processing_tab():
        with gr.Tab("🔊 Audio Processing (အသံလှိုင်းညှိနှိုင်းစနစ်)"):
            gr.Markdown("### 🔊 Native Rust-Powered Audio DSP & Vocal Equalizer Studio")
            gr.Markdown("Applies dynamic gain adjustments, fades, highpass noise clean-ups, noise gates, silence stripping, and special vocal FX using highly optimized native Rust DSP math.")
            
            with gr.Row():
                with gr.Column(scale=1):
                    audio_file_input = gr.Audio(label="📂 Upload WAV Audio File Source", type="filepath")
                    
                    with gr.Accordion("⚙️ Vocal Equalization & DSP Settings", open=True):
                        audio_gain_input = gr.Slider(
                            minimum=-20.0,
                            maximum=20.0,
                            value=0.0,
                            step=0.5,
                            label="🔊 Volume Gain Adjustment (dB)"
                        )
                        with gr.Row():
                            fade_in_input = gr.Number(
                                label="🌅 Fade In Duration (Seconds)",
                                value=0.0,
                                step=0.1
                            )
                            fade_out_input = gr.Number(
                                label="🌇 Fade Out Duration (Seconds)",
                                value=0.0,
                                step=0.1
                            )
                        highpass_input = gr.Number(
                            label="🧹 Vocal High-Pass Filter Cutoff (Hz)",
                            value=0.0,
                            step=10.0,
                            info="Set between 80Hz - 120Hz to instantly clean up low-frequency background rumble."
                        )
                        gate_threshold_input = gr.Slider(
                            minimum=0.0,
                            maximum=0.1,
                            value=0.0,
                            step=0.001,
                            label="🔇 Noise Gate Amplitude Threshold",
                            info="Set above 0.0 to automatically strip low-volume background static hums."
                        )
                        strip_threshold_input = gr.Slider(
                            minimum=0.0,
                            maximum=0.1,
                            value=0.0,
                            step=0.001,
                            label="✂️ Silence Stripper Amplitude Threshold",
                            info="Set above 0.0 to automatically trim silent pauses from the start and end of WAVs."
                        )
                        reverse_input = gr.Checkbox(
                            label="🔄 Reverse Audio Stream (Special Voice FX)",
                            value=False
                        )
                        
                    audio_process_btn = gr.Button("⚡ Run Rust DSP Processor", variant="primary")
                    
                with gr.Column(scale=1):
                    audio_file_output = gr.Audio(label="🏆 Processed DSP Audio Output", type="filepath", interactive=False)
                    audio_status_log = gr.Textbox(label="📊 DSP Status Report Log", value="Ready", interactive=False)
 
            def trigger_audio_process(audio_file, gain, fade_in, fade_out, hp, gate, strip, rev):
                from tts_utils import process_audio_with_rust
                if not audio_file:
                    return None, "❌ Error: Please upload an audio file first."
                out_audio, status = process_audio_with_rust(audio_file, gain, fade_in, fade_out, hp, rev, gate, strip)
                return out_audio, status
 
            audio_process_btn.click(
                fn=trigger_audio_process,
                inputs=[audio_file_input, audio_gain_input, fade_in_input, fade_out_input, highpass_input, gate_threshold_input, strip_threshold_input, reverse_input],
                outputs=[audio_file_output, audio_status_log]
            )

