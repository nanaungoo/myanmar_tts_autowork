import gradio as gr

def build_system_tab(service, db_text, VENDOR_MODELS):
    with gr.Tab("⚙️ System (စနစ်ပိုင်းဆိုင်ရာဆက်တင်)") as tab:
        health_out = gr.Markdown(service.get_status())
        with gr.Accordion("🗄️ Database Projects", open=False):
            db_projects_out = gr.Markdown(db_text)
        
        with gr.Accordion("🤖 AI Rate Limits", open=False):
            gr.Markdown("### Configuration (Dual-Engine Mode)")
            init_cfg = service.get_ai_config("gemini", scope="translation")
            ai_scope = gr.Radio(["translation", "prosody", "prompter"], value="translation", label="Target Engine Scope")
            with gr.Row():
                ai_vendor = gr.Dropdown(label="AI Vendor", choices=list(VENDOR_MODELS.keys()), value="gemini")
                ai_model = gr.Dropdown(label="AI Model Name", choices=VENDOR_MODELS["gemini"], value=init_cfg.get("model", "gemini-3.1-flash-lite"), allow_custom_value=True)
            with gr.Row():
                ai_rpm = gr.Number(label="RPM (Req Per Minute)", value=init_cfg.get("rpm", 15))
                ai_tpm = gr.Number(label="TPM (Tokens Per Minute)", value=init_cfg.get("tpm", 1000000))
                ai_rpd = gr.Number(label="RPD (Req Per Day)", value=init_cfg.get("rpd", 1500))
            save_ai_btn = gr.Button("💾 Save AI Configuration", variant="primary")
            ai_status = gr.Markdown(f"Current translation: gemini ({init_cfg.get('model')})")
            ai_usage_out = gr.Markdown(service.get_usage_tracker())

        hist_table = gr.DataFrame(value=service.get_history_data())
        with gr.Row():
            refresh_btn = gr.Button("🔄 Refresh All (History & DB)")
            clear_hist_btn = gr.Button("🗑️ Clear History", variant="stop")
            clean_db_btn = gr.Button("💥 Clean Database", variant="stop")

    return {
        "tab": tab,
        "health_out": health_out,
        "db_projects_out": db_projects_out,
        "ai_scope": ai_scope,
        "ai_vendor": ai_vendor,
        "ai_model": ai_model,
        "ai_rpm": ai_rpm,
        "ai_tpm": ai_tpm,
        "ai_rpd": ai_rpd,
        "save_ai_btn": save_ai_btn,
        "ai_status": ai_status,
        "ai_usage_out": ai_usage_out,
        "hist_table": hist_table,
        "refresh_btn": refresh_btn,
        "clear_hist_btn": clear_hist_btn,
        "clean_db_btn": clean_db_btn
    }
