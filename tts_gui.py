import os
import re
import time
import threading
import sys
import json
import logging
import hashlib
from typing import Optional, List, Tuple, Any, Dict
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv
from tts_logger import logger

# Load security environment
load_dotenv()

# Set offline mode
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_HUB_OFFLINE"] = "1"

def shutdown_program():
    print("\n--- Shutting down Myanmar TTS... ---")
    time.sleep(1)
    os._exit(0)

# User Theme: Cool Dark Theme for Eye Comfort
from gui.theme import CSS

def create_ui():
    import gradio as gr
    import numpy as np
    import pandas as pd
    from tts_orchestrator import segment_text, get_engine, synthesize_segment
    from tts_utils import write_wav, read_input_file, History, change_speed, mix_audio, parse_srt, convert_to_mp3, shift_pitch, is_online, OUTPUT_DIR
    from tts_diagnostic import run_diagnostic
    from tts_translator import auto_translate_srt
    from gui.service import TTSService

    # Ensure directories exist
    os.makedirs("./recaps", exist_ok=True)
    
    # Voice options per engine type
    ONLINE_VOICES    = ["Nilar 🌐 (Online Neural)", "Thiha 🌐 (Online Neural)"]
    OFFLINE_VOICES   = ["MMS-TTS 💾 (Offline Auto)"]
    HYBRID_VOICES    = ["Nilar 🌐 (Online Neural)", "Thiha 🌐 (Online Neural)", "MMS-TTS 💾 (Offline Auto)"]
    CINEMATIC_VOICES = ["Aoede 🤖", "Kore 🤖", "Puck 🤖", "Charon 🤖", "Fenrir 🤖"]
    PERSONA_PRESETS  = [
        "Elderly Grandfather",
        "Excited Child",
        "Scared Girl",
        "Evil Overlord",
        "Whispering Narrator",
        "Custom Prompt"
    ]
    ALL_VOICES       = HYBRID_VOICES  # default shown in UI

    VENDOR_MODELS = {
        "gemini": ["gemini-3.1-flash-live-preview", "gemini-3.1-flash-tts-preview", "gemini-3.1-pro", "gemini-3.1-ultra", "gemini-3.1-flash-lite", "gemini-1.5-flash", "gemini-1.5-pro"],
        "openai": ["gpt-5.5", "gpt-5.5-pro", "gpt-5.5-instant", "gpt-4o", "gpt-4o-mini"],
        "anthropic": ["claude-4.7-opus", "claude-4.6-sonnet", "claude-4.5-haiku", "claude-3-5-sonnet"],
        "deepseek": ["deepseek-v4-pro", "deepseek-v4-flash", "deepseek-chat"],
        "groq": ["llama-3.3-70b-versatile", "llama-3.1-405b-reasoning", "mixtral-8x7b-32768"],
        "xai": ["grok-4.3", "grok-4.20", "grok-4.1-fast"]
    }

    ALL_VOICES     = HYBRID_VOICES  # default shown in UI

    # TTSService has been modularized and extracted to gui/service.py
    service = TTSService()
    db_text, db_upd = service.list_db_projects()

    with gr.Blocks(title="Myanmar TTS") as demo:
        gr.Markdown("# 🇲🇲 မြန်မာစာသားမှအသံပြောင်း စတူဒီယို (Myanmar TTS Pro Studio)")
        
        # 📂 Universal Workspace Controller (Premium Glassmorphic Top Panel)
        with gr.Group():
            gr.Markdown("### 📂 အထွေထွေ အလုပ်ခွင် ထိန်းချုပ်ခန်း (Universal Workspace Controller)")
            with gr.Row():
                global_proj_dropdown = gr.Dropdown(
                    label="လုပ်ဆောင်ဆဲ ပရောဂျက် လုပ်ငန်းခွင် (Active Project Workspace)", 
                    choices=db_upd.get("choices", []), 
                    value=db_upd.get("choices", [])[0] if db_upd.get("choices", []) else None,
                    scale=4,
                    allow_custom_value=True
                )
                global_refresh_btn = gr.Button("🔄 စနစ်ပြင်ဆင်မှု (DB Sync)", scale=1, variant="secondary")
                global_del_btn = gr.Button("🗑️ လုပ်ငန်းခွင် ဖျက်သိမ်းရန် (Delete Workspace)", scale=1, variant="stop")
                global_load_btn = gr.Button("🔌 လုပ်ငန်းခွင် ချိတ်ဆက်မည် (CONNECT WORKSPACE)", scale=2, variant="primary")
                exit_btn = gr.Button("⏹ စနစ်ပိတ်သိမ်းရန် (Shutdown)", scale=1, variant="stop")
            
            with gr.Accordion("➕ ပရောဂျက်အသစ် ဖန်တီးရန် (Create New Project Workspace)", open=False):
                with gr.Row():
                    new_proj_name = gr.Textbox(
                        label="📄 ပရောဂျက် အမည် (Project Name)", 
                        placeholder="e.g. My_Burmese_Dubbing_Project",
                        scale=3
                    )
                    new_proj_text = gr.Textbox(
                        label="✍️ အဖွင့် စာသား (Initial Subtitle/Text)", 
                        value="မင်္ဂလာပါ။",
                        placeholder="e.g. မင်္ဂလာပါ။",
                        scale=3
                    )
                    create_proj_btn = gr.Button("➕ ပရောဂျက်အသစ် ဖန်တီးမည် (CREATE PROJECT)", scale=2, variant="primary")

            global_status_out = gr.Markdown("ချိတ်ဆက်ထားသော လုပ်ငန်းခွင် မရှိသေးပါ။ Select a project workspace above and click Connect.")

        main_tabs = gr.Tabs()
        with main_tabs:
            from gui.tabs.transcriber import build_transcriber_tab
            transcriber_comps = build_transcriber_tab(dict(service=service, db_text=db_text, db_upd=db_upd, VENDOR_MODELS=VENDOR_MODELS, ALL_VOICES=ALL_VOICES, ONLINE_VOICES=ONLINE_VOICES, OFFLINE_VOICES=OFFLINE_VOICES, CINEMATIC_VOICES=CINEMATIC_VOICES, HYBRID_VOICES=HYBRID_VOICES, PERSONA_PRESETS=PERSONA_PRESETS))
            branch = transcriber_comps['branch']
            choices = transcriber_comps['choices']
            context = transcriber_comps['context']
            f = transcriber_comps['f']
            interactive = transcriber_comps['interactive']
            label = transcriber_comps['label']
            line = transcriber_comps['line']
            lines = transcriber_comps['lines']
            m = transcriber_comps['m']
            queue = transcriber_comps['queue']
            t_del_btn = transcriber_comps['t_del_btn']
            t_load_btn = transcriber_comps['t_load_btn']
            t_proj_list = transcriber_comps['t_proj_list']
            t_refresh_btn = transcriber_comps['t_refresh_btn']
            txc_area = transcriber_comps['txc_area']
            txc_btn = transcriber_comps['txc_btn']
            txc_engine = transcriber_comps['txc_engine']
            txc_file = transcriber_comps['txc_file']
            txc_gap_threshold = transcriber_comps['txc_gap_threshold']
            txc_lang = transcriber_comps['txc_lang']
            txc_max_words = transcriber_comps['txc_max_words']
            txc_save_btn = transcriber_comps['txc_save_btn']
            txc_status = transcriber_comps['txc_status']
            txc_table = transcriber_comps['txc_table']
            txc_vosk_model = transcriber_comps['txc_vosk_model']
            txc_whisper_model = transcriber_comps['txc_whisper_model']
            value = transcriber_comps['value']
            visible = transcriber_comps['visible']
            from gui.tabs.translator import build_translator_tab
            translator_comps = build_translator_tab(dict(service=service, db_text=db_text, db_upd=db_upd, VENDOR_MODELS=VENDOR_MODELS, ALL_VOICES=ALL_VOICES, ONLINE_VOICES=ONLINE_VOICES, OFFLINE_VOICES=OFFLINE_VOICES, CINEMATIC_VOICES=CINEMATIC_VOICES, HYBRID_VOICES=HYBRID_VOICES, PERSONA_PRESETS=PERSONA_PRESETS))
            bulk_translate_btn = translator_comps['bulk_translate_btn']
            enable_multimodal_context = translator_comps['enable_multimodal_context']
            label = translator_comps['label']
            lines = translator_comps['lines']
            load_trl_btn = translator_comps['load_trl_btn']
            quick_in = translator_comps['quick_in']
            quick_out = translator_comps['quick_out']
            quick_trl_btn = translator_comps['quick_trl_btn']
            refresh_trl_btn = translator_comps['refresh_trl_btn']
            reset_trl_prompt_btn = translator_comps['reset_trl_prompt_btn']
            save_trl_btn = translator_comps['save_trl_btn']
            save_trl_prompt_btn = translator_comps['save_trl_prompt_btn']
            trl_area = translator_comps['trl_area']
            trl_del_btn = translator_comps['trl_del_btn']
            trl_gemini_key = translator_comps['trl_gemini_key']
            trl_proj_list = translator_comps['trl_proj_list']
            trl_prompt = translator_comps['trl_prompt']
            trl_table = translator_comps['trl_table']
            value = translator_comps['value']
            from gui.tabs.srt_processing import build_srt_processing_tab
            srt_processing_comps = build_srt_processing_tab(dict(service=service, db_text=db_text, db_upd=db_upd, VENDOR_MODELS=VENDOR_MODELS, ALL_VOICES=ALL_VOICES, ONLINE_VOICES=ONLINE_VOICES, OFFLINE_VOICES=OFFLINE_VOICES, CINEMATIC_VOICES=CINEMATIC_VOICES, HYBRID_VOICES=HYBRID_VOICES, PERSONA_PRESETS=PERSONA_PRESETS))
            f = srt_processing_comps['f']
            i = srt_processing_comps['i']
            interactive = srt_processing_comps['interactive']
            label = srt_processing_comps['label']
            line = srt_processing_comps['line']
            lines = srt_processing_comps['lines']
            queue = srt_processing_comps['queue']
            status = srt_processing_comps['status']
            text = srt_processing_comps['text']
            value = srt_processing_comps['value']
            from gui.tabs.ai_auto import build_ai_auto_tab
            ai_auto_comps = build_ai_auto_tab(dict(service=service, db_text=db_text, db_upd=db_upd, VENDOR_MODELS=VENDOR_MODELS, ALL_VOICES=ALL_VOICES, ONLINE_VOICES=ONLINE_VOICES, OFFLINE_VOICES=OFFLINE_VOICES, CINEMATIC_VOICES=CINEMATIC_VOICES, HYBRID_VOICES=HYBRID_VOICES, PERSONA_PRESETS=PERSONA_PRESETS))
            actor_radio = ai_auto_comps['actor_radio']
            add_actor_btn = ai_auto_comps['add_actor_btn']
            add_del_popup = ai_auto_comps['add_del_popup']
            ai_actor_scan_btn = ai_auto_comps['ai_actor_scan_btn']
            ai_proposal_popup = ai_auto_comps['ai_proposal_popup']
            ai_proposal_table = ai_auto_comps['ai_proposal_table']
            ai_thinking_level = ai_auto_comps['ai_thinking_level']
            aia_audition_player = ai_auto_comps['aia_audition_player']
            aia_audition_status = ai_auto_comps['aia_audition_status']
            aia_del_btn = ai_auto_comps['aia_del_btn']
            aia_length_adjust = ai_auto_comps['aia_length_adjust']
            aia_proj_list = ai_auto_comps['aia_proj_list']
            aia_quick_cast_btn = ai_auto_comps['aia_quick_cast_btn']
            aia_studio_area = ai_auto_comps['aia_studio_area']
            apply_cast_btn = ai_auto_comps['apply_cast_btn']
            assign_actor_line_btn = ai_auto_comps['assign_actor_line_btn']
            btn_aoede = ai_auto_comps['btn_aoede']
            btn_charon = ai_auto_comps['btn_charon']
            btn_fenrir = ai_auto_comps['btn_fenrir']
            btn_kore = ai_auto_comps['btn_kore']
            btn_puck = ai_auto_comps['btn_puck']
            cast_actor_gender = ai_auto_comps['cast_actor_gender']
            cast_actor_name = ai_auto_comps['cast_actor_name']
            cast_mode_toggle = ai_auto_comps['cast_mode_toggle']
            cast_persona_custom = ai_auto_comps['cast_persona_custom']
            cast_persona_preset = ai_auto_comps['cast_persona_preset']
            cast_voice_dropdown = ai_auto_comps['cast_voice_dropdown']
            char_ref_audio = ai_auto_comps['char_ref_audio']
            character_registry_table = ai_auto_comps['character_registry_table']
            choices = ai_auto_comps['choices']
            close_char_manager_btn = ai_auto_comps['close_char_manager_btn']
            close_proposal_btn = ai_auto_comps['close_proposal_btn']
            conform_auto_btn = ai_auto_comps['conform_auto_btn']
            current_audition_voice = ai_auto_comps['current_audition_voice']
            delete_actor_btn = ai_auto_comps['delete_actor_btn']
            interactive = ai_auto_comps['interactive']
            label = ai_auto_comps['label']
            lines = ai_auto_comps['lines']
            load_aia_btn = ai_auto_comps['load_aia_btn']
            multi_char_group = ai_auto_comps['multi_char_group']
            new_actor_custom = ai_auto_comps['new_actor_custom']
            new_actor_gender = ai_auto_comps['new_actor_gender']
            new_actor_name = ai_auto_comps['new_actor_name']
            new_actor_preset = ai_auto_comps['new_actor_preset']
            new_actor_voice = ai_auto_comps['new_actor_voice']
            open_char_manager_btn = ai_auto_comps['open_char_manager_btn']
            proposal_apply_voice_btn = ai_auto_comps['proposal_apply_voice_btn']
            proposal_audition_player = ai_auto_comps['proposal_audition_player']
            proposal_audition_status = ai_auto_comps['proposal_audition_status']
            proposal_audition_voice = ai_auto_comps['proposal_audition_voice']
            proposal_btn_aoede = ai_auto_comps['proposal_btn_aoede']
            proposal_btn_charon = ai_auto_comps['proposal_btn_charon']
            proposal_btn_fenrir = ai_auto_comps['proposal_btn_fenrir']
            proposal_btn_kore = ai_auto_comps['proposal_btn_kore']
            proposal_btn_puck = ai_auto_comps['proposal_btn_puck']
            proposal_selected_row = ai_auto_comps['proposal_selected_row']
            prosody_prompt = ai_auto_comps['prosody_prompt']
            re_render_btn = ai_auto_comps['re_render_btn']
            refresh_aia_btn = ai_auto_comps['refresh_aia_btn']
            register_proposed_btn = ai_auto_comps['register_proposed_btn']
            render = ai_auto_comps['render']
            reset_prosody_prompt_btn = ai_auto_comps['reset_prosody_prompt_btn']
            review_table = ai_auto_comps['review_table']
            run_ai_first_btn = ai_auto_comps['run_ai_first_btn']
            save_prosody_prompt_btn = ai_auto_comps['save_prosody_prompt_btn']
            scan_pacing_btn = ai_auto_comps['scan_pacing_btn']
            selected_line_idx = ai_auto_comps['selected_line_idx']
            selected_line_txt = ai_auto_comps['selected_line_txt']
            single_char_group = ai_auto_comps['single_char_group']
            sync_ref_btn = ai_auto_comps['sync_ref_btn']
            undo_cast_btn = ai_auto_comps['undo_cast_btn']
            value = ai_auto_comps['value']
            visible = ai_auto_comps['visible']
            from gui.tabs.standard_render import build_standard_render_tab
            standard_render_comps = build_standard_render_tab(dict(service=service, db_text=db_text, db_upd=db_upd, VENDOR_MODELS=VENDOR_MODELS, ALL_VOICES=ALL_VOICES, ONLINE_VOICES=ONLINE_VOICES, OFFLINE_VOICES=OFFLINE_VOICES, CINEMATIC_VOICES=CINEMATIC_VOICES, HYBRID_VOICES=HYBRID_VOICES, PERSONA_PRESETS=PERSONA_PRESETS))
            engine_std = standard_render_comps['engine_std']
            interactive = standard_render_comps['interactive']
            label = standard_render_comps['label']
            load_std_btn = standard_render_comps['load_std_btn']
            mode_std = standard_render_comps['mode_std']
            refresh_std_btn = standard_render_comps['refresh_std_btn']
            run_std_batch_btn = standard_render_comps['run_std_batch_btn']
            std_del_btn = standard_render_comps['std_del_btn']
            std_librosa_check = standard_render_comps['std_librosa_check']
            std_no_scale_check = standard_render_comps['std_no_scale_check']
            std_proj_list = standard_render_comps['std_proj_list']
            std_review_table = standard_render_comps['std_review_table']
            std_safe_mode_check = standard_render_comps['std_safe_mode_check']
            std_strip_spk_check = standard_render_comps['std_strip_spk_check']
            std_studio_area = standard_render_comps['std_studio_area']
            from gui.tabs.dubbing_studio import build_dubbing_studio_tab
            dubbing_studio_comps = build_dubbing_studio_tab(dict(service=service, db_text=db_text, db_upd=db_upd, VENDOR_MODELS=VENDOR_MODELS, ALL_VOICES=ALL_VOICES, ONLINE_VOICES=ONLINE_VOICES, OFFLINE_VOICES=OFFLINE_VOICES, CINEMATIC_VOICES=CINEMATIC_VOICES, HYBRID_VOICES=HYBRID_VOICES, PERSONA_PRESETS=PERSONA_PRESETS))
            ai_first_ui = dubbing_studio_comps['ai_first_ui']
            apply_all_btn = dubbing_studio_comps['apply_all_btn']
            apply_btn = dubbing_studio_comps['apply_btn']
            apply_multipliers_btn = dubbing_studio_comps['apply_multipliers_btn']
            as_spoken_preview = dubbing_studio_comps['as_spoken_preview']
            auto_alt_btn = dubbing_studio_comps['auto_alt_btn']
            auto_spk_btn = dubbing_studio_comps['auto_spk_btn']
            bgm_studio = dubbing_studio_comps['bgm_studio']
            bgm_vol = dubbing_studio_comps['bgm_vol']
            bulk_prosody_area = dubbing_studio_comps['bulk_prosody_area']
            bulk_prosody_btn = dubbing_studio_comps['bulk_prosody_btn']
            bulk_prosody_input = dubbing_studio_comps['bulk_prosody_input']
            bulk_prosody_status = dubbing_studio_comps['bulk_prosody_status']
            cinematic_blend = dubbing_studio_comps['cinematic_blend']
            compile_timeline_btn = dubbing_studio_comps['compile_timeline_btn']
            conform_studio_btn = dubbing_studio_comps['conform_studio_btn']
            db_del_btn = dubbing_studio_comps['db_del_btn']
            db_proj_list = dubbing_studio_comps['db_proj_list']
            dubbed_audio_studio = dubbing_studio_comps['dubbed_audio_studio']
            dur_sel = dubbing_studio_comps['dur_sel']
            engine_studio = dubbing_studio_comps['engine_studio']
            export_srt_btn = dubbing_studio_comps['export_srt_btn']
            format_studio = dubbing_studio_comps['format_studio']
            grouper_apply_btn = dubbing_studio_comps['grouper_apply_btn']
            grouper_end = dubbing_studio_comps['grouper_end']
            grouper_scene_id = dubbing_studio_comps['grouper_scene_id']
            grouper_start = dubbing_studio_comps['grouper_start']
            grouper_status = dubbing_studio_comps['grouper_status']
            interactive = dubbing_studio_comps['interactive']
            label = dubbing_studio_comps['label']
            legacy_assignment_ui = dubbing_studio_comps['legacy_assignment_ui']
            librosa_studio = dubbing_studio_comps['librosa_studio']
            line_sel = dubbing_studio_comps['line_sel']
            load_db_btn = dubbing_studio_comps['load_db_btn']
            minus_p_s = dubbing_studio_comps['minus_p_s']
            minus_v_s = dubbing_studio_comps['minus_v_s']
            mode_info = dubbing_studio_comps['mode_info']
            mode_studio = dubbing_studio_comps['mode_studio']
            no_scale_check = dubbing_studio_comps['no_scale_check']
            persona_edit = dubbing_studio_comps['persona_edit']
            pitch_sel = dubbing_studio_comps['pitch_sel']
            plus_p_s = dubbing_studio_comps['plus_p_s']
            plus_v_s = dubbing_studio_comps['plus_v_s']
            preview_btn = dubbing_studio_comps['preview_btn']
            proj_file_q = dubbing_studio_comps['proj_file_q']
            proj_out = dubbing_studio_comps['proj_out']
            queue = dubbing_studio_comps['queue']
            ref_audio_studio = dubbing_studio_comps['ref_audio_studio']
            refresh_proj_btn = dubbing_studio_comps['refresh_proj_btn']
            regenerate_btn = dubbing_studio_comps['regenerate_btn']
            render_btn = dubbing_studio_comps['render_btn']
            reset_voice_btn = dubbing_studio_comps['reset_voice_btn']
            safe_mode_check = dubbing_studio_comps['safe_mode_check']
            save_proj_btn = dubbing_studio_comps['save_proj_btn']
            srt_file = dubbing_studio_comps['srt_file']
            srt_table = dubbing_studio_comps['srt_table']
            start_sel = dubbing_studio_comps['start_sel']
            strip_spk_check = dubbing_studio_comps['strip_spk_check']
            studio_area = dubbing_studio_comps['studio_area']
            studio_audio_out = dubbing_studio_comps['studio_audio_out']
            text_edit = dubbing_studio_comps['text_edit']
            vocal_pitch_slider = dubbing_studio_comps['vocal_pitch_slider']
            vocal_speed_slider = dubbing_studio_comps['vocal_speed_slider']
            voice_sel = dubbing_studio_comps['voice_sel']
            vol_sel = dubbing_studio_comps['vol_sel']
            from gui.tabs.video_prompter import build_video_prompter_tab
            video_prompter_comps = build_video_prompter_tab(dict(service=service, db_text=db_text, db_upd=db_upd, VENDOR_MODELS=VENDOR_MODELS, ALL_VOICES=ALL_VOICES, ONLINE_VOICES=ONLINE_VOICES, OFFLINE_VOICES=OFFLINE_VOICES, CINEMATIC_VOICES=CINEMATIC_VOICES, HYBRID_VOICES=HYBRID_VOICES, PERSONA_PRESETS=PERSONA_PRESETS))
            export_package_btn = video_prompter_comps['export_package_btn']
            export_package_file = video_prompter_comps['export_package_file']
            export_prompts_json = video_prompter_comps['export_prompts_json']
            export_prompts_txt = video_prompter_comps['export_prompts_txt']
            gen_recap_btn = video_prompter_comps['gen_recap_btn']
            gen_scene_btn = video_prompter_comps['gen_scene_btn']
            interactive = video_prompter_comps['interactive']
            label = video_prompter_comps['label']
            lines = video_prompter_comps['lines']
            prompter_prompt = video_prompter_comps['prompter_prompt']
            prompter_save_btn = video_prompter_comps['prompter_save_btn']
            prompter_srt_table = video_prompter_comps['prompter_srt_table']
            prompter_status = video_prompter_comps['prompter_status']
            prompter_table = video_prompter_comps['prompter_table']
            recap_audio_out = video_prompter_comps['recap_audio_out']
            recap_lang_sel = video_prompter_comps['recap_lang_sel']
            reset_prompter_prompt_btn = video_prompter_comps['reset_prompter_prompt_btn']
            save_prompter_prompt_btn = video_prompter_comps['save_prompter_prompt_btn']
            value = video_prompter_comps['value']
            from gui.tabs.video_processing import build_video_processing_tab
            video_processing_comps = build_video_processing_tab(dict(service=service, db_text=db_text, db_upd=db_upd, VENDOR_MODELS=VENDOR_MODELS, ALL_VOICES=ALL_VOICES, ONLINE_VOICES=ONLINE_VOICES, OFFLINE_VOICES=OFFLINE_VOICES, CINEMATIC_VOICES=CINEMATIC_VOICES, HYBRID_VOICES=HYBRID_VOICES, PERSONA_PRESETS=PERSONA_PRESETS))
            choices = video_processing_comps['choices']
            label = video_processing_comps['label']
            render_btn = video_processing_comps['render_btn']
            status = video_processing_comps['status']
            value = video_processing_comps['value']
            from gui.tabs.audio_processing import build_audio_processing_tab
            build_audio_processing_tab()
            from gui.tabs.voice_persona import build_voice_persona_tab
            vp_comps = build_voice_persona_tab(db_upd, CINEMATIC_VOICES, HYBRID_VOICES, PERSONA_PRESETS)
            vp_proj_list, vp_refresh_btn, vp_char_list, vp_load_char_btn = vp_comps["vp_proj_list"], vp_comps["vp_refresh_btn"], vp_comps["vp_char_list"], vp_comps["vp_load_char_btn"]
            vp_char_name, vp_char_gender, vp_voice, vp_persona_preset = vp_comps["vp_char_name"], vp_comps["vp_char_gender"], vp_comps["vp_voice"], vp_comps["vp_persona_preset"]
            vp_persona_custom, vp_ref_audio, vp_strategy, vp_speed = vp_comps["vp_persona_custom"], vp_comps["vp_ref_audio"], vp_comps["vp_strategy"], vp_comps["vp_speed"]
            vp_pitch, vp_text, vp_run_btn, vp_audio_out, vp_status = vp_comps["vp_pitch"], vp_comps["vp_text"], vp_comps["vp_run_btn"], vp_comps["vp_audio_out"], vp_comps["vp_status"]
            from gui.tabs.quick_tts import build_quick_tts_tab
            q_comps = build_quick_tts_tab(db_upd, ALL_VOICES, PERSONA_PRESETS)
            q_proj_list = q_comps["q_proj_list"]
            q_refresh_btn = q_comps["q_refresh_btn"]
            q_del_btn = q_comps["q_del_btn"]
            q_load_btn = q_comps["q_load_btn"]
            input_text = q_comps["input_text"]
            mode_q = q_comps["mode_q"]
            engine_q = q_comps["engine_q"]
            voice_q = q_comps["voice_q"]
            format_q = q_comps["format_q"]
            ai_persona_row_q = q_comps["ai_persona_row_q"]
            q_persona_preset = q_comps["q_persona_preset"]
            q_persona_custom = q_comps["q_persona_custom"]
            quick_btn = q_comps["quick_btn"]
            quick_audio_out = q_comps["quick_audio_out"]
            quick_db_name = q_comps["quick_db_name"]
            save_quick_to_db_btn = q_comps["save_quick_to_db_btn"]
            save_quick_status = q_comps["save_quick_status"]
            from gui.tabs.multi_lingual import build_multi_lingual_tab
            build_multi_lingual_tab()
            from gui.tabs.prosody_lab import build_prosody_lab_tab
            p_comps = build_prosody_lab_tab(service, db_upd, ONLINE_VOICES)
            p_proj_list, p_refresh_btn, p_del_btn, p_load_btn = p_comps["p_proj_list"], p_comps["p_refresh_btn"], p_comps["p_del_btn"], p_comps["p_load_btn"]
            p_line_sel, lab_voice, lab_ref, lab_source_text = p_comps["p_line_sel"], p_comps["lab_voice"], p_comps["lab_ref"], p_comps["lab_source_text"]
            lab_lang_status, lab_text, lab_style, lab_btn = p_comps["lab_lang_status"], p_comps["lab_text"], p_comps["lab_style"], p_comps["lab_btn"]
            lab_out, lab_prosody_prompt = p_comps["lab_out"], p_comps["lab_prosody_prompt"]
            save_lab_prosody_prompt_btn, reset_lab_prosody_prompt_btn = p_comps["save_lab_prosody_prompt_btn"], p_comps["reset_lab_prosody_prompt_btn"]
            from gui.tabs.system import build_system_tab
            sys_comps = build_system_tab(service, db_text, VENDOR_MODELS)
            health_out = sys_comps["health_out"]
            db_projects_out = sys_comps["db_projects_out"]
            ai_scope = sys_comps["ai_scope"]
            ai_vendor = sys_comps["ai_vendor"]
            ai_model = sys_comps["ai_model"]
            ai_rpm = sys_comps["ai_rpm"]
            ai_tpm = sys_comps["ai_tpm"]
            ai_rpd = sys_comps["ai_rpd"]
            save_ai_btn = sys_comps["save_ai_btn"]
            ai_status = sys_comps["ai_status"]
            ai_usage_out = sys_comps["ai_usage_out"]
            hist_table = sys_comps["hist_table"]
            refresh_btn = sys_comps["refresh_btn"]
            clear_hist_btn = sys_comps["clear_hist_btn"]
            clean_db_btn = sys_comps["clean_db_btn"]

        info_out = gr.Textbox(label="Status", interactive=False)


        def update_voice_choices(mode):
            """Updates Quick TTS UI based on synthesis strategy."""
            m = mode.split()[0].lower().replace("🎬", "").replace("🤖", "")
            
            engine_vis = gr.update(visible=(m in ["hybrid", "offline"]))
            ai_persona_vis = gr.update(visible=(m in ["cinematic", "ai-mode"]))
            
            voices = HYBRID_VOICES
            msg = "🔀 Hybrid: Smart Cloud-to-Local fallback."
            if m == "online": 
                voices = ONLINE_VOICES
                msg = "🌐 Online: Highest quality, requires internet."
            elif m == "offline": 
                voices = OFFLINE_VOICES
                msg = "💾 Offline: 100% Local, no internet needed."
            elif m == "espeak": 
                voices = OFFLINE_VOICES
                msg = "🔊 Espeak: Low resource, robotic speed."
            elif m in ["cinematic", "ai-mode"]: 
                voices = CINEMATIC_VOICES
                msg = "🤖 AI-Mode: High-fidelity emotional prosody using Gemini 3.1 Flash Live."
                
            return gr.update(choices=voices, value=voices[0]), msg, engine_vis, ai_persona_vis

        def update_studio_mode_ui(mode):
            """Dedicated handler for Dubbing Studio UI."""
            m = mode.split()[0].lower().replace("🎬", "").replace("🤖", "")
            engine_vis = gr.update(visible=(m in ["hybrid", "offline"]))
            ref_vis = gr.update(visible=(m in ["cinematic", "ai-mode"]))
            
            ai_first_mode = (m == "ai-first")
            legacy_vis = gr.update(visible=not ai_first_mode)
            ai_first_vis = gr.update(visible=ai_first_mode)
            
            voices = HYBRID_VOICES
            msg = "🔀 Hybrid: Smart Cloud-to-Local fallback."
            if m == "online": 
                voices = ONLINE_VOICES
                msg = "🌐 Online: Highest quality, requires internet."
            elif m == "offline": 
                voices = OFFLINE_VOICES
                msg = "💾 Offline: 100% Local, no internet needed."
            elif m == "espeak": 
                voices = OFFLINE_VOICES
                msg = "🔊 Espeak: Low resource, robotic speed."
            elif m in ["cinematic", "ai-mode"]: 
                voices = CINEMATIC_VOICES
                msg = "🤖 AI-Mode: Pro-tier synthesis via Gemini 3.1 Flash Live (Emotional & Expressive)."
            elif m == "ai-first":
                voices = CINEMATIC_VOICES
                msg = "🚀 AI-First: Single-Pass Multimodal Dubbing with duration-constrained translation."
                
            return gr.update(choices=voices, value=voices[0]), msg, engine_vis, ref_vis, gr.update(visible=False), legacy_vis, ai_first_vis

        def adjust_val(val, delta, min_v, max_v):
            return max(min_v, min(max_v, round(val + delta, 1) if isinstance(val, float) else val + delta))

        def apply_all(df, v, p, vol, persona):
            for i in range(len(df)): 
                service.voice_map[i] = v
                service.pitch_map[i] = p
                service.volume_map[i] = vol
                service.voice_persona_map[i] = persona
                df.at[i, "Voice"] = v
                df.at[i, "Pitch"] = p
                df.at[i, "Vol"] = vol
                df.at[i, "Persona"] = persona
            return df, f"✨ Applied settings to ALL {len(df)} lines."

        def auto_alt(df, mode):
            m = mode.split()[0].lower()
            voices = CINEMATIC_VOICES if m == "cinematic" else ONLINE_VOICES
            for i in range(len(df)): 
                v = voices[i % len(voices)]
                service.voice_map[i] = v
                df.at[i, "Voice"] = v
            return df, f"🔀 Alternated between {len(voices)} voices."

        mode_studio.change(update_studio_mode_ui, [mode_studio], [voice_sel, mode_info, engine_studio, ref_audio_studio, bulk_prosody_area, legacy_assignment_ui, ai_first_ui], queue=False)
        mode_q.change(update_voice_choices, [mode_q], [voice_q, info_out, engine_q, ai_persona_row_q], queue=False) 
        
        # Cast Mode Toggle
        def toggle_cast_mode(mode):
            is_single = (mode == "Single Character")
            return gr.update(visible=is_single), gr.update(visible=not is_single)
        cast_mode_toggle.change(toggle_cast_mode, [cast_mode_toggle], [single_char_group, multi_char_group], queue=False)
        

        line_sel.change(
            service.on_line_selection, 
            [line_sel, srt_table], 
            [voice_sel, pitch_sel, vocal_pitch_slider, start_sel, dur_sel, text_edit, vol_sel, vocal_speed_slider, ref_audio_studio, persona_edit, dubbed_audio_studio, as_spoken_preview],
            queue=False
        )
        apply_btn.click(service.apply_voice_assignment, [srt_table, line_sel, voice_sel, pitch_sel, start_sel, dur_sel, text_edit, vol_sel, vocal_speed_slider, ref_audio_studio, persona_edit], [srt_table, info_out])
        
        conform_auto_btn.click(
            service.conform_project_subtitles_ui, 
            [review_table], 
            [review_table, srt_table, prompter_srt_table, info_out]
        )
        conform_studio_btn.click(
            service.conform_project_subtitles_ui, 
            [srt_table], 
            [review_table, srt_table, prompter_srt_table, info_out]
        )
        
        bulk_prosody_btn.click(service.bulk_link_prosody, [srt_table, bulk_prosody_input], [srt_table, bulk_prosody_status])
        
        # Steppers for Studio
        minus_p_s.click(lambda x: x-1, [pitch_sel], [pitch_sel], queue=False)
        plus_p_s.click(lambda x: x+1, [pitch_sel], [pitch_sel], queue=False)
        minus_v_s.click(lambda x: round(x-0.1, 1), [vol_sel], [vol_sel], queue=False)
        plus_v_s.click(lambda x: round(x+0.1, 1), [vol_sel], [vol_sel], queue=False)
        # Translation Integration
        
        export_srt_btn.click(service.export_srt, [srt_table], [proj_out, info_out])
        export_srt_btn.click(lambda: gr.update(visible=True), None, proj_out, queue=False)
        
        srt_file.change(service.on_srt_upload, [srt_file], [studio_area, srt_table, line_sel, info_out])
        apply_all_btn.click(apply_all, [srt_table, voice_sel, pitch_sel, vol_sel, persona_edit], [srt_table, info_out])
        reset_voice_btn.click(service.reset_studio_state, [srt_table], [srt_table, info_out])
        auto_alt_btn.click(auto_alt, [srt_table, mode_studio], [srt_table, info_out])
        auto_spk_btn.click(service.auto_assign_speakers, [srt_table, mode_studio], [srt_table, info_out])
        grouper_apply_btn.click(
            service.group_lines_as_scene, 
            [srt_table, grouper_start, grouper_end, grouper_scene_id], 
            [srt_table, grouper_status]
        )
        # Bidirectional Timeline Save & Sync
        def save_and_sync_dubbing(df):
            path, msg = service.save_project(df)
            return path, msg, df

        def save_and_sync_prompter(prompter_df):
            """Fix C2: Save only scene_id/text/persona from prompter table back to dubbing branch.
            Does NOT pass the prompter_df (wrong columns) to save_project()."""
            if not service.current_project_id or prompter_df is None:
                return gr.update(visible=False), "❌ No project loaded.", prompter_df
            try:
                db_data = service.db.load_project(service.current_project_id, 'dubbing')
                if not db_data:
                    return gr.update(visible=False), "❌ Project data not found.", prompter_df
                db_lines = db_data.get("lines", [])
                for i, row in prompter_df.iterrows():
                    if i < len(db_lines):
                        db_lines[i]["scene_id"] = str(row.get("Scene", ""))
                        db_lines[i]["text"] = str(row.get("Text", db_lines[i].get("text", "")))
                        db_lines[i]["persona"] = str(row.get("Persona", db_lines[i].get("persona", "")))
                        service.scene_map[i] = str(row.get("Scene", ""))
                service.db.save_project_state(service.current_project_id, db_lines, 'dubbing')
                return gr.update(visible=False), f"✅ Scene assignments & text saved to dubbing branch ({len(db_lines)} lines). Voice/pitch/speed metadata preserved.", prompter_df
            except Exception as e:
                logger.error(f"save_and_sync_prompter failed: {e}")
                return gr.update(visible=False), f"❌ Save failed: {e}", prompter_df

        save_proj_btn.click(save_and_sync_dubbing, srt_table, [proj_out, info_out, prompter_srt_table])
        save_proj_btn.click(lambda: gr.update(visible=True), None, proj_out, queue=False)

        prompter_save_btn.click(save_and_sync_prompter, prompter_srt_table, [proj_out, info_out, srt_table])
        prompter_save_btn.click(lambda: gr.update(visible=True), None, proj_out, queue=False)

        proj_file_q.change(service.load_project, [proj_file_q, srt_table], [srt_table, info_out], queue=False)
        refresh_proj_btn.click(lambda: service.list_db_projects()[1], None, [db_proj_list], queue=False)
        # Fix C2: Removed duplicate legacy load_from_db binding. load_db_btn is now bound only at
        # line ~5891 via load_from_db_timeline which correctly loads the 'dubbing' branch.
        srt_table.change(service.sync_table_to_state, [srt_table], [info_out], queue=False)
        
        mode_studio.change(service.update_studio_mode, [mode_studio], [engine_studio, persona_edit, ref_audio_studio, mode_info, voice_sel], queue=False)
        
        preview_btn.click(service.synthesize_studio_preview, [srt_table, srt_file, bgm_studio, engine_studio, format_studio, bgm_vol, mode_studio, strip_spk_check, safe_mode_check, librosa_studio, no_scale_check, line_sel], [studio_audio_out, info_out, hist_table])
        render_btn.click(service.synthesize_studio, [srt_table, srt_file, bgm_studio, engine_studio, format_studio, bgm_vol, mode_studio, strip_spk_check, safe_mode_check, librosa_studio, no_scale_check], [studio_audio_out, info_out, hist_table])
        quick_btn.click(service.synthesize_one_shot, [input_text, voice_q, format_q, mode_q, q_persona_preset, q_persona_custom], [quick_audio_out, info_out, hist_table])
        save_quick_to_db_btn.click(
            service.save_quick_tts_to_db, 
            [quick_db_name, voice_q, format_q], 
            [save_quick_status, db_proj_list, q_proj_list, t_proj_list, trl_proj_list, std_proj_list, aia_proj_list, p_proj_list, vp_proj_list]
        )
        lab_btn.click(service.synthesize_lab, [lab_text, lab_ref, lab_voice, lab_style], [lab_out, info_out, hist_table])
        # txc_btn.click is registered below to chain reactive UI project dropdown updates
        txc_save_btn.click(service.save_transcription_edits, [txc_table], [txc_status])
        
        gen_scene_btn.click(service.run_prompter_analysis, [prompter_srt_table, recap_lang_sel], [prompter_table, prompter_status, recap_audio_out])
        gen_recap_btn.click(service.run_prompter_analysis, [prompter_srt_table, recap_lang_sel], [prompter_table, prompter_status, recap_audio_out])
        export_prompts_txt.click(service.export_prompts_to_txt, [prompter_table], [prompter_status])
        export_prompts_json.click(service.export_prompts_to_json, [prompter_table], [prompter_status])
        export_package_btn.click(
            lambda: (gr.update(visible=False), "⏳ Compiling dubbed mixdown and generating production ZIP package... Please wait."),
            None,
            [export_package_file, prompter_status],
            queue=False
        ).then(
            service.export_production_package,
            [prompter_table],
            [export_package_file, prompter_status]
        )

        # Multi-page Loaders (Strict Responsibility)
        # Quick TTS & Prosody Lab: Load only for reference or single-line context
        # Multi-page Loaders (Strict Responsibility)
        q_load_btn.click(service.load_for_quick_tts, [q_proj_list], [input_text, info_out], queue=False)
        t_load_btn.click(service.load_for_transcription, [t_proj_list], [txc_file, txc_status, txc_table, txc_area], queue=False)
        p_load_btn.click(service.load_for_prosody, [p_proj_list], [lab_ref, info_out, lab_text, lab_source_text, lab_voice, p_line_sel], queue=False)
        p_line_sel.change(service.on_prosody_line_change, [p_line_sel], [lab_ref, lab_text, lab_source_text, lab_voice, lab_lang_status], queue=False)
        lab_text.change(service.check_myanmar, [lab_text], [lab_lang_status], queue=False)

        # Translator: Strictly for Neural Translation tasks
        refresh_trl_btn.click(lambda: service.list_db_projects()[1], None, [trl_proj_list], queue=False)
        load_trl_btn.click(service.load_for_translation, [trl_proj_list], [trl_table, info_out, trl_area], queue=False)
        bulk_translate_btn.click(service.bulk_translate_gemini, [trl_table, trl_gemini_key, enable_multimodal_context], [trl_table, info_out])
        quick_trl_btn.click(service.translate_one_line, [quick_in], [quick_out])
        save_trl_btn.click(service.save_translations, [trl_table], [info_out], queue=False)

        # ── AI-FIRST & DECOUPLED STUDIO EVENT HANDLERS ──
        # Custom Actor preset/custom prompt visibility
        cast_persona_preset.change(
            lambda val: gr.update(visible=(val == "Custom Prompt"), interactive=True),
            [cast_persona_preset], [cast_persona_custom], queue=False
        )
        new_actor_preset.change(
            lambda val: gr.update(visible=(val == "Custom Prompt"), interactive=True),
            [new_actor_preset], [new_actor_custom], queue=False
        )

        # Intelligent Gender & AI Voice Alignment (ကျား/မ နှင့် AI အသံ တိုက်ရိုက်ချိတ်ဆက်မှုစနစ်)
        def on_voice_change_gender_match(voice):
            if not voice:
                return gr.update()
            voice_lower = voice.lower()
            if "aoede" in voice_lower or "kore" in voice_lower:
                return "Female"
            elif "puck" in voice_lower or "charon" in voice_lower or "fenrir" in voice_lower:
                return "Male"
            return gr.update()

        def on_gender_change_voice_match(gender, current_voice):
            if not current_voice or not gender:
                return gr.update()
            voice_lower = current_voice.lower()
            if gender == "Female":
                if "puck" in voice_lower or "charon" in voice_lower or "fenrir" in voice_lower:
                    return "Aoede 🤖"
            elif gender == "Male":
                if "aoede" in voice_lower or "kore" in voice_lower:
                    return "Puck 🤖"
            return gr.update()

        cast_voice_dropdown.input(on_voice_change_gender_match, [cast_voice_dropdown], [cast_actor_gender], queue=False)
        cast_actor_gender.input(on_gender_change_voice_match, [cast_actor_gender, cast_voice_dropdown], [cast_voice_dropdown], queue=False)

        new_actor_voice.input(on_voice_change_gender_match, [new_actor_voice], [new_actor_gender], queue=False)
        new_actor_gender.input(on_gender_change_voice_match, [new_actor_gender, new_actor_voice], [new_actor_voice], queue=False)

        vp_voice.input(on_voice_change_gender_match, [vp_voice], [vp_char_gender], queue=False)
        vp_char_gender.input(on_gender_change_voice_match, [vp_char_gender, vp_voice], [vp_voice], queue=False)

        # Selection of actor in Character Registry
        def select_actor(evt: gr.SelectData, registry):
            if registry is None or registry.empty:
                return "", "Female", CINEMATIC_VOICES[0], PERSONA_PRESETS[0], gr.update(visible=False, value=""), None
            row = evt.index[0]
            name = registry.iloc[row]["Name"]
            gender = registry.iloc[row]["Gender"]
            voice = registry.iloc[row]["Voice"]
            persona = registry.iloc[row]["Persona"]
            preset = persona if persona in PERSONA_PRESETS else "Custom Prompt"
            custom_val = persona if preset == "Custom Prompt" else ""
            custom_vis = gr.update(visible=(preset == "Custom Prompt"), value=custom_val)
            
            # Query db for reference_audio
            ref_audio_path = None
            try:
                db_chars = service.db.get_character_registry(service.current_project_id)
                for c in db_chars:
                    if c["character_name"] == name:
                        r_path = c.get("reference_audio", "")
                        if r_path and os.path.exists(r_path):
                            ref_audio_path = r_path
                        break
            except Exception:
                pass
                
            return name, gender, voice, preset, custom_vis, ref_audio_path

        character_registry_table.select(
            select_actor, 
            [character_registry_table], 
            [cast_actor_name, cast_actor_gender, cast_voice_dropdown, cast_persona_preset, cast_persona_custom, char_ref_audio]
        )

        sync_ref_btn.click(
            service.sync_character_reference_audio,
            [cast_actor_name, char_ref_audio],
            [cast_actor_gender, cast_voice_dropdown, cast_persona_preset, cast_persona_custom, char_ref_audio, info_out]
        )

        # Apply cast parameters
        apply_cast_btn.click(
            service.apply_actor_cast,
            [character_registry_table, cast_actor_name, cast_actor_gender, cast_voice_dropdown, cast_persona_preset, cast_persona_custom],
            [character_registry_table, review_table, info_out]
        )

        # ── actor_radio: Quick-Cast Radio in Step 2 ──
        # Refresh radio choices whenever the Registry table changes
        def refresh_actor_radio(registry_df):
            if registry_df is None or registry_df.empty:
                return gr.update(choices=[], value=None)
            names = []
            for _, row in registry_df.iterrows():
                name = str(row.get("Name", "")).strip()
                voice = str(row.get("Voice", "")).strip()
                gender = str(row.get("Gender", "")).strip()
                gender_icon = "♀" if gender.lower() == "female" else ("♂" if gender.lower() == "male" else "·")
                if name:
                    names.append(f"{gender_icon} {name}  [{voice}]")
            return gr.update(choices=names, value=names[0] if names else None)

        character_registry_table.change(
            refresh_actor_radio,
            [character_registry_table],
            [actor_radio],
            queue=False
        )

        # When user picks a radio option, sync cast_actor_name (strip the label decoration)
        def on_actor_radio_select(choice):
            if not choice:
                return ""
            # Format is "♀ Name  [Voice]" — extract the Name part
            try:
                name = choice.split("  [")[0].strip()
                # Remove gender icon prefix (first char + space)
                name = name[2:].strip() if len(name) > 2 else name
            except Exception:
                name = choice
            return name

        actor_radio.change(
            on_actor_radio_select,
            [actor_radio],
            [cast_actor_name],
            queue=False
        )


        # Row selection listener for Review Board (single-click fallback)
        def select_review_line(evt: gr.SelectData):
            row = evt.index[0]
            return row, f"L{row+1}"

        review_table.select(
            select_review_line,
            None,
            [selected_line_idx, selected_line_txt],
            queue=False
        )

        # Checkbox batch-selection display: update selected_line_txt when Select column changes
        def update_selected_lines_display(df):
            if df is None or df.empty or "Select" not in df.columns:
                return "None Selected"
            checked = []
            for idx, row in df.iterrows():
                val = row["Select"]
                if val is True or str(val).lower() == "true" or val == 1 or val == 1.0:
                    checked.append(f"L{idx+1}")
            if not checked:
                return "None Selected"
            if len(checked) == 1:
                return checked[0]
            return f"{', '.join(checked)}  ({len(checked)} lines selected)"

        review_table.change(
            update_selected_lines_display,
            [review_table],
            [selected_line_txt],
            queue=False
        )

        # Assign Actor to Line click handler
        assign_actor_line_btn.click(
            service.assign_actor_to_line,
            [character_registry_table, review_table, cast_actor_name, selected_line_idx],
            [character_registry_table, review_table, info_out]
        )

        # Undo Cast click handler
        undo_cast_btn.click(
            service.undo_last_cast,
            [character_registry_table, review_table],
            [character_registry_table, review_table, info_out]
        )

        # Voice Audition buttons (main audition section)
        def set_aoede(): return "Aoede", "⏳ Preparing/playing Aoede voice preview..."
        def set_kore(): return "Kore", "⏳ Preparing/playing Kore voice preview..."
        def set_puck(): return "Puck", "⏳ Preparing/playing Puck voice preview..."
        def set_charon(): return "Charon", "⏳ Preparing/playing Charon voice preview..."
        def set_fenrir(): return "Fenrir", "⏳ Preparing/playing Fenrir voice preview..."

        btn_aoede.click(
            set_aoede, None, [current_audition_voice, aia_audition_status], queue=False
        ).then(service.play_audition_voice_ui, [current_audition_voice], [aia_audition_player, aia_audition_status])
        btn_kore.click(
            set_kore, None, [current_audition_voice, aia_audition_status], queue=False
        ).then(service.play_audition_voice_ui, [current_audition_voice], [aia_audition_player, aia_audition_status])
        btn_puck.click(
            set_puck, None, [current_audition_voice, aia_audition_status], queue=False
        ).then(service.play_audition_voice_ui, [current_audition_voice], [aia_audition_player, aia_audition_status])
        btn_charon.click(
            set_charon, None, [current_audition_voice, aia_audition_status], queue=False
        ).then(service.play_audition_voice_ui, [current_audition_voice], [aia_audition_player, aia_audition_status])
        btn_fenrir.click(
            set_fenrir, None, [current_audition_voice, aia_audition_status], queue=False
        ).then(service.play_audition_voice_ui, [current_audition_voice], [aia_audition_player, aia_audition_status])

        # ── Proposal Popup: Inline Audition Buttons ──
        # Helper: set proposal_audition_voice state + instant status, then play audio
        def set_proposal_voice(name):
            VOICE_LABEL = {
                "Aoede": "Aoede (Female)", "Kore": "Kore (Female)",
                "Puck": "Puck (Male)", "Charon": "Charon (Male)", "Fenrir": "Fenrir (Male)"
            }
            label = VOICE_LABEL.get(name, name)
            return name, gr.update(visible=True), f"⏳ Preparing {label} preview..."

        def make_proposal_audition_click(voice_name):
            return lambda: set_proposal_voice(voice_name)

        for p_btn, v_name in [
            (proposal_btn_aoede,  "Aoede"),
            (proposal_btn_kore,   "Kore"),
            (proposal_btn_puck,   "Puck"),
            (proposal_btn_charon, "Charon"),
            (proposal_btn_fenrir, "Fenrir"),
        ]:
            p_btn.click(
                make_proposal_audition_click(v_name),
                None,
                [proposal_audition_voice, proposal_audition_player, proposal_audition_status],
                queue=False
            ).then(
                service.play_audition_voice_ui,
                [proposal_audition_voice],
                [proposal_audition_player, proposal_audition_status]
            )

        # Capture selected row in proposal table
        def select_proposal_row(evt: gr.SelectData):
            row = evt.index[0]
            voice_choices = ["Aoede 🤖", "Kore 🤖", "Puck 🤖", "Charon 🤖", "Fenrir 🤖"]
            return row, f"▶ Row {row+1} selected. Audition a voice, then click 🎯 Apply Voice to Row."

        ai_proposal_table.select(
            select_proposal_row,
            None,
            [proposal_selected_row, proposal_audition_status],
            queue=False
        )

        # Apply auditioned voice to the selected proposal row
        def apply_voice_to_proposal_row(df, row_idx, voice_name):
            import pandas as pd
            if df is None or df.empty:
                return df, "❌ Proposal table is empty."
            row_idx = int(row_idx)
            if row_idx < 0 or row_idx >= len(df):
                return df, "❌ Please select a row in the proposal table first."
            if not voice_name:
                return df, "❌ Please audition a voice first."
            # Normalize: strip emoji suffix the user may have already edited in
            clean_voice = voice_name.split()[0] if voice_name else "Kore"
            canonical = f"{clean_voice} 🤖"
            df = df.copy()
            df.at[row_idx, "Suggested Voice"] = canonical
            return df, f"✅ Set row {row_idx+1} ({df.at[row_idx, 'Name']}) → {canonical}"

        proposal_apply_voice_btn.click(
            apply_voice_to_proposal_row,
            [ai_proposal_table, proposal_selected_row, proposal_audition_voice],
            [ai_proposal_table, proposal_audition_status],
            queue=False
        )

        # Quick Cast button handler
        aia_quick_cast_btn.click(
            service.quick_cast_prep_ui,
            [current_audition_voice],
            [add_del_popup, new_actor_voice, new_actor_gender, new_actor_name],
            queue=False
        )

        # Manage Custom Actors popup toggle buttons
        open_char_manager_btn.click(
            lambda: gr.update(visible=True),
            None,
            [add_del_popup],
            queue=False
        )
        close_char_manager_btn.click(
            lambda: gr.update(visible=False),
            None,
            [add_del_popup],
            queue=False
        )

        # Add & Delete Actor
        add_actor_btn.click(
            service.add_custom_actor,
            [character_registry_table, new_actor_name, new_actor_gender, new_actor_voice, new_actor_preset, new_actor_custom],
            [character_registry_table, review_table, info_out, new_actor_name]
        )
        delete_actor_btn.click(
            service.delete_custom_actor,
            [character_registry_table, cast_actor_name],
            [character_registry_table, review_table, info_out]
        )

        # AI-Auto loaders and scan
        refresh_aia_btn.click(lambda: service.list_db_projects()[1], None, [aia_proj_list], queue=False)
        load_aia_btn.click(
            service.load_for_aia_studio,
            [aia_proj_list],
            [character_registry_table, review_table, aia_studio_area, info_out]
        )
        ai_actor_scan_btn.click(
            lambda: (pd.DataFrame(columns=["Name", "Gender", "Suggested Voice", "Persona", "Line Indices"]), gr.update(visible=True), "⏳ Gemini is scanning script audio and mapping speaking characters... Please wait (15-20 seconds)."),
            None,
            [ai_proposal_table, ai_proposal_popup, info_out],
            queue=False
        ).then(
            service.scan_actors_ai_first,
            [review_table],
            [ai_proposal_table, ai_proposal_popup, info_out]
        )
        close_proposal_btn.click(
            lambda: gr.update(visible=False),
            None,
            [ai_proposal_popup],
            queue=False
        )
        register_proposed_btn.click(
            service.register_proposed_actors_ui,
            [ai_proposal_table],
            [character_registry_table, review_table, ai_proposal_popup, info_out]
        )
        run_ai_first_btn.click(
            service.run_ai_first_batch_ui,
            [cast_mode_toggle, cast_voice_dropdown, cast_persona_preset, cast_actor_name, character_registry_table, review_table, aia_length_adjust, ai_thinking_level],
            [review_table, info_out]
        )
        re_render_btn.click(
            service.re_render_ai_first_lines,
            [review_table, aia_length_adjust, ai_thinking_level],
            [review_table, info_out]
        )
        scan_pacing_btn.click(
            service.scan_pacing_safety,
            [review_table],
            [review_table, info_out],
            queue=False
        )

        # Standard Render loaders and render
        refresh_std_btn.click(lambda: service.list_db_projects()[1], None, [std_proj_list], queue=False)
        load_std_btn.click(
            service.load_for_std_studio,
            [std_proj_list],
            [std_review_table, std_studio_area, info_out],
            queue=False
        )
        run_std_batch_btn.click(
            service.synthesize_studio,
            [std_review_table, srt_file, bgm_studio, engine_std, format_studio, bgm_vol, mode_std, std_strip_spk_check, std_safe_mode_check, std_librosa_check, std_no_scale_check],
            [studio_audio_out, info_out, hist_table]
        )

        # Refined Dubbing Studio timeline assembly & vocal multiplier clicks
        refresh_proj_btn.click(lambda: service.list_db_projects()[1], None, [db_proj_list], queue=False)
        load_db_btn.click(
            service.load_from_db_timeline,
            [db_proj_list],
            [srt_table, info_out, line_sel, studio_area],
            queue=False
        )
        
        apply_multipliers_btn.click(
            service.apply_vocal_multipliers_ui,
            [srt_table, line_sel, vocal_pitch_slider, vocal_speed_slider],
            [srt_table, info_out, dubbed_audio_studio]
        )
        
        regenerate_btn.click(
            service.regenerate_selected_line_ui,
            [srt_table, line_sel, text_edit, voice_sel, persona_edit],
            [review_table, srt_table, prompter_srt_table, as_spoken_preview, dubbed_audio_studio, info_out]
        )
        
        compile_timeline_btn.click(
            service.compile_master_timeline_ui,
            [srt_table, bgm_studio, format_studio, bgm_vol, cinematic_blend],
            [studio_audio_out, info_out]
        )
        
        # 🔌 Universal Workspace Controller Click Handlers
        global_load_btn.click(
            service.connect_global_workspace,
            [global_proj_dropdown],
            [
                global_status_out,
                txc_file, txc_table, txc_area,
                trl_table, trl_area,
                character_registry_table, review_table, aia_studio_area,
                std_review_table, std_studio_area,
                srt_table, line_sel, studio_area, prompter_table, recap_audio_out,
                prompter_srt_table
            ]
        )

        create_proj_btn.click(
            service.create_new_project_workspace,
            [new_proj_name, new_proj_text],
            [global_status_out, global_proj_dropdown, q_proj_list, p_proj_list, t_proj_list, trl_proj_list, db_proj_list, aia_proj_list, std_proj_list, vp_proj_list]
        )

        def global_refresh_all():
            _, upd = service.list_db_projects()
            status = service.get_status()
            usage = service.get_usage_tracker()
            hist = service.get_history_data()
            return upd, upd, upd, upd, upd, upd, upd, upd, upd, status, usage, hist

        global_refresh_btn.click(
            global_refresh_all,
            None,
            [global_proj_dropdown, q_proj_list, p_proj_list, t_proj_list, trl_proj_list, db_proj_list, aia_proj_list, std_proj_list, vp_proj_list, health_out, ai_usage_out, hist_table],
            queue=False
        )

        for r_btn in [q_refresh_btn, p_refresh_btn, t_refresh_btn, refresh_trl_btn, refresh_proj_btn, refresh_aia_btn, refresh_std_btn, refresh_btn, vp_refresh_btn]:
            r_btn.click(global_refresh_all, None, [global_proj_dropdown, q_proj_list, p_proj_list, t_proj_list, trl_proj_list, db_proj_list, aia_proj_list, std_proj_list, vp_proj_list, health_out, ai_usage_out, hist_table], queue=False)

        txc_btn.click(
            service.run_transcription,
            [txc_file, txc_lang, txc_engine, txc_gap_threshold, txc_max_words, txc_whisper_model, txc_vosk_model],
            [txc_area, txc_status, txc_table]
        ).then(
            global_refresh_all,
            None,
            [global_proj_dropdown, q_proj_list, p_proj_list, t_proj_list, trl_proj_list, db_proj_list, aia_proj_list, std_proj_list, vp_proj_list, health_out, ai_usage_out, hist_table]
        )

        def global_delete_and_refresh(choice):
            msg = service.delete_db_project(choice)
            _, upd = service.list_db_projects()
            return upd, upd, upd, upd, upd, upd, upd, upd, upd, msg

        global_del_btn.click(
            global_delete_and_refresh,
            [global_proj_dropdown],
            [global_proj_dropdown, q_proj_list, p_proj_list, t_proj_list, trl_proj_list, db_proj_list, aia_proj_list, std_proj_list, vp_proj_list, global_status_out]
        )

        def clean_all_and_refresh():
            msg = service.clear_full_database()
            hist = service.get_history_data()
            db_text, upd = service.list_db_projects()
            return hist, db_text, upd, upd, upd, upd, upd, upd, upd, upd, upd, msg

        for btn, inp in zip([q_del_btn, p_del_btn, t_del_btn, trl_del_btn, db_del_btn, aia_del_btn, std_del_btn], 
                            [q_proj_list, p_proj_list, t_proj_list, trl_proj_list, db_proj_list, aia_proj_list, std_proj_list]):
            btn.click(global_delete_and_refresh, [inp], [global_proj_dropdown, q_proj_list, p_proj_list, t_proj_list, trl_proj_list, db_proj_list, aia_proj_list, std_proj_list, vp_proj_list, info_out])

        clear_hist_btn.click(lambda: (service.clear_db_history(), service.get_history_data()), None, [info_out, hist_table], queue=False)
        clean_db_btn.click(clean_all_and_refresh, None, [hist_table, db_projects_out, global_proj_dropdown, q_proj_list, p_proj_list, t_proj_list, trl_proj_list, db_proj_list, aia_proj_list, std_proj_list, vp_proj_list, info_out])

        save_ai_btn.click(service.save_ai_config, [ai_model, ai_rpm, ai_tpm, ai_rpd, ai_vendor, ai_scope], [ai_status], queue=False)
        
        def update_ai_ui(v, s):
            cfg = service.get_ai_config(v, scope=s)
            return (
                gr.update(choices=VENDOR_MODELS.get(v, []), value=cfg["model"]),
                cfg["rpm"], 
                cfg["tpm"], 
                cfg["rpd"],
                f"Current {s}: {v} ({cfg['model']})"
            )

        ai_vendor.change(update_ai_ui, [ai_vendor, ai_scope], [ai_model, ai_rpm, ai_tpm, ai_rpd, ai_status], queue=False)
        ai_scope.change(update_ai_ui, [ai_vendor, ai_scope], [ai_model, ai_rpm, ai_tpm, ai_rpd, ai_status], queue=False)
        # --- Context-Proximate AI System Prompt Event Handlers ---
        
        # 1. Translation System Prompt
        def on_save_trl_prompt(prompt):
            msg = service.save_ai_prompt("translation", prompt)
            return msg
        def on_reset_trl_prompt():
            prompt, msg = service.reset_ai_prompt("translation")
            return prompt, msg
        
        save_trl_prompt_btn.click(on_save_trl_prompt, [trl_prompt], [info_out], queue=False)
        reset_trl_prompt_btn.click(on_reset_trl_prompt, None, [trl_prompt, info_out], queue=False)
        
        # 2. Prosody System Prompt (Synchronized across AI-Auto and Prosody Lab)
        def on_save_prosody_prompt(prompt):
            msg = service.save_ai_prompt("prosody", prompt)
            return prompt, prompt, msg
        def on_reset_prosody_prompt():
            prompt, msg = service.reset_ai_prompt("prosody")
            return prompt, prompt, msg
            
        save_prosody_prompt_btn.click(on_save_prosody_prompt, [prosody_prompt], [prosody_prompt, lab_prosody_prompt, info_out], queue=False)
        reset_prosody_prompt_btn.click(on_reset_prosody_prompt, None, [prosody_prompt, lab_prosody_prompt, info_out], queue=False)
        
        save_lab_prosody_prompt_btn.click(on_save_prosody_prompt, [lab_prosody_prompt], [prosody_prompt, lab_prosody_prompt, info_out], queue=False)
        reset_lab_prosody_prompt_btn.click(on_reset_prosody_prompt, None, [prosody_prompt, lab_prosody_prompt, info_out], queue=False)
        
        # 3. Prompter System Prompt
        def on_save_prompter_prompt(prompt):
            msg = service.save_ai_prompt("prompter", prompt)
            return msg
        def on_reset_prompter_prompt():
            prompt, msg = service.reset_ai_prompt("prompter")
            return prompt, msg
            
        save_prompter_prompt_btn.click(on_save_prompter_prompt, [prompter_prompt], [info_out], queue=False)
        reset_prompter_prompt_btn.click(on_reset_prompter_prompt, None, [prompter_prompt, info_out], queue=False)

        def refresh_ui_handler():
            hist = service.get_history_data()
            db_text, db_upd = service.list_db_projects()
            status = service.get_status()
            usage = service.get_usage_tracker()
            return (
                hist, db_text, db_upd, db_upd, db_upd, db_upd, db_upd, db_upd, db_upd, db_upd,
                status, usage
            )

        refresh_btn.click(
            refresh_ui_handler,
            None,
            [hist_table, db_projects_out, db_proj_list, trl_proj_list, q_proj_list, p_proj_list, t_proj_list, aia_proj_list, std_proj_list, vp_proj_list, health_out, ai_usage_out],
            queue=False
        )

        # --- Voice & Persona Test Tab Event Handlers ---
        vp_proj_list.change(
            service.get_project_characters,
            [vp_proj_list],
            [vp_char_list],
            queue=False
        )
        
        vp_load_char_btn.click(
            service.load_character_details_for_test,
            [vp_proj_list, vp_char_list],
            [vp_char_name, vp_char_gender, vp_voice, vp_persona_preset, vp_persona_custom, vp_ref_audio],
            queue=False
        )
        
        vp_persona_preset.change(
            lambda val: gr.update(visible=(val == "Custom Prompt"), interactive=True),
            [vp_persona_preset],
            [vp_persona_custom],
            queue=False
        )
        
        vp_run_btn.click(
            service.synthesize_voice_persona_audition,
            [vp_text, vp_char_name, vp_char_gender, vp_voice, vp_persona_preset, vp_persona_custom, vp_ref_audio, vp_speed, vp_pitch, vp_strategy],
            [vp_audio_out, vp_status, hist_table]
        )
        exit_btn.click(shutdown_program)

    return demo

if __name__ == "__main__":
    port = int(os.environ.get("MMTTS_PORT", 7860))
    create_ui().launch(server_name="127.0.0.1", server_port=port, inbrowser=True, quiet=True, css=CSS)
