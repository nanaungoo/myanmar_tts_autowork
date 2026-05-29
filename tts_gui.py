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
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&display=swap');

body, .gradio-container {
    background-color: #0b0d10 !important;
    color: #e2e8f0 !important;
    font-family: 'Outfit', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif !important;
}

/* Glassmorphic Panel Cards */
.gr-box, .gr-form, .stats-box, table, td, th, tr, textarea, input, select, .gr-input, .gr-dropdown, .tab-nav, .tabitem, .gr-panel, .dataframe { 
    background-color: #13171e !important;
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    color: #f1f5f9 !important;
    border-radius: 12px !important;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.25) !important;
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
}

/* Hover effects for inputs and boxes */
textarea:focus, input:focus, select:focus, .gr-dropdown:focus {
    border-color: #00B4D8 !important;
    box-shadow: 0 0 0 3px rgba(0, 180, 216, 0.15) !important;
}

/* Navigation Tabs optimization */
.tab-nav {
    background: #0f1218 !important;
    border-bottom: 2px solid rgba(255, 255, 255, 0.05) !important;
    padding: 6px !important;
    gap: 8px !important;
}

.tab-nav button {
    border-radius: 8px !important;
    font-weight: 600 !important;
    letter-spacing: 0.3px !important;
    padding: 10px 16px !important;
    color: #94a3b8 !important;
    border: none !important;
    transition: all 0.2s ease !important;
}

.tab-nav button.selected {
    background: linear-gradient(135deg, #7209b7 0%, #3f37c9 100%) !important;
    color: #ffffff !important;
    box-shadow: 0 4px 15px rgba(114, 9, 183, 0.35) !important;
}

.tab-nav button:hover:not(.selected) {
    background: rgba(255, 255, 255, 0.05) !important;
    color: #f1f5f9 !important;
}

/* Premium Neon Typography */
h1, h2, h3, label, .gr-form-label { 
    color: #00f5d4 !important; 
    font-weight: 700 !important; 
    letter-spacing: -0.2px !important;
}

h1 {
    font-size: 2.2rem !important;
    background: linear-gradient(135deg, #00f5d4 0%, #00b4d8 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    text-align: center !important;
    margin-bottom: 25px !important;
    font-weight: 800 !important;
}

/* Glassmorphic Top Panel Wrapper */
.gr-group {
    background: linear-gradient(135deg, rgba(15, 18, 24, 0.7) 0%, rgba(20, 25, 35, 0.7) 100%) !important;
    border: 1px solid rgba(255, 255, 255, 0.08) !important;
    border-radius: 16px !important;
    padding: 18px !important;
    backdrop-filter: blur(12px) !important;
    margin-bottom: 24px !important;
}

/* Premium Buttons Styling */
.primary-btn, .mobile-btn {
    background: linear-gradient(135deg, #00b4d8 0%, #0077b6 100%) !important;
    color: #ffffff !important;
    border: none !important;
    font-weight: bold !important;
    border-radius: 10px !important;
    padding: 12px 24px !important;
    box-shadow: 0 4px 15px rgba(0, 180, 216, 0.25) !important;
    cursor: pointer !important;
    transition: all 0.25s ease !important;
}

.primary-btn:hover, .mobile-btn:hover {
    transform: translateY(-1.5px) !important;
    box-shadow: 0 6px 20px rgba(0, 180, 216, 0.4) !important;
    filter: brightness(1.1) !important;
}

/* Secondary Button styling */
.secondary-btn, button.secondary {
    background: rgba(255, 255, 255, 0.06) !important;
    border: 1px solid rgba(255, 255, 255, 0.12) !important;
    color: #e2e8f0 !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    transition: all 0.2s ease !important;
}

.secondary-btn:hover, button.secondary:hover {
    background: rgba(255, 255, 255, 0.1) !important;
    border-color: rgba(255, 255, 255, 0.2) !important;
}

/* Danger Button styling */
button.stop {
    background: linear-gradient(135deg, #f72585 0%, #b5179e 100%) !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: bold !important;
    box-shadow: 0 4px 15px rgba(247, 37, 133, 0.25) !important;
}

button.stop:hover {
    transform: translateY(-1.5px) !important;
    box-shadow: 0 6px 20px rgba(247, 37, 133, 0.4) !important;
    filter: brightness(1.1) !important;
}

/* Accent status indicators */
.status-green { color: #00F5D4 !important; font-weight: bold !important; }
.status-yellow { color: #ffb703 !important; font-weight: bold !important; }
.status-red { color: #f72585 !important; font-weight: bold !important; }

/* Table enhancements */
table th, .dataframe th {
    background-color: #1a1e27 !important;
    color: #00f5d4 !important;
    font-weight: bold !important;
    border-bottom: 2px solid rgba(255, 255, 255, 0.1) !important;
    resize: horizontal !important;
    overflow: auto !important;
    min-width: 50px !important;
}

tr:nth-child(even) { background-color: rgba(255, 255, 255, 0.02) !important; }

/* File Uploader box optimization */
.gr-file {
    min-height: 80px !important;
    border: 2px dashed rgba(255, 255, 255, 0.15) !important;
    background: rgba(0, 0, 0, 0.2) !important;
}

.gr-file:hover {
    border-color: #00f5d4 !important;
}

/* Disable default footer */
footer { display: none !important; }
"""

def create_ui():
    import gradio as gr
    import numpy as np
    import pandas as pd
    from tts_orchestrator import segment_text, get_engine, synthesize_segment
    from tts_utils import write_wav, read_input_file, History, change_speed, mix_audio, parse_srt, convert_to_mp3, shift_pitch, is_online, OUTPUT_DIR
    from tts_diagnostic import run_diagnostic
    from tts_translator import auto_translate_srt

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

    class TTSService:
        def __init__(self):
            from tts_db import DatabaseManager
            self.db = DatabaseManager()
            self.output_dir = OUTPUT_DIR
            os.makedirs(self.output_dir, exist_ok=True)
            self.history = History()
            self.onnx_engine = None
            self.current_project_id = None
            self.current_srt_entries = []
            self.voice_map = {} 
            self.pitch_map = {}
            self.text_map = {}      
            self.volume_map = {}    
            self.speed_map = {}    
            self.start_map = {}
            self.duration_map = {}
            self.ref_audio_map = {}
            self.scene_map = {}
            self.voice_persona_map = {}
            self.temp_persona_mapping = {}
            self.last_detected_profiles = None
            self.speaker_map = {}   
            self.source_text_cache = {} # Hidden cache for pure text
            self.strip_speakers = True
            self.engine_mode = "Hybrid"
            self.api_key = self._load_api_key()
            self.last_quick_file = None
            self.last_quick_text = None
            self.undo_stack = []
            
        def normalize_dataframe_columns(self, df: pd.DataFrame) -> pd.DataFrame:
            if df is None: return pd.DataFrame()
            df = df.copy()
            mapping = {
                "ရွေးချယ်ရန်": "Select",
                "Select": "Select",
                "လိုင်း": "Line",
                "Line": "Line",
                "စတင်ချိန်": "Start",
                "Start": "Start",
                "ကြာချိန်": "Dur",
                "Dur": "Dur",
                "အသံ": "Voice",
                "Voice": "Voice",
                "ဇာတ်ကောင်": "Character",
                "Character": "Character",
                "မြန်မာစာသား": "Myanmar Text",
                "Myanmar Text": "Myanmar Text",
                "စာသား": "Myanmar Text",
                "Text": "Myanmar Text",
                "အမှန်တကယ်ပြောသောစကား": "As-Spoken",
                "As-Spoken": "As-Spoken",
                "အချိုးအစား": "Ratio",
                "Ratio": "Ratio",
                "အခြေအနေ": "Status",
                "Status": "Status",
                "အသံဖိုင်လမ်းကြောင်း": "Audio Path",
                "Audio Path": "Audio Path"
            }
            rename_dict = {}
            for col in df.columns:
                if col in mapping:
                    rename_dict[col] = mapping[col]
            df.rename(columns=rename_dict, inplace=True)
            return df

        def denormalize_dataframe_columns(self, df: pd.DataFrame) -> pd.DataFrame:
            return df

        def _load_api_key(self) -> str:
            key = ""
            try:
                # 1. Try local .env (using python-dotenv)
                key = os.environ.get("GEMINI_API_KEY", "")
                
                # 2. If empty, try to find the VTR .env file (Fallback)
                if not key:
                    vtr_env = "/home/nanaungoo/project/vtr/.env"
                    if os.path.exists(vtr_env):
                        with open(vtr_env, "r") as f:
                            for line in f:
                                if "GEMINI_API_KEY=" in line and not line.strip().startswith("#"):
                                    key = line.split("=")[1].strip()
                                    # Inject into environment for the session
                                    os.environ["GEMINI_API_KEY"] = key
                                    break
            except: pass
            return key
            
        def get_history_data(self) -> pd.DataFrame:
            entries = self.history.entries[::-1]
            if not entries: return pd.DataFrame(columns=["Time", "Text", "Dur", "File"])
            data = [[e['timestamp'].split('T')[1].split('.')[0], e['text'][:50], f"{e.get('duration', 0)}s", os.path.basename(e.get('output', 'none'))] for e in entries]
            return pd.DataFrame(data, columns=["Time", "Text", "Dur", "File"])

        def get_status(self) -> str:
            diag = run_diagnostic()
            from tts_utils import is_online
            net_status = "🟢 Online" if is_online() else "🔴 Offline"
            status_text = f"### {net_status} | {diag['Connectivity']} | {diag['Mya Model Status']}\n"
            status_text += f"**Recommendation:** {diag['Recommendation']}\n\n"
            status_text += "| Service | Status |\n|---|---|\n"
            for k, v in diag.items():
                if k not in ["Connectivity", "Mya Model Status", "Recommendation"]:
                    status_text += f"| {k} | {v} |\n"
            return status_text

        def on_srt_upload(self, file_obj: Any) -> Tuple[gr.update, Optional[pd.DataFrame], gr.update, str]:
            if file_obj is None or not file_obj.name.lower().endswith(".srt"):
                return gr.update(visible=False), None, gr.update(choices=[]), "No file."
            entries = parse_srt(file_obj.name)
            self.current_srt_entries = entries
            default_voice = HYBRID_VOICES[0]
            self.voice_map = {i: default_voice for i in range(len(entries))}
            self.pitch_map = {i: 0 for i in range(len(entries))}
            self.source_text_cache = {i: e['text'] for i, e in enumerate(entries)}
            self.text_map = {i: e['text'] for i, e in enumerate(entries)}
            self.ref_audio_map = {i: None for i in range(len(entries))}
            self.scene_map = {i: "" for i in range(len(entries))}
            self.voice_persona_map = {i: "" for i in range(len(entries))}
            self.start_map = {i: e['start_sec'] for i, e in enumerate(entries)}
            self.duration_map = {i: e['duration_sec'] for i, e in enumerate(entries)}
            self.volume_map = {i: 1.0 for i in range(len(entries))}
            self.speed_map = {i: 1.0 for i in range(len(entries))}  # Fix M2: initialize speed_map on upload
            
            data = [[f"L{i+1}", e['start_sec'], e['duration_sec'], 1.0, 0, 1.0, self.text_map[i], "", default_voice, ""] for i, e in enumerate(entries)]
            choices = [f"L{i+1}: {self.text_map[i][:25]}" for i, e in enumerate(entries)]
            df = pd.DataFrame(data, columns=["Line", "Start", "Dur", "Speed", "Pitch", "Vol", "Text", "As-Spoken", "Voice", "Scene"])
            return gr.update(visible=True), df, gr.update(choices=choices, value=choices[0] if choices else None), f"✅ Loaded {len(entries)} lines."

        def apply_voice_assignment(self, current_df: pd.DataFrame, line_idx_str: str, new_voice: str, new_pitch: int, new_start: float, new_dur: float, new_text: str, new_vol: float, new_speed: float, new_ref: Optional[str] = None, new_persona: str = "") -> Tuple[pd.DataFrame, str]:
            if not line_idx_str or current_df is None: return current_df, "Error: Select line."
            try:
                idx = int(line_idx_str.split(":")[0][1:]) - 1
                self.voice_map[idx]  = new_voice
                self.pitch_map[idx]  = int(new_pitch)
                self.start_map[idx]  = float(new_start)
                self.duration_map[idx] = float(new_dur)
                self.text_map[idx]   = new_text
                self.volume_map[idx] = float(new_vol)
                self.speed_map[idx]  = float(new_speed)
                self.ref_audio_map[idx] = new_ref
                self.voice_persona_map[idx] = new_persona
                
                if "Voice" in current_df.columns: current_df.at[idx, "Voice"] = new_voice
                if "Pitch" in current_df.columns: current_df.at[idx, "Pitch"] = int(new_pitch)
                if "Start" in current_df.columns: current_df.at[idx, "Start"] = float(new_start)
                if "Dur" in current_df.columns: current_df.at[idx, "Dur"]   = float(new_dur)
                if "Text" in current_df.columns: current_df.at[idx, "Text"]  = new_text
                if "Vol" in current_df.columns: current_df.at[idx, "Vol"]   = float(new_vol)
                if "Speed" in current_df.columns: current_df.at[idx, "Speed"] = float(new_speed)
                if "As-Spoken" in current_df.columns: current_df.at[idx, "As-Spoken"] = ""
                if "RefAudio" in current_df.columns: current_df.at[idx, "RefAudio"] = new_ref if new_ref else ""
                if "Persona" in current_df.columns: current_df.at[idx, "Persona"] = new_persona
                
                # Update Scene ID if provided
                if "Scene" in current_df.columns:
                    scene_id = current_df.at[idx, "Scene"]
                    self.scene_map[idx] = scene_id
                
                # Update source text cache if edited
                if self.source_text_cache.get(idx) != new_text:
                    self.source_text_cache[idx] = new_text
                
                return current_df, f"✅ Line {idx+1} Updated"
            except Exception as e: return current_df, f"Error: {e}"

        def get_dubbed_audio_path(self, idx: int) -> Optional[str]:
            if not self.current_project_id:
                return None
            dubbed_candidates = [
                # AI-First segments (0-indexed)
                os.path.join(self.output_dir, f"ai_first_{self.current_project_id}", "segments", f"seg_{idx:04d}.wav"),
                # AI-First segments (1-indexed)
                os.path.join(self.output_dir, f"ai_first_{self.current_project_id}", "segments", f"seg_{idx+1:04d}.wav"),
                # Standard segments (0-indexed)
                os.path.join(self.output_dir, "projects", f"proj_{self.current_project_id}", f"seg_{idx:04d}.wav"),
                # Standard segments (1-indexed)
                os.path.join(self.output_dir, "projects", f"proj_{self.current_project_id}", f"seg_{idx+1:04d}.wav"),
            ]
            for path in dubbed_candidates:
                if os.path.exists(path):
                    return path
            return None

        def on_line_selection(self, line_idx_str: str, current_df: pd.DataFrame) -> Tuple[str, int, int, float, float, str, float, float, Optional[str], str, Optional[str], str]:
            if not line_idx_str or current_df is None: return HYBRID_VOICES[0], 0, 0, 0.0, 1.0, "", 1.0, 1.0, None, "", None, ""
            try:
                idx = int(line_idx_str.split(":")[0][1:]) - 1
                row = current_df.iloc[idx]
                ref = row.get("RefAudio")
                if not ref or (isinstance(ref, float) and np.isnan(ref)): ref = None
                
                dubbed_path = self.get_dubbed_audio_path(idx)
                
                as_spoken_val = getattr(self, 'as_spoken_map', {}).get(idx, "")
                if not as_spoken_val or as_spoken_val.strip() in ("", "-", "(Not rendered)"):
                    as_spoken_val = str(row.get("As-Spoken", "")) if "As-Spoken" in row else ""
                
                target_script_text = as_spoken_val
                if not target_script_text or target_script_text.strip() in ("", "-", "(Not rendered)"):
                    target_script_text = row["Text"] if "Text" in row else row.get("Myanmar Text", "")
                
                return (
                    row["Voice"], 
                    int(row["Pitch"]), 
                    int(row["Pitch"]), 
                    float(row["Start"]), 
                    float(row["Dur"]), 
                    target_script_text,
                    float(row.get("Vol", 1.0)),
                    float(row.get("Speed", 1.0)),
                    ref,
                    str(row.get("Persona", "")),
                    dubbed_path,
                    as_spoken_val
                )
            except: return HYBRID_VOICES[0], 0, 0, 0.0, 1.0, "", 1.0, 1.0, None, "", None, ""

        def export_srt(self, current_df: pd.DataFrame) -> Tuple[Optional[str], str]:
            from tts_utils import write_srt
            if current_df is None: return None, "No data."
            entries = []
            for i, row in current_df.iterrows():
                entries.append({
                    "start_sec": float(row["Start"]),
                    "duration_sec": float(row["Dur"]),
                    "text": str(row["Text"])
                })
            path = os.path.join(self.output_dir, f"edited_{int(time.time())}.srt")
            write_srt(entries, path)
            return path, f"💾 Exported: {os.path.basename(path)}"

        def get_voice_type(self, persona: str) -> str:
            p = persona.lower()
            if "nilar" in p: return "female"
            if "thiha" in p: return "male"
            if "mms" in p:   return "offline"
            # Cinematic/AI voices are online
            cinematic_names = ["puff", "puck", "charis", "charon", "kore", "fenris", "fenrir", "aoide", "aoede"]
            if any(v in p for v in cinematic_names):
                return "online"
            return "default"

        def get_voice_label(self, voice_type: str, engine_mode: str) -> str:
            mode = engine_mode.lower().split()[0]
            if mode in ("offline", "espeak") or voice_type == "offline":
                return "MMS-TTS 💾 Offline"
            if voice_type == "female": return "Nilar 🌐 Online"
            if voice_type == "male":   return "Thiha 🌐 Online"
            return "Nilar 🌐 Online (Default)"

        def auto_assign_speakers(self, current_df: pd.DataFrame, mode: str) -> Tuple[pd.DataFrame, str]:
            if not self.speaker_map: return current_df, "⚠️ No speakers detected."
            m = mode.split()[0].lower()
            voices = CINEMATIC_VOICES if m == "cinematic" else ONLINE_VOICES
            unique_speakers = sorted(list(set(self.speaker_map.values())))
            spk_to_voice = {spk: voices[idx % len(voices)] for idx, spk in enumerate(unique_speakers)}
            for i in range(len(current_df)):
                if i in self.speaker_map:
                    v = spk_to_voice[self.speaker_map[i]]
                    self.voice_map[i] = v
                    current_df.at[i, "Voice"] = v
            return current_df, f"✅ Assigned {len(unique_speakers)} speakers."
            
        def reset_studio_state(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, str]:
            """Resets all line settings to defaults."""
            if df is None: return pd.DataFrame(), "No data."
            new_df = df.copy()
            new_df["Voice"] = HYBRID_VOICES[0]
            new_df["Pitch"] = 0
            new_df["Vol"] = 1.0
            new_df["Speed"] = 1.0
            if "Persona" in new_df.columns: new_df["Persona"] = ""
            
            for i in range(len(new_df)):
                self.voice_map[i] = HYBRID_VOICES[0]
                self.pitch_map[i] = 0
                self.volume_map[i] = 1.0
                self.speed_map[i] = 1.0
                self.voice_persona_map[i] = ""
            return new_df, "🔄 All lines reset to defaults."

        def save_project(self, current_df: Optional[pd.DataFrame] = None, project_name: Optional[str] = None) -> Tuple[str, str]:
            import json
            
            if current_df is not None:
                for i, row in current_df.iterrows():
                    if "Voice" in row: self.voice_map[i] = row["Voice"]
                    if "Pitch" in row: self.pitch_map[i] = int(row["Pitch"])
                    if "Text" in row: self.text_map[i] = row["Text"]
                    if "Vol" in row: self.volume_map[i] = float(row["Vol"])
                    if "Speed" in row: self.speed_map[i] = float(row["Speed"])
                    if "Start" in row: self.start_map[i] = float(row["Start"])
                    if "Dur" in row: self.duration_map[i] = float(row["Dur"])
                    if "RefAudio" in row: self.ref_audio_map[i] = row["RefAudio"]
                    if "Scene" in row: self.scene_map[i] = row["Scene"]
                    if "Persona" in row: self.voice_persona_map[i] = row["Persona"]
                    if "As-Spoken" in row: getattr(self, 'as_spoken_map', {})[i] = row["As-Spoken"]

            if not project_name: project_name = f"Project_{int(time.time())}"
            
            project = {
                "name": project_name,
                "voices": self.voice_map, 
                "pitches": self.pitch_map, 
                "texts": self.text_map, 
                "volumes": self.volume_map,
                "speeds": self.speed_map
            }
            path = os.path.join(self.output_dir, f"{project_name}.json")
            with open(path, "w", encoding="utf-8") as f: json.dump(project, f, ensure_ascii=False, indent=2)
            
            lines_data = []
            if self.voice_map:
                max_idx = max(self.voice_map.keys())
                for i in range(max_idx + 1):
                    lines_data.append({
                        "text": self.text_map.get(i, ""),
                        "voice": self.voice_map.get(i, ""),
                        "pitch": self.pitch_map.get(i, 0),
                        "volume": self.volume_map.get(i, 1.0),
                        "speed": self.speed_map.get(i, 1.0),
                        "start_sec": self.start_map.get(i, 0.0), 
                        "duration_sec": self.duration_map.get(i, 1.0),
                        "ref_audio": self.ref_audio_map.get(i, ""),
                        "scene_id": getattr(self, 'scene_map', {}).get(i, ""),
                        "persona": getattr(self, 'voice_persona_map', {}).get(i, ""),
                        "as_spoken_text": getattr(self, 'as_spoken_map', {}).get(i, ""),
                        "source_text": self.source_text_cache.get(i, self.text_map.get(i, ""))
                    })
                    
            if self.current_project_id is None:
                self.current_project_id = self.db.create_project(project_name)
                self.db.save_project_state(self.current_project_id, lines_data, 'base')
                self.db.save_project_state(self.current_project_id, lines_data, 'dubbing')
            else:
                self.db.save_project_state(self.current_project_id, lines_data, 'dubbing')
            
            return path, f"💾 Saved to DB & {os.path.basename(path)}"

        def bulk_link_prosody(self, current_df: pd.DataFrame, files: List[Any]) -> Tuple[pd.DataFrame, str]:
            if current_df is None or not files: return current_df, "❌ No project or files."
            
            logger.info(f"🔗 Bulk Linker: Processing {len(files)} files...")
            
            if self.current_project_id is None:
                self.save_project(f"Draft_Project_{int(time.time())}")
                logger.info(f"✨ Auto-created project {self.current_project_id} for bulk linking.")

            import shutil
            assets_dir = os.path.join("projects", str(self.current_project_id), "prosody_refs")
            os.makedirs(assets_dir, exist_ok=True)
            
            linked_count = 0
            for f in files:
                full_name = getattr(f, "orig_name", os.path.basename(f.name))
                logger.debug(f"🔍 Checking file: {full_name}")
                
                match = re.search(r'(?:L|Line)\s*(\d+)', full_name, re.I)
                if not match:
                    match = re.search(r'(?:_|\s|^)(\d+)(?:\.|$)', full_name)
                
                if match:
                    line_num = int(match.group(1))
                    idx = line_num - 1
                    if 0 <= idx < len(current_df):
                        dest = os.path.join(assets_dir, full_name)
                        shutil.copy(f.name, dest)
                        self.ref_audio_map[idx] = dest
                        current_df.at[idx, "RefAudio"] = dest
                        linked_count += 1
                        logger.info(f"✅ Linked '{full_name}' to Line {line_num}")
                    else:
                        logger.warning(f"⚠️ Line {line_num} out of range for current project (Max: {len(current_df)})")
                else:
                    logger.warning(f"❓ Could not find line number in: {full_name}")
            
            self.save_project(f"Project_{self.current_project_id}")
            logger.info(f"🏁 Bulk linking complete. {linked_count} files linked.")
            
            msg = f"🔗 Successfully linked {linked_count} / {len(files)} files."
            if linked_count == 0:
                msg = "❌ No matching files found. Check your filenames (e.g. 1.wav, L2.wav)."
            
            return gr.update(value=current_df), msg

        def load_project(self, file_obj: Any, current_df: pd.DataFrame) -> Tuple[pd.DataFrame, str]:
            import json
            if file_obj is None: return current_df, "❌ No file."
            try:
                with open(file_obj.name, "r", encoding="utf-8") as f: proj = json.load(f)
                self.voice_map = {int(k): v for k, v in proj.get("voices", {}).items()}
                self.pitch_map = {int(k): v for k, v in proj.get("pitches", {}).items()}
                self.text_map  = {int(k): v for k, v in proj.get("texts", {}).items()}
                self.volume_map = {int(k): v for k, v in proj.get("volumes", {}).items()}
                
                if current_df is not None:
                    for i in range(len(current_df)):
                        if i in self.voice_map: current_df.at[i, "Voice"] = self.voice_map[i]
                        if i in self.pitch_map: current_df.at[i, "Pitch"] = self.pitch_map[i]
                        if i in self.text_map:  current_df.at[i, "Text"]  = self.text_map[i]
                        if i in self.volume_map: current_df.at[i, "Vol"]  = self.volume_map[i]
                
                return current_df, f"📂 Loaded: {proj.get('name', 'Project')}"
            except Exception as e: return current_df, f"❌ Error: {e}"

        def list_db_projects(self):
            projects = self.db.list_projects()
            if not projects: return "No projects in database.", gr.update(choices=[])
            text = "### 🗄️ Database Projects\n\n| ID | Name | Last Updated |\n|---|---|---|\n"
            choices = []
            for p in projects:
                text += f"| {p[0]} | {p[1]} | {p[2]} |\n"
                choices.append(f"#{p[0]}: {p[1]}")
            return text, gr.update(choices=choices)

        def save_quick_tts_to_db(self, project_name, voice, fmt):
            if not project_name or not project_name.strip():
                return "❌ Please enter a project name.", *[gr.update()]*9
            if not getattr(self, "last_quick_file", None) or not os.path.exists(self.last_quick_file):
                return "❌ No quick audio generated yet or file missing.", *[gr.update()]*9
            
            try:
                # 1. Determine duration of the generated audio
                from scipy.io import wavfile
                duration = 5.0
                if self.last_quick_file.endswith(".wav"):
                    try:
                        sr, wav_data = wavfile.read(self.last_quick_file)
                        duration = len(wav_data) / sr
                    except Exception as e:
                        logger.error(f"Error reading wav duration: {e}")
                
                # 2. Create database project
                pid = self.db.create_project(project_name.strip())
                
                # 3. Create single line entry (natural defaults)
                lines = [{
                    "line_id": "L1",
                    "line_index": 0,
                    "start_sec": 0.0,
                    "duration_sec": round(duration, 2),
                    "text": getattr(self, "last_quick_text", "မင်္ဂလာပါ"),
                    "voice": voice,
                    "pitch": 0,
                    "volume": 100,
                    "speed": 1.0,
                    "ref_audio": "",
                    "scene_id": "Scene 1",
                    "persona": "Neutral & Professional"
                }]
                
                # 4. Save to DB across all context branches to initialize them
                self.db.save_project_state(pid, lines, 'base')
                self.db.save_project_state(pid, lines, 'translation')
                self.db.save_project_state(pid, lines, 'ai_first')
                self.db.save_project_state(pid, lines, 'standard')
                self.db.save_project_state(pid, lines, 'dubbing')
                logger.info(f"💾 Saved Quick TTS track as Database Project #{pid}: {project_name}")
                
                # 5. Get updated choices list
                db_text, db_upd = self.list_db_projects()
                choices = db_upd.get("choices", [])
                
                return (
                    f"✅ Successfully saved project #{pid} '{project_name}' to SQLite database!",
                    gr.update(choices=choices, value=f"#{pid}: {project_name.strip()}"), # db_proj_list
                    gr.update(choices=choices), # q_proj_list
                    gr.update(choices=choices), # t_proj_list
                    gr.update(choices=choices), # trl_proj_list
                    gr.update(choices=choices), # std_proj_list
                    gr.update(choices=choices), # aia_proj_list
                    gr.update(choices=choices), # p_proj_list
                    gr.update(choices=choices)  # vp_proj_list
                )
            except Exception as e:
                logger.error(f"Error saving quick tts to DB: {e}")
                return f"❌ Error saving to database: {e}", *[gr.update()]*9

        def load_from_db(self, project_choice: str, current_df: Optional[pd.DataFrame] = None) -> Tuple[pd.DataFrame, str, gr.update, gr.update]:
            if not project_choice: 
                return current_df if current_df is not None else pd.DataFrame(), "❌ Select a project.", gr.update(), gr.update()
            try:
                pid = int(project_choice.split(":")[0][1:])
                data = self.db.load_project(pid)
                if not data: 
                    return current_df if current_df is not None else pd.DataFrame(), "❌ Project not found.", gr.update(), gr.update()
                
                self.current_project_id = pid
                lines = data["lines"]
                self.voice_map = {i: l["voice"] for i, l in enumerate(lines)}
                self.pitch_map = {i: l["pitch"] for i, l in enumerate(lines)}
                self.text_map  = {i: l["text"] for i, l in enumerate(lines)}
                self.volume_map = {i: l["volume"] for i, l in enumerate(lines)}
                self.speed_map = {i: l.get("speed", 1.0) for i, l in enumerate(lines)}
                self.start_map = {i: l["start_sec"] for i, l in enumerate(lines)}
                self.duration_map = {i: l["duration_sec"] for i, l in enumerate(lines)}
                self.ref_audio_map = {i: l.get("ref_audio", "") for i, l in enumerate(lines)}
                self.scene_map = {i: l.get("scene_id", "") for i, l in enumerate(lines)}
                self.voice_persona_map = {i: l.get("persona", "") for i, l in enumerate(lines)}
                
                new_data = []
                for i, l in enumerate(lines):
                    new_data.append([
                        f"L{i+1}", l["start_sec"], l["duration_sec"], l.get("speed", 1.0), l["pitch"], l["volume"],
                        l["text"], l.get("as_spoken_text", ""), l["voice"], l.get("scene_id", "")
                    ])
                
                df = pd.DataFrame(new_data, columns=["Line", "Start", "Dur", "Speed", "Pitch", "Vol", "Text", "As-Spoken", "Voice", "Scene"])
                choices = [f"L{i+1}: {l['text'][:25]}" for i, l in enumerate(lines)]
                
                # Restore Prompter Data
                p_df, p_status, p_audio = self.load_prompter_data(pid)
                
                return (
                    df, 
                    f"✅ Loaded Project: {data['name']}\n{p_status}", 
                    gr.update(choices=choices, value=choices[0] if choices else None), 
                    gr.update(visible=True),
                    p_df if p_df is not None else pd.DataFrame(columns=["Scene", "AI Video Prompt", "AI Narrative Recap"]),
                    p_audio
                )
            except Exception as e: 
                logger.error(f"Failed to load project: {e}")
                return (
                    current_df if current_df is not None else pd.DataFrame(), 
                    f"❌ Load Error: {e}", 
                    gr.update(), 
                    gr.update(),
                    pd.DataFrame(columns=["Scene", "AI Video Prompt", "AI Narrative Recap"]),
                    None
                )

        def create_new_project_workspace(self, project_name: str, initial_text: str = "မင်္ဂလာပါ") -> Tuple[
            str, gr.update, gr.update, gr.update, gr.update, gr.update, gr.update, gr.update, gr.update, gr.update
        ]:
            if not project_name or not project_name.strip():
                return "❌ Please enter a project name.", *[gr.update()]*9
            
            name = project_name.strip()
            
            # Check if name is already present
            existing_projects = self.db.list_projects()
            for p in existing_projects:
                if p[1] == name:
                    return f"❌ A project named '{name}' already exists.", *[gr.update()]*9
            
            try:
                pid = self.db.create_project(name)
                
                # Initial default line so that the project is not empty and works nicely across all tabs
                lines = [{
                    "line_id": "L1",
                    "line_index": 0,
                    "start_sec": 0.0,
                    "duration_sec": 5.0,
                    "text": initial_text.strip() if initial_text.strip() else "မင်္ဂလာပါ။",
                    "voice": HYBRID_VOICES[0],
                    "pitch": 0,
                    "volume": 1.0,
                    "speed": 1.0,
                    "ref_audio": "",
                    "scene_id": "Scene 1",
                    "persona": "Neutral & Professional"
                }]
                
                self.db.save_project_state(pid, lines, 'base')
                self.db.save_project_state(pid, lines, 'translation')
                self.db.save_project_state(pid, lines, 'ai_first')
                self.db.save_project_state(pid, lines, 'standard')
                self.db.save_project_state(pid, lines, 'dubbing')
                logger.info(f"🆕 Created new project workspace #{pid}: {name}")
                
                # Get updated dropdown list
                _, db_upd = self.list_db_projects()
                new_choice = f"#{pid}: {name}"
                
                upd = gr.update(choices=db_upd.get("choices", []), value=new_choice)
                return f"✅ Project '{name}' created successfully! Click CONNECT WORKSPACE to load it.", upd, upd, upd, upd, upd, upd, upd, upd, upd
            except Exception as e:
                logger.error(f"Failed to create new project: {e}")
                return f"❌ Failed to create project: {e}", *[gr.update()]*9

        def connect_global_workspace(self, project_choice: str) -> Tuple[
            str,
            Optional[str], pd.DataFrame, gr.update,
            pd.DataFrame, gr.update,
            pd.DataFrame, pd.DataFrame, gr.update,
            pd.DataFrame, gr.update,
            pd.DataFrame, gr.update, gr.update, pd.DataFrame, Optional[str],
            pd.DataFrame
        ]:
            """
            Connects all tabs to the selected project workspace in one database load query.
            Populates:
            1. Transcriber (Source file path, Transcription DataFrame, panel visibility)
            2. Translator (Translation DataFrame, panel visibility)
            3. AI-Auto (Character registry DataFrame, Review DataFrame, panel visibility)
            4. Standard Studio (Timeline DataFrame, panel visibility)
            5. Dubbing Studio (Mastering Timeline DataFrame, line selector dropdown, panel visibility, Prompter DataFrame, Recap audio)
            """
            empty_txc = pd.DataFrame(columns=["Line", "Start", "Dur", "Transcription"])
            empty_trl = pd.DataFrame(columns=["Line", "Original Text", "Myanmar Translation"])
            empty_char = pd.DataFrame(columns=["Name", "Gender", "Voice", "Persona", "Line Count"])
            empty_rev = pd.DataFrame(columns=["Select", "Line", "Start", "Dur", "Voice", "Character", "Myanmar Text", "As-Spoken", "Ratio", "Status", "Audio Path"])
            empty_std = pd.DataFrame(columns=["Line", "Text", "Voice", "Pitch", "Vol", "Start", "Dur"])
            empty_srt = pd.DataFrame(columns=["Line", "Start", "Dur", "Speed", "Pitch", "Vol", "Text", "As-Spoken", "Voice", "Scene"])
            empty_prompter_srt = pd.DataFrame(columns=["Scene", "Line", "Text", "Persona", "Start", "Dur", "Voice"])
            empty_prompter = pd.DataFrame(columns=["Scene", "AI Video Prompt", "AI Narrative Recap"])
            
            if not project_choice:
                return (
                    "❌ Please select a project workspace first.",
                    None, empty_txc, gr.update(visible=False),
                    empty_trl, gr.update(visible=False),
                    empty_char, empty_rev, gr.update(visible=False),
                    empty_std, gr.update(visible=False),
                    empty_srt, gr.update(choices=[], value=None), gr.update(visible=False), empty_prompter, None,
                    empty_prompter_srt
                )
                
            try:
                pid = int(project_choice.split(":")[0][1:])
                # Load all tab contexts separately to support isolated E2E state branches
                data_base = self.db.load_project(pid, 'base')
                if not data_base:
                    return (
                        "❌ Project workspace not found.",
                        None, empty_txc, gr.update(visible=False),
                        empty_trl, gr.update(visible=False),
                        empty_char, empty_rev, gr.update(visible=False),
                        empty_std, gr.update(visible=False),
                        empty_srt, gr.update(choices=[], value=None), gr.update(visible=False), empty_prompter, None,
                        empty_prompter_srt
                    )
                
                # Lazy duplicate cloning to isolated context branches
                data_trl = self.db.load_project(pid, 'translation')
                data_aif = self.db.load_project(pid, 'ai_first')
                data_std = self.db.load_project(pid, 'standard')
                data_dub = self.db.load_project(pid, 'dubbing')
                
                self.current_project_id = pid
                
                # Get lists of lines per context
                lines_base = data_base.get("lines", [])
                lines_trl = data_trl.get("lines", []) if data_trl else lines_base
                lines_aif = data_aif.get("lines", []) if data_aif else lines_base
                lines_std = data_std.get("lines", []) if data_std else lines_base
                lines_dub = data_dub.get("lines", []) if data_dub else lines_base
                
                source = data_base.get("source_file")
                
                # 1. Transcriber Load
                txc_rows = []
                for i, l in enumerate(lines_base):
                    txc_rows.append([i+1, f"{l.get('start_sec', 0):.2f}s", f"{l.get('duration_sec', 0):.2f}s", l.get("text", "")])
                txc_df = pd.DataFrame(txc_rows, columns=["Line", "Start", "Dur", "Transcription"])
                txc_source = source if source and os.path.exists(source) else None
                
                # 2. Translator Load
                trl_rows = []
                for i, l in enumerate(lines_trl):
                    orig_text = l.get("source_text") or l.get("text", "")
                    base_text = ""
                    if i < len(lines_base):
                        base_text = lines_base[i].get("text", "")
                    orig_compare = orig_text if orig_text else base_text
                    
                    trans_text = l.get("text", "")
                    # If translation matches the base original text, render as "" (untranslated)
                    if trans_text == orig_compare:
                        display_text = ""
                    else:
                        display_text = trans_text
                    trl_rows.append([f"L{l.get('line_index', i)+1}", orig_compare, display_text])
                trl_df = pd.DataFrame(trl_rows, columns=["Line", "Original Text", "Myanmar Translation"])
                
                # 3. AI-Auto Load
                chars = self.db.get_character_registry(pid)
                char_data = []
                for c in chars:
                    c_line_ids = c.get("line_ids", [])
                    if isinstance(c_line_ids, str):
                        try:
                            c_line_ids = json.loads(c_line_ids)
                        except Exception:
                            c_line_ids = []
                    c_line_ids = c_line_ids or []
                    char_data.append([
                        str(c.get("character_name", "") or ""),
                        str(c.get("gender", "") or "Unknown"),
                        str(c.get("voice_name", "") or "Kore"),
                        str(c.get("persona", "") or ""),
                        int(len(c_line_ids))
                    ])
                char_df = pd.DataFrame(char_data, columns=["Name", "Gender", "Voice", "Persona", "Line Count"])
                
                review_data = []
                for i, l in enumerate(lines_aif):
                    char_name = "Narrator"
                    assigned_voice = str(l.get("voice", "") or "Kore")
                    for c in chars:
                        try:
                            c_line_ids = c.get("line_ids", [])
                            if isinstance(c_line_ids, str):
                                c_line_ids = json.loads(c_line_ids)
                            c_line_ids = c_line_ids or []
                            if i in c_line_ids:
                                char_name = str(c.get("character_name", "Narrator") or "Narrator")
                                assigned_voice = str(c.get("voice_name", "Kore") or "Kore")
                                break
                        except Exception:
                            pass
                    review_data.append([
                        False, f"L{i+1}", float(l.get("start_sec", 0.0) or 0.0), float(l.get("duration_sec", 0.0) or 0.0),
                        assigned_voice, char_name, str(l.get("text", "") or ""), str(l.get("as_spoken_text", "") or ""), 1.0, "Ready", str(l.get("ref_audio", "") or "")
                    ])
                rev_df = pd.DataFrame(review_data, columns=["Select", "Line", "Start", "Dur", "Voice", "Character", "Myanmar Text", "As-Spoken", "Ratio", "Status", "Audio Path"])
                
                # 4. Standard Render Load
                std_data = []
                for i, l in enumerate(lines_std):
                    std_data.append([
                        f"L{i+1}", l["text"], l["voice"], l["pitch"], l["volume"], l["start_sec"], l["duration_sec"]
                    ])
                std_df = pd.DataFrame(std_data, columns=["Line", "Text", "Voice", "Pitch", "Vol", "Start", "Dur"])
                
                # 5. Dubbing Studio Load
                self.voice_map = {i: l["voice"] for i, l in enumerate(lines_dub)}
                self.pitch_map = {i: l["pitch"] for i, l in enumerate(lines_dub)}
                self.text_map  = {i: l["text"] for i, l in enumerate(lines_dub)}
                self.volume_map = {i: l["volume"] for i, l in enumerate(lines_dub)}
                self.speed_map = {i: l.get("speed", 1.0) for i, l in enumerate(lines_dub)}
                self.start_map = {i: l["start_sec"] for i, l in enumerate(lines_dub)}
                self.duration_map = {i: l["duration_sec"] for i, l in enumerate(lines_dub)}
                self.ref_audio_map = {i: l.get("ref_audio", "") for i, l in enumerate(lines_dub)}
                self.scene_map = {i: l.get("scene_id", "") for i, l in enumerate(lines_dub)}
                self.voice_persona_map = {i: l.get("persona", "") for i, l in enumerate(lines_dub)}
                self.as_spoken_map = {i: l.get("as_spoken_text", "") for i, l in enumerate(lines_dub)}
                self.source_text_cache = {i: l.get("source_text", l["text"]) for i, l in enumerate(lines_dub)}
                
                srt_data = []
                for i, l in enumerate(lines_dub):
                    srt_data.append([
                        f"L{i+1}", l["start_sec"], l["duration_sec"], l.get("speed", 1.0), l["pitch"], l["volume"],
                        l["text"], l.get("as_spoken_text", ""), l["voice"], l.get("scene_id", "")
                    ])
                srt_df = pd.DataFrame(srt_data, columns=["Line", "Start", "Dur", "Speed", "Pitch", "Vol", "Text", "As-Spoken", "Voice", "Scene"])
                choices = [f"L{i+1}: {l['text'][:25]}" for i, l in enumerate(lines_dub)]
                
                # 6. Specialized Video Prompter Load
                prompter_srt_data = []
                for i, l in enumerate(lines_dub):
                    prompter_srt_data.append([
                        l.get("scene_id", ""), f"L{i+1}", l["text"], l.get("persona", ""),
                        l["start_sec"], l["duration_sec"], l["voice"]
                    ])
                prompter_srt_df = pd.DataFrame(prompter_srt_data, columns=["Scene", "Line", "Text", "Persona", "Start", "Dur", "Voice"])
                
                p_df, p_status, p_audio = self.load_prompter_data(pid)
                
                status_msg = f"🔌 Workspace Connected: {data_base['name']}"
                return (
                    status_msg,
                    txc_source, txc_df, gr.update(visible=True),
                    trl_df, gr.update(visible=True),
                    char_df, rev_df, gr.update(visible=True),
                    std_df, gr.update(visible=True),
                    srt_df, gr.update(choices=choices, value=choices[0] if choices else None), gr.update(visible=True),
                    p_df if p_df is not None else empty_prompter, p_audio,
                    prompter_srt_df
                )
            except Exception as e:
                logger.error(f"Global Workspace connection failed: {e}", exc_info=True)
                return (
                    f"❌ Connection Error: {e}",
                    None, empty_txc, gr.update(visible=False),
                    empty_trl, gr.update(visible=False),
                    empty_char, empty_rev, gr.update(visible=False),
                    empty_std, gr.update(visible=False),
                    empty_srt, gr.update(choices=[], value=None), gr.update(visible=False), empty_prompter, None,
                    empty_prompter_srt
                )

        def load_for_aia_studio(self, project_choice: str) -> Tuple[pd.DataFrame, pd.DataFrame, gr.update, str]:
            empty_char = pd.DataFrame(columns=["Name", "Gender", "Voice", "Persona", "Line Count"])
            empty_rev = pd.DataFrame(columns=["Select", "Line", "Start", "Dur", "Voice", "Character", "Myanmar Text", "As-Spoken", "Ratio", "Status", "Audio Path"])
            if not project_choice: 
                return empty_char, empty_rev, gr.update(visible=False), "❌ Select a project."
            try:
                pid = int(project_choice.split(":")[0][1:])
                data = self.db.load_project(pid, 'ai_first')
                if not data: 
                    return empty_char, empty_rev, gr.update(visible=False), "❌ Project not found."
                
                self.current_project_id = pid
                lines = data["lines"]
                self.voice_map = {i: l["voice"] for i, l in enumerate(lines)}
                self.pitch_map = {i: l["pitch"] for i, l in enumerate(lines)}
                self.text_map  = {i: l["text"] for i, l in enumerate(lines)}
                self.volume_map = {i: l["volume"] for i, l in enumerate(lines)}
                self.speed_map = {i: l.get("speed", 1.0) for i, l in enumerate(lines)}
                self.start_map = {i: l["start_sec"] for i, l in enumerate(lines)}
                self.duration_map = {i: l["duration_sec"] for i, l in enumerate(lines)}
                self.ref_audio_map = {i: l.get("ref_audio", "") for i, l in enumerate(lines)}
                self.scene_map = {i: l.get("scene_id", "") for i, l in enumerate(lines)}
                self.voice_persona_map = {i: l.get("persona", "") for i, l in enumerate(lines)}
                
                # Characters registry from sqlite db
                chars = self.db.get_character_registry(pid)
                char_data = []
                for c in chars:
                    c_line_ids = c.get("line_ids", [])
                    if isinstance(c_line_ids, str):
                        try:
                            c_line_ids = json.loads(c_line_ids)
                        except Exception:
                            c_line_ids = []
                    c_line_ids = c_line_ids or []
                    char_data.append([
                        str(c.get("character_name", "") or ""),
                        str(c.get("gender", "") or "Unknown"),
                        str(c.get("voice_name", "") or "Kore"),
                        str(c.get("persona", "") or ""),
                        int(len(c_line_ids))
                    ])
                char_df = pd.DataFrame(char_data, columns=["Name", "Gender", "Voice", "Persona", "Line Count"])
                
                # Review Table
                review_data = []
                for i, l in enumerate(lines):
                    # Find character name from registry mapping if exists
                    char_name = "Narrator"
                    assigned_voice = str(l.get("voice", "") or "Kore")
                    for c in chars:
                        try:
                            c_line_ids = c.get("line_ids", [])
                            if isinstance(c_line_ids, str):
                                c_line_ids = json.loads(c_line_ids)
                            c_line_ids = c_line_ids or []
                            if i in c_line_ids:
                                char_name = str(c.get("character_name", "Narrator") or "Narrator")
                                assigned_voice = str(c.get("voice_name", "Kore") or "Kore")
                                break
                        except Exception:
                            pass
                    
                    dur = float(l.get("duration_sec", 0.0) or 0.0)
                    text = str(l.get("text", "") or "")
                    
                    cps = 0.0
                    status = "Ready"
                    if dur > 0.0 and text:
                        clean_text = "".join(text.split()).replace("၊", "").replace("။", "")
                        cps = len(clean_text) / dur
                        if cps > 16.0:
                            status = "🚨 Too Fast!"
                        elif cps > 12.0:
                            status = "⚠️ Warning: Fast"
                        else:
                            status = "✅ Ready"
                    
                    review_data.append([
                        False,
                        f"L{i+1}", 
                        float(l.get("start_sec", 0.0) or 0.0), 
                        dur, 
                        assigned_voice, 
                        char_name, 
                        text, 
                        str(l.get("as_spoken_text", "") or ""),
                        round(cps, 1), 
                        status, 
                        str(l.get("ref_audio", "") or "")
                    ])
                rev_df = pd.DataFrame(review_data, columns=["Select", "Line", "Start", "Dur", "Voice", "Character", "Myanmar Text", "As-Spoken", "Ratio", "Status", "Audio Path"])
                
                return char_df, rev_df, gr.update(visible=True), f"✅ Loaded project to AI-Auto: {data['name']}"
            except Exception as e:
                from tts_logger import logger
                logger.error(f"Failed to load AI-Auto Studio: {e}", exc_info=True)
                return empty_char, empty_rev, gr.update(visible=False), f"❌ Load Error: {e}"
                
        def scan_pacing_safety(self, review_df: pd.DataFrame) -> Tuple[pd.DataFrame, str]:
            if review_df is None or review_df.empty:
                return review_df, "⚠️ No review table loaded."
                
            review_df = self.normalize_dataframe_columns(review_df)
            
            scanned_count = 0
            warnings_count = 0
            too_fast_count = 0
            
            for idx, row in review_df.iterrows():
                try:
                    dur = float(row["Dur"])
                    text = str(row["Myanmar Text"])
                    
                    if dur > 0.0:
                        clean_text = "".join(text.split()).replace("၊", "").replace("။", "")
                        cps = len(clean_text) / dur if clean_text else 0.0
                        
                        if not clean_text:
                            new_status = "Empty"
                            new_ratio = 0.0
                        elif cps > 16.0:
                            new_status = "🚨 Too Fast!"
                            new_ratio = round(cps, 1)
                            too_fast_count += 1
                        elif cps > 12.0:
                            new_status = "⚠️ Warning: Fast"
                            new_ratio = round(cps, 1)
                            warnings_count += 1
                        else:
                            new_status = "✅ Ready"
                            new_ratio = round(cps, 1)
                            
                        review_df.at[idx, "Status"] = new_status
                        review_df.at[idx, "Ratio"] = new_ratio
                        scanned_count += 1
                except Exception:
                    pass
            
            msg = f"✅ Scanned {scanned_count} lines. "
            if too_fast_count > 0 or warnings_count > 0:
                msg += f"Found {too_fast_count} critical overshoots (🚨) and {warnings_count} fast segments (⚠️). Please shorten wording or extend duration."
            else:
                msg += "All lines fit perfectly within natural speaking rate limits (✅ Ready)."
                
            return self.denormalize_dataframe_columns(review_df), msg

        def load_for_std_studio(self, project_choice: str) -> Tuple[pd.DataFrame, gr.update, str]:
            if not project_choice: 
                return pd.DataFrame(), gr.update(visible=False), "❌ Select a project."
            try:
                pid = int(project_choice.split(":")[0][1:])
                data = self.db.load_project(pid, 'standard')
                if not data: 
                    return pd.DataFrame(), gr.update(visible=False), "❌ Project not found."
                
                self.current_project_id = pid
                lines = data["lines"]
                
                new_data = []
                for i, l in enumerate(lines):
                    new_data.append([
                        f"L{i+1}", l["start_sec"], l["duration_sec"], 
                        l["text"], l["voice"], l["pitch"], l["volume"], 
                        l.get("ref_audio", ""), l.get("scene_id", ""), l.get("persona", "")
                    ])
                
                df = pd.DataFrame(new_data, columns=["Line", "Start", "Dur", "Text", "Voice", "Pitch", "Vol", "RefAudio", "Scene", "Persona"])
                return df, gr.update(visible=True), f"✅ Loaded project to Standard Studio: {data['name']}"
            except Exception as e:
                import logging
                logging.getLogger("myanmar-tts").error(f"Failed to load Standard Studio: {e}")
                return pd.DataFrame(), gr.update(visible=False), f"❌ Load Error: {e}"

        def load_from_db_timeline(self, project_choice: str) -> Tuple[pd.DataFrame, str, gr.update, gr.update]:
            if not project_choice: 
                return pd.DataFrame(), "❌ Select a project.", gr.update(), gr.update()
            try:
                pid = int(project_choice.split(":")[0][1:])
                data = self.db.load_project(pid, 'dubbing')
                if not data: 
                    return pd.DataFrame(), "❌ Project not found.", gr.update(), gr.update()
                
                self.current_project_id = pid
                lines = data["lines"]
                self.voice_map = {i: l["voice"] for i, l in enumerate(lines)}
                self.pitch_map = {i: l["pitch"] for i, l in enumerate(lines)}
                self.text_map  = {i: l["text"] for i, l in enumerate(lines)}
                self.volume_map = {i: l["volume"] for i, l in enumerate(lines)}
                self.speed_map = {i: l.get("speed", 1.0) for i, l in enumerate(lines)}
                self.start_map = {i: l["start_sec"] for i, l in enumerate(lines)}
                self.duration_map = {i: l["duration_sec"] for i, l in enumerate(lines)}
                self.ref_audio_map = {i: l.get("ref_audio", "") for i, l in enumerate(lines)}
                self.scene_map = {i: l.get("scene_id", "") for i, l in enumerate(lines)}
                self.voice_persona_map = {i: l.get("persona", "") for i, l in enumerate(lines)}
                self.as_spoken_map = {i: l.get("as_spoken_text", "") for i, l in enumerate(lines)}
                self.source_text_cache = {i: l.get("source_text", l["text"]) for i, l in enumerate(lines)}
                
                new_data = []
                for i, l in enumerate(lines):
                    new_data.append([
                        f"L{i+1}", l["start_sec"], l["duration_sec"], l.get("speed", 1.0), l["pitch"], l["volume"],
                        l["text"], l.get("as_spoken_text", ""), l["voice"], l.get("scene_id", "")
                    ])
                
                df = pd.DataFrame(new_data, columns=["Line", "Start", "Dur", "Speed", "Pitch", "Vol", "Text", "As-Spoken", "Voice", "Scene"])
                choices = [f"L{i+1}: {l['text'][:25]}" for i, l in enumerate(lines)]
                
                return (
                    df, 
                    f"✅ Loaded timeline: {data['name']}", 
                    gr.update(choices=choices, value=choices[0] if choices else None), 
                    gr.update(visible=True)
                )
            except Exception as e:
                import logging
                logging.getLogger("myanmar-tts").error(f"Failed to load project: {e}")
                return pd.DataFrame(), f"❌ Load Error: {e}", gr.update(), gr.update()

        def apply_actor_cast(self, registry_df: pd.DataFrame, char_name: str, gender: str, voice: str, preset: str, custom_prompt: str) -> Tuple[pd.DataFrame, pd.DataFrame, str]:
            if registry_df is None:
                registry_df = pd.DataFrame(columns=["Name", "Gender", "Voice", "Persona", "Line Count"])
            if not self.current_project_id or not char_name:
                return registry_df, pd.DataFrame(), "❌ Active project or selected actor not specified. Please load a project and select an actor first."
            try:
                self.push_undo_snapshot()
                persona = custom_prompt if preset == "Custom Prompt" else preset
                
                # Query existing line_ids for this character first to avoid erasing them!
                existing_line_ids = []
                try:
                    with self.db._get_connection() as conn:
                        cursor = conn.cursor()
                        cursor.execute('SELECT line_ids FROM character_registry WHERE project_id = ? AND character_name = ?', (self.current_project_id, char_name))
                        row = cursor.fetchone()
                        if row and row[0]:
                            existing_line_ids = json.loads(row[0])
                except Exception:
                    pass
                
                self.db.upsert_character(
                    project_id=self.current_project_id,
                    character_name=char_name,
                    gender=gender,
                    voice_name=voice,
                    persona=persona,
                    line_ids=existing_line_ids
                )
                
                # Update project_lines voice and persona in SQLite for all mapped line IDs
                try:
                    with self.db._get_connection() as conn:
                        cursor = conn.cursor()
                        for idx in existing_line_ids:
                            cursor.execute('''
                                UPDATE project_lines
                                SET voice = ?, persona = ?
                                WHERE project_id = ? AND line_index = ?
                            ''', (voice, persona, self.current_project_id, idx))
                        conn.commit()
                except Exception as db_err:
                    from tts_logger import logger
                    logger.error(f"Failed to update project lines on cast apply: {db_err}")
                
                # Update in-memory state
                for idx in existing_line_ids:
                    self.voice_map[idx] = voice
                    self.voice_persona_map[idx] = persona
                
                # Update table in-place
                idx = registry_df[registry_df["Name"] == char_name].index
                if not idx.empty:
                    registry_df.at[idx[0], "Gender"] = gender
                    registry_df.at[idx[0], "Voice"] = voice
                    registry_df.at[idx[0], "Persona"] = persona
                    
                # Reconstruct updated review_df to sync the Voice and Character columns in the UI
                review_data = []
                updated_data = self.db.load_project(self.current_project_id, 'ai_first')
                lines = updated_data.get("lines", [])
                chars = self.db.get_character_registry(self.current_project_id)
                
                for line_idx, line in enumerate(lines):
                    c_name = "Narrator"
                    assigned_voice = str(line.get("voice", "") or "Kore")
                    for c in chars:
                        c_line_ids = c.get("line_ids", [])
                        if isinstance(c_line_ids, str):
                            try:
                                c_line_ids = json.loads(c_line_ids)
                            except Exception:
                                c_line_ids = []
                        c_line_ids = c_line_ids or []
                        if line_idx in c_line_ids:
                            c_name = str(c.get("character_name", "Narrator") or "Narrator")
                            assigned_voice = str(c.get("voice_name", "Kore") or "Kore")
                            break
                    
                    review_data.append([
                        False,
                        f"L{line_idx+1}",
                        float(line.get("start_sec", 0.0) or 0.0),
                        float(line.get("duration_sec", 0.0) or 0.0),
                        assigned_voice,
                        c_name,
                        str(line.get("text", "") or ""),
                        str(line.get("as_spoken_text", "") or ""),
                        1.0,
                        "Ready",
                        str(line.get("ref_audio", "") or "")
                    ])
                
                review_df = pd.DataFrame(review_data, columns=["Select", "Line", "Start", "Dur", "Voice", "Character", "Myanmar Text", "As-Spoken", "Ratio", "Status", "Audio Path"])
                
                return registry_df, review_df, f"✅ Successfully casted character {char_name}!"
            except Exception as e:
                return registry_df, pd.DataFrame(), f"❌ Casting failed: {e}"

        def sync_character_reference_audio(self, char_name: str, manual_ref_audio: Optional[str]) -> Tuple[Any, Any, Any, Any, Any, str]:
            """
            Synchronizes a character's reference audio to their AI-Mode profile:
            - If manual_ref_audio is supplied, copies/uses it as the character's reference WAV.
            - If manual_ref_audio is None, slices a high-quality 5-10 second segment from the transcription stage timelines automatically.
            - Performs multimodal/DSP analysis to automatically detect gender, base voice, and generate a customized Speech Persona!
            - Persists the reference audio and persona back to the character registry in SQLite.
            """
            from tts_logger import logger
            import shutil
            import os
            import json
            import gradio as gr
            
            if not self.current_project_id:
                return gr.update(), gr.update(), gr.update(), gr.update(), gr.update(), "❌ No active project loaded. Please load a project first."
            if not char_name:
                return gr.update(), gr.update(), gr.update(), gr.update(), gr.update(), "❌ No character selected. Please select a character in the Casted Actor Registry."

            from tts_bridge import extract_speaker_audio_segment, analyze_reference_audio
            
            project_dir = os.path.join(self.output_dir, "projects", str(self.current_project_id))
            os.makedirs(project_dir, exist_ok=True)
            
            ref_path = None
            if manual_ref_audio:
                # Manual upload provided
                ref_path = os.path.join(project_dir, f"cached_reference_{char_name.replace(' ', '_')}.wav")
                try:
                    shutil.copy(manual_ref_audio, ref_path)
                    logger.info(f"💾 Copied manual reference WAV to: {ref_path}")
                except Exception as e:
                    logger.error(f"❌ Failed to copy manual WAV reference: {e}")
                    ref_path = manual_ref_audio
            else:
                # No manual reference provided - extract automatically from Transcribe Stage timelines!
                # 1. Fetch project source file from DB
                source_file = None
                try:
                    with self.db._get_connection() as conn:
                        cursor = conn.cursor()
                        cursor.execute('SELECT source_file FROM projects WHERE id = ?', (self.current_project_id,))
                        row = cursor.fetchone()
                        if row:
                            source_file = row[0]
                except Exception as db_err:
                    logger.error(f"❌ Failed to get source file from DB: {db_err}")
                
                if not source_file or not os.path.exists(source_file):
                    # Check if project folder has a merged or project source wave file
                    proj_source = os.path.join(project_dir, "source.wav")
                    if os.path.exists(proj_source):
                        source_file = proj_source
                        
                if not source_file or not os.path.exists(source_file):
                    return gr.update(), gr.update(), gr.update(), gr.update(), gr.update(), f"❌ Slicing failed: Original source audio/video track not found. Please upload a WAV reference file manually or transcribe the source file first."
                
                # Slicing segment automatically!
                ref_path = extract_speaker_audio_segment(
                    db_path=self.db.db_path,
                    source_path=source_file,
                    project_id=self.current_project_id,
                    character_name=char_name,
                    output_dir=project_dir
                )
                
                if not ref_path or not os.path.exists(ref_path):
                    return gr.update(), gr.update(), gr.update(), gr.update(), gr.update(), f"❌ Slicing failed: Could not find valid dialogue line alignments for character '{char_name}' to slice. Please verify they are casted to lines in the Review timeline."

            # Perform online Multimodal or offline DSP Heuristics analysis!
            api_key = self.api_key or ""
            profile = analyze_reference_audio(ref_path, api_key=api_key)
            
            gender = profile.get("detected_gender", "Female")
            voice = profile.get("recommended_cinematic_voice", "Kore")
            persona = profile.get("voice_persona", "")
            
            # Persist to database character registry
            try:
                # Query existing character info
                existing_line_ids = []
                with self.db._get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('SELECT line_ids FROM character_registry WHERE project_id = ? AND character_name = ?', (self.current_project_id, char_name))
                    row = cursor.fetchone()
                    if row and row[0]:
                        existing_line_ids = json.loads(row[0])
                        
                # Upsert character including the new reference audio column
                self.db.upsert_character(
                    project_id=self.current_project_id,
                    character_name=char_name,
                    gender=gender,
                    voice_name=voice,
                    persona=persona,
                    line_ids=existing_line_ids,
                    reference_audio=ref_path
                )
            except Exception as e:
                logger.error(f"❌ Failed to persist bridged profile: {e}")
                
            msg = f"✨ Sync complete for '{char_name}'! Detected Gender: {gender} | Assigned Voice: {voice} 🤖"
            if not api_key:
                msg += " (Note: Ran offline DSP pitch fallback since API Key is blank)"
                
            return (
                gr.update(value=gender),
                gr.update(value=voice),
                gr.update(value="Custom Prompt"),
                gr.update(value=persona, visible=True),
                gr.update(value=ref_path),
                msg
            )

        def add_custom_actor(self, registry_df: pd.DataFrame, char_name: str, gender: str, voice: str, preset: str, custom_prompt: str) -> Tuple[pd.DataFrame, pd.DataFrame, str, gr.update]:
            if registry_df is None:
                registry_df = pd.DataFrame(columns=["Name", "Gender", "Voice", "Persona", "Line Count"])
            if not self.current_project_id or not char_name:
                return registry_df, pd.DataFrame(), "❌ Actor name must not be empty. Please load a project first.", gr.update()
            try:
                self.push_undo_snapshot()
                persona = custom_prompt if preset == "Custom Prompt" else preset
                self.db.upsert_character(
                    project_id=self.current_project_id,
                    character_name=char_name,
                    gender=gender,
                    voice_name=voice,
                    persona=persona,
                    line_ids=[]
                )
                import pandas as pd
                new_row = pd.DataFrame([[char_name, gender, voice, persona, 0]], columns=["Name", "Gender", "Voice", "Persona", "Line Count"])
                registry_df = pd.concat([registry_df, new_row], ignore_index=True)
                
                # Reconstruct updated review_df
                review_data = []
                updated_data = self.db.load_project(self.current_project_id, 'ai_first')
                lines = updated_data.get("lines", [])
                chars = self.db.get_character_registry(self.current_project_id)
                
                for line_idx, line in enumerate(lines):
                    c_name = "Narrator"
                    assigned_voice = str(line.get("voice", "") or "Kore")
                    for c in chars:
                        c_line_ids = c.get("line_ids", [])
                        if isinstance(c_line_ids, str):
                            try:
                                c_line_ids = json.loads(c_line_ids)
                            except Exception:
                                c_line_ids = []
                        c_line_ids = c_line_ids or []
                        if line_idx in c_line_ids:
                            c_name = str(c.get("character_name", "Narrator") or "Narrator")
                            assigned_voice = str(c.get("voice_name", "Kore") or "Kore")
                            break
                    
                    review_data.append([
                        False,
                        f"L{line_idx+1}",
                        float(line.get("start_sec", 0.0) or 0.0),
                        float(line.get("duration_sec", 0.0) or 0.0),
                        assigned_voice,
                        c_name,
                        str(line.get("text", "") or ""),
                        str(line.get("as_spoken_text", "") or ""),
                        1.0,
                        "Ready",
                        str(line.get("ref_audio", "") or "")
                    ])
                
                review_df = pd.DataFrame(review_data, columns=["Select", "Line", "Start", "Dur", "Voice", "Character", "Myanmar Text", "As-Spoken", "Ratio", "Status", "Audio Path"])
                
                clean_voice = voice.split(" ")[0].strip()
                new_placeholder = f"Type name for {clean_voice} character here..."
                return registry_df, review_df, f"✅ Added character {char_name} successfully!", gr.update(value="", placeholder=new_placeholder)
            except Exception as e:
                return registry_df, pd.DataFrame(), f"❌ Failed to add character: {e}", gr.update()


        def delete_custom_actor(self, registry_df: pd.DataFrame, char_name: str) -> Tuple[pd.DataFrame, pd.DataFrame, str]:
            if registry_df is None:
                registry_df = pd.DataFrame(columns=["Name", "Gender", "Voice", "Persona", "Line Count"])
            if not self.current_project_id or not char_name:
                return registry_df, pd.DataFrame(), "❌ No active project or actor selected to delete."
            try:
                self.push_undo_snapshot()
                # Query existing line_ids first
                existing_line_ids = []
                try:
                    with self.db._get_connection() as conn:
                        cursor = conn.cursor()
                        cursor.execute('SELECT line_ids FROM character_registry WHERE project_id = ? AND character_name = ?', (self.current_project_id, char_name))
                        row = cursor.fetchone()
                        if row and row[0]:
                            existing_line_ids = json.loads(row[0])
                except Exception:
                    pass

                # Remove from Database by name
                try:
                    with self.db._get_connection() as conn:
                        cursor = conn.cursor()
                        cursor.execute('DELETE FROM character_registry WHERE project_id = ? AND character_name = ?', (self.current_project_id, char_name))
                        conn.commit()
                except Exception:
                    pass

                # Reset the voice and persona in SQLite project_lines to defaults for all lines mapped to the deleted character
                try:
                    with self.db._get_connection() as conn:
                        cursor = conn.cursor()
                        for idx in existing_line_ids:
                            cursor.execute('''
                                UPDATE project_lines
                                SET voice = 'Kore', persona = ''
                                WHERE project_id = ? AND line_index = ?
                            ''', (self.current_project_id, idx))
                        conn.commit()
                except Exception as db_err:
                    from tts_logger import logger
                    logger.error(f"Failed to reset project lines on custom actor delete: {db_err}")

                # Update in-memory state
                for idx in existing_line_ids:
                    self.voice_map[idx] = "Kore"
                    self.voice_persona_map[idx] = ""

                # Remove from table
                registry_df = registry_df[registry_df["Name"] != char_name]
                
                # Reconstruct updated review_df
                review_data = []
                updated_data = self.db.load_project(self.current_project_id, 'ai_first')
                lines = updated_data.get("lines", [])
                chars = self.db.get_character_registry(self.current_project_id)
                
                for line_idx, line in enumerate(lines):
                    c_name = "Narrator"
                    assigned_voice = str(line.get("voice", "") or "Kore")
                    for c in chars:
                        c_line_ids = c.get("line_ids", [])
                        if isinstance(c_line_ids, str):
                            try:
                                c_line_ids = json.loads(c_line_ids)
                            except Exception:
                                c_line_ids = []
                        c_line_ids = c_line_ids or []
                        if line_idx in c_line_ids:
                            c_name = str(c.get("character_name", "Narrator") or "Narrator")
                            assigned_voice = str(c.get("voice_name", "Kore") or "Kore")
                            break
                    
                    review_data.append([
                        False,
                        f"L{line_idx+1}",
                        float(line.get("start_sec", 0.0) or 0.0),
                        float(line.get("duration_sec", 0.0) or 0.0),
                        assigned_voice,
                        c_name,
                        str(line.get("text", "") or ""),
                        str(line.get("as_spoken_text", "") or ""),
                        1.0,
                        "Ready",
                        str(line.get("ref_audio", "") or "")
                    ])
                
                review_df = pd.DataFrame(review_data, columns=["Select", "Line", "Start", "Dur", "Voice", "Character", "Myanmar Text", "As-Spoken", "Ratio", "Status", "Audio Path"])
                
                return registry_df, review_df, f"🗑️ Deleted character {char_name}."
            except Exception as e:
                return registry_df, pd.DataFrame(), f"❌ Failed to delete character: {e}"

        def assign_actor_to_line(self, registry_df: pd.DataFrame, review_df: pd.DataFrame, char_name: str, line_idx: float) -> Tuple[pd.DataFrame, pd.DataFrame, str]:
            if registry_df is None:
                registry_df = pd.DataFrame(columns=["Name", "Gender", "Voice", "Persona", "Line Count"])
            if review_df is None or review_df.empty:
                return registry_df, pd.DataFrame(), "❌ No project or review table active."
            if not self.current_project_id:
                return registry_df, review_df, "❌ No active project loaded."
            if not char_name:
                return registry_df, review_df, "❌ Please select an actor from the registry first."
            
            # Detect all checked indices from the "Select" column
            selected_indices = []
            if "Select" in review_df.columns:
                for idx, row in review_df.iterrows():
                    val = row["Select"]
                    if val is True or str(val).lower() == "true" or val == 1 or val == 1.0:
                        selected_indices.append(idx)
            
            # Fallback to single selection if no checkboxes are checked
            if not selected_indices:
                line_idx = int(line_idx)
                if 0 <= line_idx < len(review_df):
                    selected_indices = [line_idx]
                    
            if not selected_indices:
                return registry_df, review_df, "❌ Please check at least one checkbox under 'Select' or click a row in the Review Editorial Board to select a line first."
                
            try:
                self.push_undo_snapshot()
                
                # Fetch character registry
                chars = self.db.get_character_registry(self.current_project_id)
                target_char = None
                for c in chars:
                    if c.get("character_name") == char_name:
                        target_char = c
                        break
                
                if not target_char:
                    return registry_df, review_df, f"❌ Character {char_name} not found in database."
                
                c_voice = target_char.get("voice_name", "Kore")
                c_persona = target_char.get("persona", "")
                
                # Perform batch sync for all selected indices
                for l_idx in selected_indices:
                    # Add to target character's line_ids
                    t_line_ids = target_char.get("line_ids", [])
                    if isinstance(t_line_ids, str):
                        try:
                            t_line_ids = json.loads(t_line_ids)
                        except Exception:
                            t_line_ids = []
                    t_line_ids = t_line_ids or []
                    if l_idx not in t_line_ids:
                        t_line_ids.append(l_idx)
                        self.db.upsert_character(
                            project_id=self.current_project_id,
                            character_name=char_name,
                            gender=target_char.get("gender", "Female"),
                            voice_name=c_voice,
                            persona=c_persona,
                            line_ids=t_line_ids
                        )
                        # Sync target_char for other iterations
                        target_char["line_ids"] = t_line_ids
                    
                    # Remove from all other characters' line_ids
                    for c in chars:
                        if c.get("character_name") != char_name:
                            c_line_ids = c.get("line_ids", [])
                            if isinstance(c_line_ids, str):
                                try:
                                    c_line_ids = json.loads(c_line_ids)
                                except Exception:
                                    c_line_ids = []
                            c_line_ids = c_line_ids or []
                            if l_idx in c_line_ids:
                                c_line_ids.remove(l_idx)
                                self.db.upsert_character(
                                    project_id=self.current_project_id,
                                    character_name=c.get("character_name"),
                                    gender=c.get("gender", "Female"),
                                    voice_name=c.get("voice_name", "Kore"),
                                    persona=c.get("persona", ""),
                                    line_ids=c_line_ids
                                )
                                c["line_ids"] = c_line_ids
                    
                    # Update SQLite project_lines for this line
                    try:
                        with self.db._get_connection() as conn:
                            cursor = conn.cursor()
                            cursor.execute('''
                                UPDATE project_lines
                                SET voice = ?, persona = ?
                                WHERE project_id = ? AND line_index = ?
                            ''', (c_voice, c_persona, self.current_project_id, l_idx))
                            conn.commit()
                    except Exception as db_err:
                        from tts_logger import logger
                        logger.error(f"Failed to update project line in batch assign: {db_err}")
                    
                    # Update in-memory state maps
                    self.voice_map[l_idx] = c_voice
                    self.voice_persona_map[l_idx] = c_persona
                
                # Reconstruct updated registry_df
                updated_chars = self.db.get_character_registry(self.current_project_id)
                reg_rows = []
                for uc in updated_chars:
                    uc_name = uc.get("character_name", "")
                    uc_gender = uc.get("gender", "Female")
                    uc_voice = uc.get("voice_name", "Kore")
                    uc_persona = uc.get("persona", "")
                    uc_line_ids = uc.get("line_ids", [])
                    if isinstance(uc_line_ids, str):
                        try:
                            uc_line_ids = json.loads(uc_line_ids)
                        except Exception:
                            uc_line_ids = []
                    uc_line_ids = uc_line_ids or []
                    reg_rows.append([uc_name, uc_gender, uc_voice, uc_persona, int(len(uc_line_ids))])
                
                import pandas as pd
                registry_df = pd.DataFrame(reg_rows, columns=["Name", "Gender", "Voice", "Persona", "Line Count"])
                
                # Reconstruct updated review_df (uncheck checkboxes after successful assign!)
                updated_data = self.db.load_project(self.current_project_id, 'ai_first')
                lines = updated_data.get("lines", [])
                
                review_data = []
                for idx, line in enumerate(lines):
                    assigned_char = "Narrator"
                    assigned_voice = str(line.get("voice", "") or "Kore")
                    for uc in updated_chars:
                        uc_line_ids = uc.get("line_ids", [])
                        if isinstance(uc_line_ids, str):
                            try:
                                uc_line_ids = json.loads(uc_line_ids)
                            except Exception:
                                uc_line_ids = []
                        uc_line_ids = uc_line_ids or []
                        if idx in uc_line_ids:
                            assigned_char = str(uc.get("character_name", "Narrator") or "Narrator")
                            assigned_voice = str(uc.get("voice_name", "Kore") or "Kore")
                            break
                    
                    review_data.append([
                        False,
                        f"L{idx+1}",
                        float(line.get("start_sec", 0.0) or 0.0),
                        float(line.get("duration_sec", 0.0) or 0.0),
                        assigned_voice,
                        assigned_char,
                        str(line.get("text", "") or ""),
                        str(line.get("as_spoken_text", "") or ""),
                        1.0,
                        "Ready",
                        str(line.get("ref_audio", "") or "")
                    ])
                
                review_df = pd.DataFrame(review_data, columns=["Select", "Line", "Start", "Dur", "Voice", "Character", "Myanmar Text", "As-Spoken", "Ratio", "Status", "Audio Path"])
                
                line_str = ", ".join([f"L{x+1}" for x in selected_indices])
                return registry_df, review_df, f"✅ Successfully casted {char_name} to lines: {line_str}! Click Re-synthesize to render audio."
            except Exception as e:
                return registry_df, review_df, f"❌ Failed to cast actor to lines: {e}"

        def push_undo_snapshot(self):
            if not self.current_project_id:
                return
            try:
                # 1. Fetch current character registry
                chars = self.db.get_character_registry(self.current_project_id)
                # Clone chars list and dictionaries to prevent pointer mutation
                chars_snapshot = json.loads(json.dumps(chars))
                
                # 2. Fetch current project lines
                data = self.db.load_project(self.current_project_id)
                lines_snapshot = json.loads(json.dumps(data.get("lines", [])))
                
                # 3. Store snapshot in undo_stack
                self.undo_stack.append({
                    "chars": chars_snapshot,
                    "lines": lines_snapshot
                })
                # Cap undo stack at 20 items to save memory
                if len(self.undo_stack) > 20:
                    self.undo_stack.pop(0)
            except Exception as e:
                from tts_logger import logger
                logger.error(f"Failed to push undo snapshot: {e}")

        def undo_last_cast(self, registry_df: pd.DataFrame, review_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, str]:
            if registry_df is None:
                registry_df = pd.DataFrame(columns=["Name", "Gender", "Voice", "Persona", "Line Count"])
            if review_df is None or review_df.empty:
                return registry_df, pd.DataFrame(), "❌ No active project loaded."
            if not self.current_project_id:
                return registry_df, review_df, "❌ No active project loaded."
            if not self.undo_stack:
                return registry_df, review_df, "⚠️ Undo stack is empty! No actions to undo."
                
            try:
                snapshot = self.undo_stack.pop()
                chars_snapshot = snapshot["chars"]
                lines_snapshot = snapshot["lines"]
                
                # 1. Restore characters in SQLite
                try:
                    with self.db._get_connection() as conn:
                        cursor = conn.cursor()
                        cursor.execute('DELETE FROM character_registry WHERE project_id = ?', (self.current_project_id,))
                        conn.commit()
                except Exception as e:
                    from tts_logger import logger
                    logger.error(f"Failed to clear characters during undo: {e}")
                
                for c in chars_snapshot:
                    c_line_ids = c.get("line_ids", [])
                    if isinstance(c_line_ids, str):
                        try:
                            c_line_ids = json.loads(c_line_ids)
                        except Exception:
                            c_line_ids = []
                    self.db.upsert_character(
                        project_id=self.current_project_id,
                        character_name=c.get("character_name"),
                        gender=c.get("gender", "Female"),
                        voice_name=c.get("voice_name", "Kore"),
                        persona=c.get("persona", ""),
                        line_ids=c_line_ids
                    )
                
                # 2. Restore project lines in SQLite
                self.db.save_project_state(self.current_project_id, lines_snapshot, 'ai_first')
                
                # 3. Reload in-memory state maps
                self.voice_map = {}
                self.voice_persona_map = {}
                for idx, line in enumerate(lines_snapshot):
                    self.voice_map[idx] = line.get("voice", "Kore")
                    self.voice_persona_map[idx] = line.get("persona", "")
                
                # 4. Reconstruct updated registry_df
                updated_chars = self.db.get_character_registry(self.current_project_id)
                reg_rows = []
                for uc in updated_chars:
                    uc_name = uc.get("character_name", "")
                    uc_gender = uc.get("gender", "Female")
                    uc_voice = uc.get("voice_name", "Kore")
                    uc_persona = uc.get("persona", "")
                    uc_line_ids = uc.get("line_ids", [])
                    if isinstance(uc_line_ids, str):
                        try:
                            uc_line_ids = json.loads(uc_line_ids)
                        except Exception:
                            uc_line_ids = []
                    uc_line_ids = uc_line_ids or []
                    reg_rows.append([uc_name, uc_gender, uc_voice, uc_persona, int(len(uc_line_ids))])
                
                import pandas as pd
                registry_df = pd.DataFrame(reg_rows, columns=["Name", "Gender", "Voice", "Persona", "Line Count"])
                
                # 5. Reconstruct updated review_df
                review_data = []
                for idx, line in enumerate(lines_snapshot):
                    assigned_char = "Narrator"
                    assigned_voice = str(line.get("voice", "") or "Kore")
                    for uc in updated_chars:
                        uc_line_ids = uc.get("line_ids", [])
                        if isinstance(uc_line_ids, str):
                            try:
                                uc_line_ids = json.loads(uc_line_ids)
                            except Exception:
                                uc_line_ids = []
                        uc_line_ids = uc_line_ids or []
                        if idx in uc_line_ids:
                            assigned_char = str(uc.get("character_name", "Narrator") or "Narrator")
                            assigned_voice = str(uc.get("voice_name", "Kore") or "Kore")
                            break
                    
                    review_data.append([
                        False,
                        f"L{idx+1}",
                        float(line.get("start_sec", 0.0) or 0.0),
                        float(line.get("duration_sec", 0.0) or 0.0),
                        assigned_voice,
                        assigned_char,
                        str(line.get("text", "") or ""),
                        str(line.get("as_spoken_text", "") or ""),
                        1.0,
                        "Ready",
                        str(line.get("ref_audio", "") or "")
                    ])
                
                review_df = pd.DataFrame(review_data, columns=["Select", "Line", "Start", "Dur", "Voice", "Character", "Myanmar Text", "As-Spoken", "Ratio", "Status", "Audio Path"])
                
                return registry_df, review_df, f"↩️ Successfully undid last action! (Undo stack size: {len(self.undo_stack)})"
            except Exception as e:
                return registry_df, review_df, f"❌ Failed to perform undo: {e}"

        def load_for_translation(self, project_choice: str) -> Tuple[Optional[pd.DataFrame], str, gr.update]:
            if not project_choice: 
                return None, "❌ Select a project.", gr.update(visible=False)
            try:
                pid = int(project_choice.split(":")[0][1:])
                data_base = self.db.load_project(pid, 'base')
                data_trl = self.db.load_project(pid, 'translation')
                if not data_base: 
                    return None, "❌ Project not found.", gr.update(visible=False)
                
                self.current_project_id = pid
                lines_base = data_base.get("lines", [])
                lines_trl = data_trl.get("lines", []) if data_trl else lines_base
                
                rows = []
                for i, l in enumerate(lines_trl):
                    orig_text = l.get("source_text") or l.get("text", "")
                    base_text = ""
                    if i < len(lines_base):
                        base_text = lines_base[i].get("text", "")
                    orig_compare = orig_text if orig_text else base_text
                    
                    trans_text = l.get("text", "")
                    # Render untranslated lines as "" for clarity
                    if trans_text == orig_compare:
                        display_text = ""
                    else:
                        display_text = trans_text
                    rows.append([f"L{l.get('line_index', i)+1}", orig_compare, display_text])
                df = pd.DataFrame(rows, columns=["Line", "Original Text", "Myanmar Translation"])
                return df, f"✅ Loaded for Translation: {data_base['name']}", gr.update(visible=True)
            except Exception as e: 
                logger.error(f"Failed to load for translation: {e}")
                return None, f"❌ Error: {e}", gr.update(visible=False)

        def load_for_transcription(self, project_choice: str) -> Tuple[Optional[str], str, Optional[pd.DataFrame], gr.update]:
            if not project_choice: return None, "❌ Select a project.", None, gr.update(visible=False)
            try:
                pid = int(project_choice.split(":")[0][1:])
                data = self.db.load_project(pid)
                if not data: return None, "❌ Not found.", None, gr.update(visible=False)
                
                self.current_project_id = pid
                source = data.get("source_file")
                lines = data.get("lines", [])
                
                rows = []
                for i, line in enumerate(lines):
                    rows.append([i+1, f"{line.get('start_sec', 0):.2f}s", f"{line.get('duration_sec', 0):.2f}s", line.get("text", "")])
                txc_df = pd.DataFrame(rows, columns=["Line", "Start", "Dur", "Transcription"])
                
                if source and os.path.exists(source):
                    msg = f"✅ Project '{data['name']}' and source file loaded."
                    return source, msg, txc_df, gr.update(visible=True)
                
                msg = f"📂 Project '{data['name']}' loaded. (Source file not found on disk)"
                return None, msg, txc_df, gr.update(visible=True)
            except Exception as e: return None, f"❌ Error: {e}", None, gr.update(visible=False)

        def check_myanmar(self, text: str) -> str:
            if not text: return "### Script Status: 😶 No text"
            is_my = any(0x1000 <= ord(c) <= 0x109F for c in text)
            if is_my: return "### Script Status: ✅ **Myanmar Script Detected**"
            else: return "### Script Status: ⚠️ **English/Latin Detected** (Needs Translation)"

        def load_for_prosody(self, project_choice: str) -> Tuple[Optional[str], str, str, str, str, gr.update]:
            if not project_choice: return None, "❌ Select a project.", "", "", ONLINE_VOICES[0], gr.update(choices=[])
            try:
                pid = int(project_choice.split(":")[0][1:])
                data = self.db.load_project(pid)
                if not data or not data["lines"]: return None, "❌ No data.", "", "", ONLINE_VOICES[0], gr.update(choices=[])
                
                self.current_project_id = pid
                lines = data["lines"]
                choices = [f"L{i+1}: {l['text'].replace('\n', ' ')[:60]}..." for i, l in enumerate(lines)]
                
                line = lines[0]
                text = line.get("text", "")
                source = line.get("source_text", text)
                voice = line.get("voice", ONLINE_VOICES[0])
                ref_audio = line.get("ref_audio")
                
                msg = f"✅ Project '{data['name']}' loaded. {len(lines)} lines available for experimentation."
                status = self.check_myanmar(text)
                return ref_audio, f"{msg}\n{status}", text, source, voice, gr.update(choices=choices, value=choices[0])
            except Exception as e: return None, f"❌ Error: {e}", "", "", ONLINE_VOICES[0], gr.update(choices=[])

        def on_prosody_line_change(self, line_idx_str: str) -> Tuple[Optional[str], str, str, str]:
            if not line_idx_str or self.current_project_id is None: return None, "", "", ONLINE_VOICES[0]
            try:
                idx = int(line_idx_str.split(":")[0][1:]) - 1
                data = self.db.load_project(self.current_project_id)
                if not data or idx >= len(data["lines"]): return None, "", "", ONLINE_VOICES[0]
                
                line = data["lines"][idx]
                text = line.get("text", "")
                status = self.check_myanmar(text)
                return (
                    line.get("ref_audio"), 
                    text, 
                    line.get("source_text", line.get("text", "")), 
                    line.get("voice", ONLINE_VOICES[0]),
                    status
                )
            except: return None, "", "", ONLINE_VOICES[0], ""

        def load_for_quick_tts(self, project_choice: str) -> Tuple[str, str]:
            if not project_choice: return "", "❌ Select a project."
            try:
                pid = int(project_choice.split(":")[0][1:])
                data = self.db.load_project(pid)
                if not data or not data["lines"]: return "", "❌ No data."
                
                text = data["lines"][0].get("text", "")
                return text, f"✅ Loaded text from {data['name']}"
            except Exception as e: return "", f"❌ Error: {e}"

        async def bulk_translate_gemini(self, trl_df, api_key, enable_multimodal=True, progress=gr.Progress()):
            if trl_df is None: yield trl_df, "❌ No project loaded."; return
            from tts_translator import AITranslator
            import hashlib
            
            sample_text = "".join(trl_df["Original Text"].head(5).astype(str))
            file_hash = hashlib.md5(sample_text.encode()).hexdigest()[:10]
            checkpoint_path = f".checkpoint_{file_hash}.json"
            
            checkpoint = {}
            if os.path.exists(checkpoint_path):
                try:
                    with open(checkpoint_path, "r") as f: checkpoint = json.load(f)
                    translated_count = 0
                    for idx, translation in checkpoint.items():
                        idx_int = int(idx)
                        if idx_int < len(trl_df):
                            trl_df.at[idx_int, "Myanmar Translation"] = translation
                            translated_count += 1
                    if translated_count > 0:
                        yield trl_df, f"♻️ Recovered {translated_count} lines from checkpoint."
                except: pass

            config = self.get_ai_config("gemini", scope="translation")
            translator = AITranslator(api_key=api_key or None, rate_config=config, db=self.db, system_prompt=config.get("system_prompt"))
            
            project_data = self.db.load_project(self.current_project_id) if self.current_project_id else None
            
            all_lines = []
            for i, row in trl_df.iterrows():
                if str(i) in checkpoint: continue
                
                # Intelligent incremental skip: only translate actually blank or unchanged lines
                existing_trans = str(row.get("Myanmar Translation") or "").strip()
                original_txt = str(row.get("Original Text") or "").strip()
                if existing_trans and existing_trans != original_txt:
                    logger.info(f"Skipping line {i+1} as it already has a saved translation: {existing_trans}")
                    continue
                all_lines.append((i, row["Original Text"]))
            
            if not all_lines:
                yield trl_df, "✅ All lines already translated."; return
                
            batch_size = 20
            batches = [all_lines[i : i + batch_size] for i in range(0, len(all_lines), batch_size)]
            
            yield trl_df, f"⏳ Starting translation of {len(all_lines)} lines in {len(batches)} batches..."
            
            for i, batch in progress.tqdm(enumerate(batches), desc="Translating batches..."):
                audio_map = {}
                if enable_multimodal and project_data:
                    for idx, _ in batch:
                        if idx < len(project_data["lines"]):
                            ref = project_data["lines"][idx].get("ref_audio")
                            if ref: audio_map[idx] = ref
                
                logger.info(f"🌍 Translating Batch {i+1}/{len(batches)}...")
                res, status = await translator.translate_batch_async(batch, audio_map=audio_map)
                if res:
                    logger.info(f"✅ Batch {i+1} Success ({len(res)} lines).")
                    checkpoint.update({str(k): v for k, v in res.items()})
                    try:
                        with open(checkpoint_path, "w") as f: json.dump(checkpoint, f)
                    except: pass
                    
                    for idx, translation in res.items():
                        trl_df.at[idx, "Myanmar Translation"] = translation
                    yield trl_df, f"⏳ Translated batch {i+1}/{len(batches)}..."
                else:
                    logger.error(f"❌ Batch {i+1} Failed: {status}")
                    yield trl_df, f"⚠️ Batch {i+1} failed: {status}"
            
            if os.path.exists(checkpoint_path): os.remove(checkpoint_path)
            yield trl_df, f"✅ Done! {len(checkpoint)} total lines translated."

        def save_translations(self, trl_df):
            if self.current_project_id is None: return "❌ No active project ID."
            try:
                # 1. Parse translations from dataframe
                trans_map = {}
                if isinstance(trl_df, dict):
                    headers = trl_df.get("headers", [])
                    data_rows = trl_df.get("data", [])
                    try:
                        trans_idx = headers.index("Myanmar Translation")
                    except ValueError:
                        return "❌ Error: 'Myanmar Translation' column not found."
                    for i, row in enumerate(data_rows):
                        trans_map[i] = str(row[trans_idx])
                elif hasattr(trl_df, "iterrows"):
                    for i, row in trl_df.iterrows():
                        trans_map[i] = str(row["Myanmar Translation"])
                else:
                    return f"❌ Error: Unsupported format: {type(trl_df)}"

                # 2. Save translation to 'translation' context branch
                data_trl = self.db.load_project(self.current_project_id, 'translation')
                lines_trl = data_trl["lines"]
                for i in range(len(lines_trl)):
                    if i in trans_map:
                        new_val = trans_map[i].strip()
                        if new_val:
                            lines_trl[i]["text"] = new_val
                            # Ensure source_text is retained or populated
                            if not lines_trl[i].get("source_text"):
                                data_base = self.db.load_project(self.current_project_id, 'base')
                                if data_base and i < len(data_base["lines"]):
                                    lines_trl[i]["source_text"] = data_base["lines"][i].get("text", "")
                self.db.save_project_state(self.current_project_id, lines_trl, 'translation')

                # 3. Propagate translations to downstream branches non-destructively
                for context in ['ai_first', 'standard', 'dubbing']:
                    data_branch = self.db.load_project(self.current_project_id, context)
                    if data_branch:
                        lines_branch = data_branch["lines"]
                        for i in range(len(lines_branch)):
                            if i in trans_map:
                                new_val = trans_map[i].strip()
                                if new_val:
                                    lines_branch[i]["text"] = new_val
                                    # Update downstream source_text too to maintain full integrity
                                    if not lines_branch[i].get("source_text"):
                                        data_base = self.db.load_project(self.current_project_id, 'base')
                                        if data_base and i < len(data_base["lines"]):
                                            lines_branch[i]["source_text"] = data_base["lines"][i].get("text", "")
                        self.db.save_project_state(self.current_project_id, lines_branch, context)

                return f"💾 Saved translations and propagated to all dubbing workspaces for project ID: {self.current_project_id}"
            except Exception as e: return f"❌ Save Error: {e}"

        def update_studio_mode(self, mode):
            """Updates UI visibility, guidance, and voice choices for the Dubbing Studio."""
            m = mode.split()[0].lower().replace("🎬", "").replace("🤖", "") # hybrid, online, cinematic, ai-mode, offline, espeak
            
            # Visibility logic
            show_engine = gr.update(visible=(m in ["hybrid", "offline"]))
            show_persona = gr.update(visible=(m in ["hybrid", "online", "cinematic", "ai-mode"]))
            show_ref = gr.update(visible=(m in ["cinematic", "ai-mode"]))
            
            # Voice filter based on mode
            if m in ["cinematic", "ai-mode"]:
                voices = CINEMATIC_VOICES
            elif m in ["hybrid", "online"]:
                voices = HYBRID_VOICES
            elif m == "espeak":
                voices = ["espeak-ng"]
            else:
                voices = OFFLINE_VOICES
                
            voice_upd = gr.update(choices=voices, value=voices[0])

            # Info logic
            infos = {
                "hybrid": "🔀 **Hybrid Strategy**: Uses Cloud AI (Gemini) for high quality, with Local MMS-TTS as fallback. Best for general use.",
                "online": "🌐 **Online Strategy**: Pure Cloud synthesis using Microsoft Edge-TTS or Gemini. Requires internet.",
                "cinematic": "🤖 **AI-Mode Strategy**: High-fidelity emotional prosody using Gemini Live. Supports character personas and reference audio bridges.",
                "ai-mode": "🤖 **AI-Mode Strategy**: High-fidelity emotional prosody using Gemini Live. Supports character personas and reference audio bridges.",
                "offline": "💾 **Offline Strategy**: Pure local synthesis using Meta MMS-TTS. No internet required, high privacy.",
                "espeak": "🔊 **Espeak Strategy**: Ultra-low resource CPU synthesis. Good for slow hardware or basic accessibility."
            }
            info_text = infos.get(m, "Select a strategy.")
            
            return show_engine, show_persona, show_ref, info_text, voice_upd

        def save_transcription_edits(self, txc_df):
            if self.current_project_id is None: return "❌ No active project ID."
            try:
                data = self.db.load_project(self.current_project_id, 'base')
                lines = data["lines"]
                
                # Keep a mapping of old text values before editing to check for untranslated rows
                old_texts = [l.get("text", "") for l in lines]
                
                if isinstance(txc_df, dict):
                    headers = txc_df.get("headers", [])
                    data_rows = txc_df.get("data", [])
                    try:
                        transcription_idx = headers.index("Transcription")
                    except ValueError:
                        return "❌ Error: 'Transcription' column not found in table."
                        
                    for i, row in enumerate(data_rows):
                        if i < len(lines):
                            lines[i]["text"] = str(row[transcription_idx])
                elif hasattr(txc_df, "iterrows"):
                    for i, row in txc_df.iterrows():
                        if i < len(lines):
                            lines[i]["text"] = str(row["Transcription"])
                else:
                    return f"❌ Error: Unsupported format: {type(txc_df)}"

                # Ensure source_text in base is updated as well
                for l in lines:
                    l["source_text"] = l["text"]

                self.db.save_project_state(self.current_project_id, lines, 'base')

                # Propagate edits downstream to translation, ai_first, standard, and dubbing contexts non-destructively
                for context in ['translation', 'ai_first', 'standard', 'dubbing']:
                    data_branch = self.db.load_project(self.current_project_id, context)
                    if data_branch:
                        lines_branch = data_branch["lines"]
                        for i, l_br in enumerate(lines_branch):
                            if i < len(lines):
                                old_text_val = old_texts[i]
                                # Correct the source reference text
                                l_br["source_text"] = lines[i]["text"]
                                # If the row was untranslated/unmodified (still equals old English text), update the text too
                                if l_br["text"] == old_text_val:
                                    l_br["text"] = lines[i]["text"]
                        self.db.save_project_state(self.current_project_id, lines_branch, context)

                return f"💾 Saved transcription edits and propagated corrections downstream for project ID: {self.current_project_id}"
            except Exception as e: return f"❌ Save Error: {e}"

        async def run_actor_analysis(self, audio_file, srt_df=None):
            if not audio_file: return "### ❌ Please upload media first.", srt_df
            from tts_translator import AITranslator
            config = self.get_ai_config("gemini", scope="translation")
            api_key = self._load_api_key()
            if not api_key: return "### ❌ Gemini API Key not found.", srt_df
            
            # Prepare script lines if available (handle both Studio and Transcriber table formats)
            script_lines = []
            if srt_df is not None and len(srt_df) > 0:
                text_col = "Text" if "Text" in srt_df.columns else "Transcription"
                for i, row in srt_df.iterrows():
                    script_lines.append({"line_index": i, "text": row[text_col]})

            analyzer = AITranslator(api_key=api_key, rate_config=config, db=self.db)
            result, status = await analyzer.analyze_speakers(audio_file.name, script_lines=script_lines if script_lines else None)
            
            if not result: return f"### ❌ Analysis Failed: {status}", srt_df
            
            profiles = result.get("profiles", result) if isinstance(result, dict) else result
            mapping = result.get("mapping", {}) if isinstance(result, dict) else {}
            
            # Store profiles for later mapping if we are in Discovery Mode
            if not mapping:
                self.last_detected_profiles = profiles

            md = "### 🎭 AI Actor Analysis Result\n\n| ID | Gender | Age | Persona | Traits |\n|---|---|---|---|---|\n"
            profile_lookup = {}
            for p in profiles:
                name = p.get('name')
                persona = p.get('persona')
                profile_lookup[name] = persona
                md += f"| {name} | {p.get('gender')} | {p.get('age_group')} | {persona} | {p.get('traits')} |\n"
            
            # Auto-correct personas in the table if mapping is present
            if mapping and srt_df is not None:
                new_df = srt_df.copy()
                for line_id, spk_name in mapping.items():
                    try:
                        idx = int(line_id.replace("L", "")) - 1
                        persona_text = profile_lookup.get(spk_name, "")
                        if 0 <= idx < len(new_df):
                            if "Persona" in new_df.columns:
                                new_df.at[idx, "Persona"] = persona_text
                            # Store in temporary mapping for the next project save
                            self.temp_persona_mapping[idx] = persona_text
                            self.voice_persona_map[idx] = persona_text
                    except: continue
                srt_df = new_df
                md += "\n\n✅ **Auto-corrected personas for each line in the table!**"

            md += "\n\n**Note:** These personas will be used during synthesis in Cinematic Mode."
            return md, srt_df

        async def run_prompter_analysis(self, srt_df, target_lang):
            if srt_df is None or len(srt_df) == 0: 
                yield None, "❌ Load a project first.", None
                return
            from tts_translator import AITranslator
            
            # 1. Group lines by Scene ID
            scenes = {}
            for i, row in srt_df.iterrows():
                scene_id = str(row.get("Scene", "")).strip()
                if not scene_id: continue
                if scene_id not in scenes: scenes[scene_id] = []
                scenes[scene_id].append({
                    "text": row["Text"],
                    "start_sec": float(row["Start"]),
                    "duration_sec": float(row["Dur"]),
                    "persona": row.get("Persona", "")
                })
            
            if not scenes: 
                yield None, "❌ No Scene IDs found in the Dubbing Studio table.", None
                return
            
            # 2. Get original source audio path
            source_file = None
            if self.current_project_id:
                proj_info = self.db.load_project(self.current_project_id)
                source_file = proj_info.get("source_file") if proj_info else None
            
            # 3. Initialize AI
            config = self.get_ai_config("gemini", scope="prompter")
            api_key = self._load_api_key()
            analyzer = AITranslator(api_key=api_key, rate_config=config, db=self.db, system_prompt=config.get("system_prompt"))
            
            results = []
            yield None, f"⏳ Analyzing {len(scenes)} scenes...", None
            
            for sid, lines in scenes.items():
                scene_audio_path = None
                if source_file and os.path.exists(source_file):
                    try:
                        from pydub import AudioSegment
                        scene_start = min([l["start_sec"] for l in lines])
                        scene_end = max([l["start_sec"] + l["duration_sec"] for l in lines])
                        
                        logger.info(f"🔪 Slicing scene {sid} audio from original track ({scene_start:.2f}s to {scene_end:.2f}s)...")
                        audio = AudioSegment.from_file(source_file)
                        start_ms = int(scene_start * 1000)
                        end_ms = int(scene_end * 1000)
                        start_ms = max(0, start_ms)
                        end_ms = min(len(audio), end_ms)
                        
                        scene_slice = audio[start_ms:end_ms]
                        temp_dir = "./recaps"
                        os.makedirs(temp_dir, exist_ok=True)
                        scene_audio_path = os.path.join(temp_dir, f"scene_{self.current_project_id}_{sid}.wav")
                        scene_slice.export(scene_audio_path, format="wav")
                        logger.info(f"✅ Scene {sid} slice exported: {scene_audio_path}")
                    except Exception as slice_err:
                        logger.error(f"⚠️ Failed to slice scene audio: {slice_err}")
                        scene_audio_path = None
                
                try:
                    content, status = await analyzer.generate_scene_content(sid, lines, target_lang=target_lang, audio_path=scene_audio_path)
                    recap_audio = None
                    if content:
                        recap_text = content.get("recap", "")
                        emotions_list = content.get("emotion_tags", [])
                        emotions_str = ", ".join(emotions_list) if isinstance(emotions_list, list) else str(emotions_list)
                        
                        results.append([sid, content.get("video_prompt", ""), recap_text, emotions_str])
                        # 🎙️ Automatically synthesize the recap
                        yield pd.DataFrame(results, columns=["Scene", "AI Video Prompt", "AI Narrative Recap", "AI Emotion Tags"]), f"🎙️ Narrating Scene {sid} recap...", None
                        recap_audio = await self.synthesize_recap(recap_text, target_lang)
                        # 💾 Save to Database
                        if self.current_project_id:
                            self.db.save_scene_analysis(
                                self.current_project_id, 
                                sid, 
                                content.get("video_prompt", ""), 
                                recap_text, 
                                recap_audio or "",
                                emotions_str
                            )
                    else:
                        results.append([sid, f"Error: {status}", "", ""])
                except Exception as e:
                    results.append([sid, f"Fatal Error: {e}", "", ""])
                finally:
                    if scene_audio_path and os.path.exists(scene_audio_path):
                        try:
                            os.remove(scene_audio_path)
                        except:
                            pass
                
                yield pd.DataFrame(results, columns=["Scene", "AI Video Prompt", "AI Narrative Recap", "AI Emotion Tags"]), f"✅ Processed Scene {sid}", recap_audio
            
            yield pd.DataFrame(results, columns=["Scene", "AI Video Prompt", "AI Narrative Recap", "AI Emotion Tags"]), "🏁 Analysis Complete.", None

        def load_prompter_data(self, project_id):
            """Loads saved scene analysis from the database into the Prompter table."""
            if not project_id: return None, "No project selected.", None
            data = self.db.get_project_analysis(project_id)
            if not data: return None, "No saved analysis found for this project.", None
            
            results = []
            latest_audio = None
            for r in data:
                results.append([
                    r["scene_id"], 
                    r["video_prompt"], 
                    r["narrative_recap"],
                    r.get("emotion_tags", "")
                ])
                if r["recap_audio_path"]: latest_audio = r["recap_audio_path"]
            
            df = pd.DataFrame(results, columns=["Scene", "AI Video Prompt", "AI Narrative Recap", "AI Emotion Tags"])
            return df, f"✅ Loaded {len(results)} scenes from database.", latest_audio

        def find_dubbed_audio(self) -> Optional[str]:
            if self.current_project_id is None:
                return None
            p1 = os.path.join(self.output_dir, f"ai_first_{self.current_project_id}", "dubbed_audio.wav")
            if os.path.exists(p1):
                return p1
            p2 = os.path.join(self.output_dir, "projects", f"proj_{self.current_project_id}", "dubbed_audio.wav")
            if os.path.exists(p2):
                return p2
            return None

        def compile_master_audio_on_the_fly(self, project_id: int) -> Optional[str]:
            """Compiles the master dubbed audio on the fly by concatenating all rendered segments."""
            try:
                data = self.db.load_project(project_id)
                if not data:
                    return None
                
                lines = data.get("lines", [])
                if not lines:
                    return None
                
                proj_dir = os.path.join(self.output_dir, "projects", f"proj_{project_id}")
                ai_dir = os.path.join(self.output_dir, f"ai_first_{project_id}")
                
                segment_dir = os.path.join(proj_dir, "segments")
                if not os.path.exists(segment_dir) or not os.listdir(segment_dir):
                    segment_dir = os.path.join(ai_dir, "segments")
                
                if not os.path.exists(segment_dir) or not os.listdir(segment_dir):
                    logger.warning("⚠️ No segments found to stitch on the fly.")
                    return None
                
                import numpy as np
                from scipy.io import wavfile
                from tts_utils import write_wav
                
                dubbed_segments = []
                sample_rate = 24000
                
                for i in range(len(lines)):
                    seg_file_0 = os.path.join(segment_dir, f"seg_{i:04d}.wav")
                    seg_file_1 = os.path.join(segment_dir, f"seg_{i+1:04d}.wav")
                    
                    seg_file = seg_file_0 if os.path.exists(seg_file_0) else seg_file_1
                    
                    if os.path.exists(seg_file):
                        try:
                            sr, audio_np = wavfile.read(seg_file)
                            dubbed_segments.append(audio_np)
                            sample_rate = sr
                        except Exception as e:
                            logger.error(f"Error reading segment {seg_file}: {e}")
                            dur = float(lines[i].get("duration_sec", 1.0))
                            dubbed_segments.append(np.zeros(int(dur * sample_rate), dtype=np.int16))
                    else:
                        dur = float(lines[i].get("duration_sec", 1.0))
                        dubbed_segments.append(np.zeros(int(dur * sample_rate), dtype=np.int16))
                
                if dubbed_segments:
                    full_audio = np.concatenate(dubbed_segments)
                    out_path = os.path.join(self.output_dir, f"dubbed_audio_compiled_{project_id}.wav")
                    write_wav(out_path, full_audio, sample_rate)
                    return out_path
            except Exception as e:
                logger.error(f"Failed to compile master audio on the fly: {e}")
            return None

        async def export_production_package(self, prompter_df: pd.DataFrame, progress=gr.Progress()) -> Tuple[gr.update, str]:
            """Generates a structured ZIP archive containing dubbed audio, subtitles, video prompts, and narrative recaps."""
            if self.current_project_id is None:
                return gr.update(visible=False), "❌ Please load a project first."
            
            progress(0.1, desc="⚡ Initiating production package packaging...")
            try:
                dubbed_audio_path = self.find_dubbed_audio()
                if not dubbed_audio_path or not os.path.exists(dubbed_audio_path):
                    progress(0.3, desc="🎬 Compiling and mixing master dubbed audio track on the fly...")
                    dubbed_audio_path = self.compile_master_audio_on_the_fly(self.current_project_id)
                
                progress(0.5, desc="🗄️ Loading timeline details from SQLite database...")
                project_data = self.db.load_project(self.current_project_id)
                if not project_data:
                    return gr.update(visible=False), "❌ Project data not found."
                
                export_temp_dir = os.path.join(self.output_dir, f"export_temp_{self.current_project_id}")
                os.makedirs(export_temp_dir, exist_ok=True)
                
                progress(0.6, desc="📄 Exporting SRT subtitles...")
                from tts_utils import write_srt
                srt_temp_path = os.path.join(export_temp_dir, "myanmar_subtitles.srt")
                lines_list = [{"start_sec": float(l["start_sec"]), "duration_sec": float(l["duration_sec"]), "text": l["text"]} for l in project_data["lines"]]
                write_srt(lines_list, srt_temp_path)
                
                progress(0.7, desc="📄 Exporting AI Video Prompts...")
                prompts_temp_path = os.path.join(export_temp_dir, "video_prompts.txt")
                prompts_data = self.db.get_project_analysis(self.current_project_id)
                prompt_lines = []
                for p in prompts_data:
                    prompt_lines.append(f"### SCENE {p['scene_id']} ###")
                    prompt_lines.append(f"AI VIDEO PROMPT: {p['video_prompt']}")
                    if p.get("emotion_tags"):
                        prompt_lines.append(f"EMOTION TAGS: {p['emotion_tags']}")
                    prompt_lines.append("=" * 40 + "\n")
                
                with open(prompts_temp_path, "w", encoding="utf-8") as f:
                    f.write("\n".join(prompt_lines))
                
                progress(0.8, desc="📄 Exporting AI Narrative Recaps...")
                recap_temp_path = os.path.join(export_temp_dir, "myanmar_recap.txt")
                recap_lines = []
                for p in prompts_data:
                    recap_lines.append(f"### SCENE {p['scene_id']} NARRATIVE RECAP ###")
                    recap_lines.append(p["narrative_recap"])
                    recap_lines.append("-" * 30 + "\n")
                
                with open(recap_temp_path, "w", encoding="utf-8") as f:
                    f.write("\n".join(recap_lines))
                
                progress(0.9, desc="📦 Building production ZIP package archive...")
                import zipfile
                zip_name = f"production_package_proj_{self.current_project_id}.zip"
                zip_path = os.path.join(self.output_dir, zip_name)
                
                with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    if dubbed_audio_path and os.path.exists(dubbed_audio_path):
                        zipf.write(dubbed_audio_path, arcname="dubbed_audio.wav")
                    zipf.write(srt_temp_path, arcname="myanmar_subtitles.srt")
                    zipf.write(prompts_temp_path, arcname="video_prompts.txt")
                    zipf.write(recap_temp_path, arcname="myanmar_recap.txt")
                
                for f_path in [srt_temp_path, prompts_temp_path, recap_temp_path]:
                    try:
                        if os.path.exists(f_path): os.remove(f_path)
                    except: pass
                try: os.rmdir(export_temp_dir)
                except: pass
                
                progress(1.0, desc="🎉 Export Successful!")
                return gr.update(value=zip_path, visible=True), f"🎉 Export Successful! Package contains dubbed audio, subtitles, video prompts, and narrative recaps."
            except Exception as e:
                logger.error(f"Failed to export production package: {e}")
                return gr.update(visible=False), f"❌ Export Failed: {e}"


        
        async def synthesize_recap(self, text, lang):
            """Synthesizes the recap text in the appropriate language."""
            if not text: return None
            lang_map = {
                "Myanmar": ("myanmar", "Nilar"),
                "English": ("latin", "Andrew"),
                "Thai": ("latin", "Premwadee"),
                "Chinese": ("latin", "Xiaoxiao")
            }
            script, voice = lang_map.get(lang, ("latin", "Andrew"))
            
            from tts_orchestrator import synthesize_segment
            p_config = self.get_ai_config(scope="prosody")
            # Fix M2: voice_type must be synthesis mode string, not the voice name
            waveform, sr, _ = await synthesize_segment(text, script, mode="online", voice_type="online", voice=voice, ai_config=p_config)
            
            if waveform is not None:
                # Fix M3: Use absolute path derived from this file's location
                recap_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "recaps")
                os.makedirs(recap_dir, exist_ok=True)
                path = os.path.join(recap_dir, f"recap_{int(time.time())}.wav")
                from tts_utils import write_wav
                write_wav(path, waveform, sr)
                logger.info(f"✅ Recap audio saved to: {path}")
                return path
            return None
        def export_prompts_to_txt(self, df: pd.DataFrame) -> str:
            if df is None or df.empty: return "No prompts to export."
            lines = []
            for _, row in df.iterrows():
                lines.append(f"### SCENE {row['Scene']}")
                lines.append(f"PROMPT: {row.get('AI Video Prompt', '')}")
                lines.append(f"RECAP: {row.get('AI Narrative Recap', '')}")
                if 'AI Emotion Tags' in row and row['AI Emotion Tags']:
                    lines.append(f"EMOTION TAGS: {row['AI Emotion Tags']}")
                lines.append("-" * 20)
            return "\n".join(lines)
        def export_prompts_to_json(self, df: pd.DataFrame) -> str:
            if df is None or df.empty: return json.dumps({"error": "No data"})
            return df.to_json(orient="records", indent=4)

        def delete_db_project(self, project_choice):
            if not project_choice: return "❌ Select a project."
            try:
                pid = int(project_choice.split(":")[0][1:])
                if self.db.delete_project(pid):
                    if self.current_project_id == pid:
                        self.current_project_id = None
                    return f"🗑️ Project {pid} deleted."
                return "❌ Delete failed."
            except Exception as e: return f"❌ Error: {e}"

        async def scan_actors_ai_first(self, srt_df: pd.DataFrame, progress=gr.Progress()) -> Tuple[pd.DataFrame, gr.update, str]:
            """Scans source audio for actors and returns proposed characters dataframe."""
            if not self.current_project_id: return pd.DataFrame(), gr.update(), "❌ Please load a project first."
            progress(0.1, desc="🗄️ Loading project source details from SQLite...")
            data = self.db.load_project(self.current_project_id)
            source_file = data.get("source_file")
            if not source_file or not os.path.exists(source_file):
                return pd.DataFrame(), gr.update(), "❌ Original source audio file not found."
            
            # Use the existing analyze_speakers logic
            progress(0.2, desc="⚡ Resolving translation credentials...")
            from tts_translator import AITranslator
            config = self.get_ai_config("gemini", scope="translation")
            api_key = self._load_api_key()
            if not api_key: return pd.DataFrame(), gr.update(), "❌ Gemini API Key not found."
            
            progress(0.3, desc="📝 Formatting script segments for character casting...")
            script_lines = []
            if srt_df is not None and not srt_df.empty:
                text_col = "Text" if "Text" in srt_df.columns else ("Myanmar Text" if "Myanmar Text" in srt_df.columns else srt_df.columns[3] if len(srt_df.columns) > 3 else "")
                for i, row in srt_df.iterrows():
                    script_lines.append({"line_index": i, "text": row.get(text_col, "")})
            else:
                for l in data.get("lines", []):
                    script_lines.append({"line_index": l.get("line_index", 0), "text": l.get("text", "")})
            
            progress(0.4, desc="🎙️ Uploading script audio to Gemini Files API & mapping speaking characters... (Approx. 15-20s)")
            analyzer = AITranslator(api_key=api_key, rate_config=config, db=self.db)
            result, status = await analyzer.analyze_speakers(source_file, script_lines=script_lines)
            if not result: return pd.DataFrame(), gr.update(), f"❌ Scan Failed: {status}"
            
            progress(0.8, desc="🧠 Restructuring proposed character voice mappings...")
            profiles = result.get("profiles", result) if isinstance(result, dict) else result
            mapping = result.get("mapping", {}) if isinstance(result, dict) else {}
            
            # Map speaker name to list of line indexes (0-based)
            speaker_to_line_indices = {}
            if isinstance(mapping, dict):
                for line_id, spk_name in mapping.items():
                    try:
                        idx = int(str(line_id).upper().replace("L", "")) - 1
                        if spk_name not in speaker_to_line_indices:
                            speaker_to_line_indices[spk_name] = []
                        speaker_to_line_indices[spk_name].append(idx)
                    except Exception:
                        continue
            elif isinstance(mapping, list):
                for item in mapping:
                    if isinstance(item, dict):
                        line_id = item.get("line_id")
                        spk_name = item.get("speaker_name")
                        if line_id and spk_name:
                            try:
                                idx = int(str(line_id).upper().replace("L", "")) - 1
                                if spk_name not in speaker_to_line_indices:
                                    speaker_to_line_indices[spk_name] = []
                                speaker_to_line_indices[spk_name].append(idx)
                            except Exception:
                                continue

            # Smart Gender-to-Voice mapping lists
            female_voices = ["Aoede 🤖", "Kore 🤖"]
            male_voices = ["Puck 🤖", "Charon 🤖", "Fenrir 🤖"]
            female_idx = 0
            male_idx = 0
            generic_idx = 0

            proposal_data = []
            for i, p in enumerate(profiles):
                detected_gender = str(p.get("gender", "Unknown")).strip().capitalize()
                
                # Intelligent voice assignment based on detected gender
                if detected_gender == "Female":
                    voice = female_voices[female_idx % len(female_voices)]
                    female_idx += 1
                elif detected_gender == "Male":
                    voice = male_voices[male_idx % len(male_voices)]
                    male_idx += 1
                else:
                    voice = CINEMATIC_VOICES[generic_idx % len(CINEMATIC_VOICES)]
                    generic_idx += 1

                spk_name = p.get("name", f"Actor_{i+1}")
                spk_line_ids = speaker_to_line_indices.get(spk_name, [])
                
                proposal_data.append([
                    spk_name, 
                    p.get("gender", "Unknown"), 
                    voice, 
                    p.get("persona", ""), 
                    json.dumps(spk_line_ids)
                ])
                
            df = pd.DataFrame(proposal_data, columns=["Name", "Gender", "Suggested Voice", "Persona", "Line Indices"])
            return df, gr.update(visible=True), f"✅ Discovered {len(profiles)} proposed actors! Review them in the board below before registering."

        def register_proposed_actors_ui(self, proposal_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, gr.update, str]:
            """Registers all proposed actors from the interactive board and auto-maps them to the timeline."""
            if not self.current_project_id: return pd.DataFrame(), pd.DataFrame(), gr.update(), "❌ No active project loaded."
            if proposal_df is None or proposal_df.empty: return pd.DataFrame(), pd.DataFrame(), gr.update(), "❌ Proposal board is empty."
            
            try:
                # 1. Register each proposed character to SQLite
                for _, row in proposal_df.iterrows():
                    name = str(row.get("Name", "")).strip()
                    gender = str(row.get("Gender", "Unknown")).strip()
                    voice = str(row.get("Suggested Voice", "Kore")).strip()
                    persona = str(row.get("Persona", "")).strip()
                    line_ids_str = str(row.get("Line Indices", "[]")).strip()
                    
                    try:
                        line_ids = json.loads(line_ids_str)
                    except Exception:
                        line_ids = []
                    
                    self.db.upsert_character(
                        project_id=self.current_project_id,
                        character_name=name,
                        gender=gender,
                        voice_name=voice,
                        persona=persona,
                        line_ids=line_ids
                    )
                    
                    # 2. Update timeline project_lines voice in SQLite for these line IDs
                    with self.db._get_connection() as conn:
                        cursor = conn.cursor()
                        for idx in line_ids:
                            cursor.execute('''
                                UPDATE project_lines
                                SET voice = ?, persona = ?
                                WHERE project_id = ? AND line_index = ?
                            ''', (voice, persona, self.current_project_id, idx))
                        conn.commit()
                        
                    # Update in-memory state
                    for idx in line_ids:
                        self.voice_map[idx] = voice
                        self.voice_persona_map[idx] = persona
                
                # 3. Reload current character registry
                chars = self.db.get_character_registry(self.current_project_id)
                registry_data = []
                for c in chars:
                    c_line_ids = c.get("line_ids", [])
                    if isinstance(c_line_ids, str):
                        try: c_line_ids = json.loads(c_line_ids)
                        except Exception: c_line_ids = []
                    registry_data.append([
                        c.get("character_name", ""),
                        c.get("gender", ""),
                        c.get("voice_name", ""),
                        c.get("persona", ""),
                        int(len(c_line_ids or []))
                    ])
                registry_df = pd.DataFrame(registry_data, columns=["Name", "Gender", "Voice", "Persona", "Line Count"])
                
                # 4. Reload updated timeline board
                updated_data = self.db.load_project(self.current_project_id)
                lines = updated_data.get("lines", [])
                review_data = []
                for idx, line in enumerate(lines):
                    char_name = "Narrator"
                    assigned_voice = str(line.get("voice", "") or "Kore")
                    for c in chars:
                        c_line_ids = c.get("line_ids", [])
                        if isinstance(c_line_ids, str):
                            try: c_line_ids = json.loads(c_line_ids)
                            except Exception: c_line_ids = []
                        c_line_ids = c_line_ids or []
                        if idx in c_line_ids:
                            char_name = str(c.get("character_name", "Narrator") or "Narrator")
                            assigned_voice = str(c.get("voice_name", "Kore") or "Kore")
                            break
                    review_data.append([
                        False,
                        f"L{idx+1}",
                        float(line.get("start_sec", 0.0) or 0.0),
                        float(line.get("duration_sec", 0.0) or 0.0),
                        assigned_voice,
                        char_name,
                        str(line.get("text", "") or ""),
                        str(line.get("as_spoken_text", "") or ""),
                        1.0,
                        "Ready",
                        str(line.get("ref_audio", "") or "")
                    ])
                review_df = pd.DataFrame(review_data, columns=["Select", "Line", "Start", "Dur", "Voice", "Character", "Myanmar Text", "As-Spoken", "Ratio", "Status", "Audio Path"])
                
                return registry_df, review_df, gr.update(visible=False), f"✅ Successfully registered {len(proposal_df)} characters and mapped all dialogue lines!"
            except Exception as e:
                return pd.DataFrame(), pd.DataFrame(), gr.update(), f"❌ Registration Error: {str(e)}"

        async def run_ai_first_batch_ui(self, cast_mode: str, single_voice: str, single_persona: str, single_char_name: str, registry_df: pd.DataFrame, srt_df: pd.DataFrame, length_adjust: str, thinking_level: str = "medium", progress=gr.Progress()) -> Tuple[pd.DataFrame, str]:
            if not self.current_project_id: return pd.DataFrame(), "❌ Please load a project first."
            data = self.db.load_project(self.current_project_id, 'ai_first')
            source_file = data.get("source_file")
            if not source_file or not os.path.exists(source_file):
                return pd.DataFrame(), "❌ Original source audio file not found."
            
            from tts_ai_first import run_ai_first_batch
            
            is_single = (cast_mode == "Single Character")
            character_registry = {}
            if not is_single:
                # 🧠 E2E Character Voice Mapping:
                # 1. Load mappings from SQLite DB (to retrieve exact character names and custom personas)
                db_chars = self.db.get_character_registry(self.current_project_id)
                char_personas = {}
                for char in db_chars:
                    char_name = char.get("character_name", "")
                    char_personas[char_name.lower()] = char.get("persona", "")
                    
                    line_ids = char.get("line_ids", [])
                    if isinstance(line_ids, str):
                        try:
                            line_ids = json.loads(line_ids)
                        except Exception:
                            line_ids = []
                    for l_id in (line_ids or []):
                        try:
                            l_idx = int(l_id)
                            character_registry[l_idx] = {
                                "character_name": char_name,
                                "voice_name": char.get("voice_name", "Kore"),
                                "persona": char.get("persona", "")
                            }
                        except Exception:
                            continue

                # 2. Overwrite / merge with direct UI selections in srt_df (to support dynamic manual changes)
                if srt_df is not None:
                    for i, row in srt_df.iterrows():
                        row_voice = row.get("Voice")
                        row_char = row.get("Character")
                        if row_voice and row_char:
                            # Normalize voice name to strip emojis (e.g. "Aoede 🤖" -> "Aoede")
                            normalized_voice = str(row_voice).split(" ")[0].strip()
                            char_name_str = str(row_char).strip()
                            
                            # Retrieve persona for this character name
                            persona_str = char_personas.get(char_name_str.lower(), "")
                            
                            character_registry[i] = {
                                "character_name": char_name_str,
                                "voice_name": normalized_voice,
                                "persona": persona_str
                            }
            
            srt_entries = []
            if srt_df is not None:
                # Resolve the text column dynamically to prevent KeyErrors
                text_col = "Myanmar Text" if "Myanmar Text" in srt_df.columns else ("Text" if "Text" in srt_df.columns else srt_df.columns[5] if len(srt_df.columns) > 5 else "")
                for i, row in srt_df.iterrows():
                    srt_entries.append({
                        "line_index": i,
                        "start_sec": float(row["Start"]),
                        "duration_sec": float(row["Dur"]),
                        "text": str(row.get(text_col, ""))
                    })
            
            def p_callback(curr, tot, msg):
                progress((curr, tot), desc=msg)
                
            api_key = self._load_api_key()
            out_dir = os.path.join(self.output_dir, f"ai_first_{self.current_project_id}")
            
            disable_stretch = (length_adjust == "Keep Natural AI Voice Speed (Disable Length Adjustment)")
            pure_natural = (length_adjust == "Pure Natural AI Voice (No Local Crop/Pad/Stretch)")
            
            dubbed_path, srt_path, review_data = await run_ai_first_batch(
                source_audio_path=source_file,
                srt_entries=srt_entries,
                character_registry=character_registry,
                output_dir=out_dir,
                api_key=api_key,
                single_voice=single_voice,
                single_persona=single_persona,
                is_single_character=is_single,
                progress_callback=p_callback,
                disable_stretch=disable_stretch,
                pure_natural=pure_natural,
                thinking_level=thinking_level
            )
            
            if not review_data:
                return pd.DataFrame(), "❌ AI-First batch failed."
                
            # Sync the new As-Spoken transcribes and segment properties back to SQLite persistence
            db_lines = data.get("lines", [])
            for r in review_data:
                l_idx = r["line_index"]
                if l_idx < len(db_lines):
                    db_lines[l_idx]["as_spoken_text"] = r.get("as_spoken_text", "")
                    db_lines[l_idx]["speed"] = r["stretch_ratio"]
                    db_lines[l_idx]["ref_audio"] = r["audio_path"]
                    db_lines[l_idx]["voice"] = r["voice"]
            self.db.save_project_state(self.current_project_id, db_lines, 'ai_first')
            self.as_spoken_map = {i: l.get("as_spoken_text", "") for i, l in enumerate(db_lines)}
            self.ref_audio_map = {i: l.get("ref_audio", "") for i, l in enumerate(db_lines)}
                
            rows = []
            for r in review_data:
                rows.append([
                    False,
                    f"L{r['line_index']+1}", 
                    r["start_sec"], 
                    r["duration_sec"], 
                    r["voice"], 
                    r["character"], 
                    r["myanmar_text"], 
                    r.get("as_spoken_text", ""),
                    r["stretch_ratio"], 
                    r["status"], 
                    r["audio_path"]
                ])
                
            df = pd.DataFrame(rows, columns=["Select", "Line", "Start", "Dur", "Voice", "Character", "Myanmar Text", "As-Spoken", "Ratio", "Status", "Audio Path"])
            return df, f"✅ AI-First Batch Complete! Audio saved to: {dubbed_path}"

        async def play_audition_voice_ui(self, voice_name: str) -> Tuple[Any, str]:
            """Swift background synthesis of a standard Burmese greeting for auditioning."""
            import hashlib
            from tts_logger import logger
            
            clean_voice = voice_name.split(" ")[0].strip()
            cache_path = os.path.join(self.output_dir, "audition", f"audition_{clean_voice.lower()}.wav")
            os.makedirs(os.path.dirname(cache_path), exist_ok=True)
            
            greetings = {
                "aoede": "မင်္ဂလာပါ၊ ကျွန်မက Aoede ပါ။ သင့်ရဲ့ ဇာတ်ကောင်နေရာမှာ စိတ်လှုပ်ရှားစရာ ကောင်းအောင် ပြောပေးပါရစေ။",
                "kore": "မင်္ဂလာပါ၊ ကျွန်မက Kore ပါ။ သင့်ရဲ့ ဇာတ်ကောင်နေရာမှာ ကြည်လင်ပြတ်သားစွာ ပြောပေးပါရစေ။",
                "puck": "မင်္ဂလာပါ၊ ကျွန်တော်က Puck ပါ။ သင့်ရဲ့ ဇာတ်ကောင်နေရာမှာ တက်ကြွလန်းဆန်းစွာ ပြောပေးပါရစေ။",
                "charon": "မင်္ဂလာပါ၊ ကျွန်တော်က Charon ပါ။ သင့်ရဲ့ ဇာတ်ကောင်နေရာမှာ တည်ငြိမ်လေးနက်စွာ ပြောပေးပါရစေ။",
                "fenrir": "မင်္ဂလာပါ၊ ကျွန်တော်က Fenrir ပါ။ သင့်ရဲ့ ဇာတ်ကောင်နေရာမှာ အားကောင်းမောင်းသန် ပြောပေးပါရစေ။"
            }
            
            text = greetings.get(clean_voice.lower(), "မင်္ဂလာပါ၊ ကျွန်တော်တို့စတင်ကြစို့။")
            
            if os.path.exists(cache_path):
                logger.info(f"🔊 Playing cached audition clip for {clean_voice} from {cache_path}")
                return gr.update(value=cache_path, visible=True), f"🔊 Playing cached audition clip for {clean_voice}."
                
            try:
                api_key = self._load_api_key()
                if not api_key:
                    return gr.update(visible=False), "❌ Gemini API Key not found. Please enter key in Settings or override in Translator."
                    
                from tts_gemini import synthesize_gemini
                waveform, sr, _ = await synthesize_gemini(
                    text=text,
                    script="myanmar",
                    voice=clean_voice,
                    style="cinematic",
                    ai_config={"api_key": api_key}
                )
                
                if waveform is not None and sr > 0:
                    from tts_utils import write_wav
                    write_wav(cache_path, waveform, sr)
                    logger.info(f"🔊 Successfully generated new audition clip for {clean_voice} and cached it.")
                    return gr.update(value=cache_path, visible=True), f"🔊 Synthesized and playing {clean_voice} audition clip."
                else:
                    return gr.update(visible=False), f"❌ Failed to synthesize preview for {clean_voice}."
            except Exception as e:
                logger.error(f"Failed to play audition voice: {e}")
                return gr.update(visible=False), f"❌ Audition failed: {e}"

        def quick_cast_prep_ui(self, audition_voice: str) -> Tuple[Any, Any, Any, Any]:
            """Prepares the character registration form reactively based on audition choice."""
            try:
                # Guard against None or empty input
                if not audition_voice:
                    audition_voice = "Aoede"
                clean_voice = str(audition_voice).split(" ")[0].strip() or "Aoede"
                female_voices = ["Aoede", "Kore", "Leda", "Zephyr", "Nova", "Vega", "Capella", "Lyra"]
                gender = "Female" if clean_voice in female_voices else "Male"
                # Find the exact matching CINEMATIC_VOICES entry safely
                cinematic_voice_fullname = CINEMATIC_VOICES[0]  # safe default
                for v in CINEMATIC_VOICES:
                    if v.split(" ")[0].strip().lower() == clean_voice.lower():
                        cinematic_voice_fullname = v
                        break
                return (
                    gr.update(visible=True),
                    gr.update(value=cinematic_voice_fullname),
                    gr.update(value=gender),
                    gr.update(value="", placeholder=f"Type name for {clean_voice} character here...")
                )
            except Exception as e:
                logger.error(f"quick_cast_prep_ui error: {e}")
                return gr.update(visible=True), gr.update(), gr.update(), gr.update()

        def apply_vocal_multipliers_ui(self, srt_df: pd.DataFrame, line_idx_str: str, pitch_val: int, speed_val: float) -> Tuple[pd.DataFrame, str, gr.update]:
            """Applies time stretching and pitch shifting locally offline via Librosa and NumPy."""
            if not self.current_project_id:
                return srt_df, "❌ Please load a project first.", gr.update()
            if not line_idx_str:
                return srt_df, "❌ Please select a line to preview.", gr.update()
                
            try:
                idx = int(line_idx_str.split(":")[0][1:]) - 1
                
                # Fetch project details to load the base rendered WAV file
                proj_data = self.db.load_project(self.current_project_id, 'dubbing')
                lines = proj_data.get("lines", [])
                if idx >= len(lines):
                    return srt_df, "❌ Invalid line index.", gr.update()
                    
                line_data = lines[idx]
                
                # Check for dubbed/synthesized Myanmar segments first to prevent using original English/source audio!
                dubbed_candidates = [
                    # AI-First segments (0-indexed)
                    os.path.join(self.output_dir, f"ai_first_{self.current_project_id}", "segments", f"seg_{idx:04d}.wav"),
                    # AI-First segments (1-indexed)
                    os.path.join(self.output_dir, f"ai_first_{self.current_project_id}", "segments", f"seg_{idx+1:04d}.wav"),
                    # Standard segments (0-indexed)
                    os.path.join(self.output_dir, "projects", f"proj_{self.current_project_id}", f"seg_{idx:04d}.wav"),
                    # Standard segments (1-indexed)
                    os.path.join(self.output_dir, "projects", f"proj_{self.current_project_id}", f"seg_{idx+1:04d}.wav"),
                ]
                
                base_audio_path = None
                for path in dubbed_candidates:
                    if os.path.exists(path):
                        base_audio_path = path
                        break
                        
                if not base_audio_path or not os.path.exists(base_audio_path):
                    # Fallback to ref_audio if no dubbed segment is found
                    base_audio_path = line_data.get("ref_audio", "")
                    
                if not base_audio_path or not os.path.exists(base_audio_path):
                    return srt_df, f"❌ Base rendered audio not found. Please render this line first in AI-Auto or Standard Render.", gr.update()
                
                # Load pre-rendered base audio
                from scipy.io import wavfile  # type: ignore
                sr, audio_np = wavfile.read(base_audio_path)
                if audio_np.dtype != np.float32:
                    audio_np = audio_np.astype(np.float32) / 32768.0
                    
                # Apply local offline Vocal Multipliers: Speed & Pitch Shifting
                from tts_utils import change_speed, shift_pitch, write_wav
                
                # 1. Pitch Shift
                processed = shift_pitch(audio_np, n_semitones=float(pitch_val))
                
                # 2. Time Stretch
                processed = change_speed(processed, speed=float(speed_val), use_librosa=True)
                
                # Save preview to local temp path
                proj_out_dir = os.path.join(self.output_dir, "projects", f"proj_{self.current_project_id}")
                os.makedirs(proj_out_dir, exist_ok=True)
                preview_path = os.path.join(proj_out_dir, f"dsp_preview_{idx+1:04d}.wav")
                
                write_wav(preview_path, processed, sr)
                logger.info(f"🔊 Local DSP Multipliers applied: pitch={pitch_val}st, speed={speed_val}x -> saved {preview_path}")
                
                # Persist the multipliers back to sqlite and our in-memory mappings
                self.pitch_map[idx] = int(pitch_val)
                self.speed_map[idx] = float(speed_val)
                
                # Save to database
                db_registry = self.db.load_project(self.current_project_id, 'dubbing')
                db_lines = db_registry.get("lines", [])
                for i, l in enumerate(db_lines):
                    l["pitch"] = self.pitch_map.get(i, l.get("pitch", 0))
                    l["speed"] = self.speed_map.get(i, l.get("speed", 1.0))
                self.db.save_project_state(self.current_project_id, db_lines, 'dubbing')
                
                # Update srt_df in UI
                srt_df = srt_df.copy()
                srt_df.at[idx, "Pitch"] = int(pitch_val)
                srt_df.at[idx, "Speed"] = float(speed_val)
                
                return srt_df, f"🔊 Applied vocal multipliers for Line L{idx+1} successfully!", gr.update(value=preview_path)
            except Exception as e:
                logger.error(f"Failed to apply local DSP vocal multipliers: {e}")
                return srt_df, f"❌ DSP processing failed: {e}", gr.update()

        def compile_master_timeline_ui(self, srt_df: pd.DataFrame, bgm_obj: Any, format_studio: str, bgm_vol: float, cinematic_blend: bool = True, progress=gr.Progress()) -> Tuple[Optional[str], str]:
            """Compiles all pre-rendered segments and local Vocal Multipliers into a single master timeline offline."""
            if not self.current_project_id:
                return None, "❌ Please load a project first."
            if srt_df is None or len(srt_df) == 0:
                return None, "❌ No timeline data."
                
            try:
                # Load project information
                proj_data = self.db.load_project(self.current_project_id)
                lines = proj_data.get("lines", [])
                
                final_sr = 16000
                output_buffer = np.zeros(0, dtype=np.float32)
                
                from scipy.io import wavfile  # type: ignore
                from tts_utils import change_speed, shift_pitch, mix_audio, write_wav
                
                # Fetch segments and multipliers
                for idx, (_, row) in enumerate(srt_df.iterrows()):
                    start_sec = float(row["Start"])
                    dur_sec = float(row["Dur"])
                    pitch_val = int(row["Pitch"])
                    speed_val = float(row["Speed"])
                    
                    line_data = lines[idx]
                    
                    # Check for dubbed/synthesized Myanmar segments first to prevent using original English/source audio!
                    dubbed_candidates = [
                        # AI-First segments (0-indexed)
                        os.path.join(self.output_dir, f"ai_first_{self.current_project_id}", "segments", f"seg_{idx:04d}.wav"),
                        # AI-First segments (1-indexed)
                        os.path.join(self.output_dir, f"ai_first_{self.current_project_id}", "segments", f"seg_{idx+1:04d}.wav"),
                        # Standard segments (0-indexed)
                        os.path.join(self.output_dir, "projects", f"proj_{self.current_project_id}", f"seg_{idx:04d}.wav"),
                        # Standard segments (1-indexed)
                        os.path.join(self.output_dir, "projects", f"proj_{self.current_project_id}", f"seg_{idx+1:04d}.wav"),
                    ]
                    
                    base_audio_path = None
                    for path in dubbed_candidates:
                        if os.path.exists(path):
                            base_audio_path = path
                            break
                            
                    if not base_audio_path or not os.path.exists(base_audio_path):
                        # Fallback to ref_audio if no dubbed segment is found
                        base_audio_path = line_data.get("ref_audio", "")
                        
                    if not base_audio_path or not os.path.exists(base_audio_path):
                        logger.warning(f"Segment L{idx+1} audio not rendered yet, skipping from mixdown.")
                        continue
                            
                    # Load wav
                    sr, audio_np = wavfile.read(base_audio_path)
                    if audio_np.dtype != np.float32:
                        audio_np = audio_np.astype(np.float32) / 32768.0
                        
                    # Apply Vocal Multipliers: Pitch Shift & Speed Stretch at original sample rate sr
                    processed = shift_pitch(audio_np, n_semitones=float(pitch_val))
                    processed = change_speed(processed, speed=float(speed_val), use_librosa=True)
                    
                    if sr != final_sr:
                        # Simple resample to 16kHz after applying DSP effects
                        old_indices = np.arange(len(processed))
                        new_indices = np.linspace(0, len(processed)-1, int(len(processed) * final_sr / sr))
                        processed = np.interp(new_indices, old_indices, processed).astype(np.float32)
                        
                    if not cinematic_blend:
                        # ✂️ Strict Time Alignment: Truncate if audio is longer than target duration
                        max_samples = int(dur_sec * final_sr)
                        if len(processed) > max_samples:
                            processed = processed[:max_samples]
                            if len(processed) > 100:
                                processed[-100:] *= np.linspace(1.0, 0.0, 100)
                            
                    # Add to master timeline output buffer
                    s_idx = int(start_sec * final_sr)
                    e_idx = s_idx + len(processed)
                    if e_idx > len(output_buffer):
                        padding = np.zeros(e_idx - len(output_buffer), dtype=np.float32)
                        output_buffer = np.concatenate([output_buffer, padding])
                    output_buffer[s_idx:e_idx] += processed
                    
                if len(output_buffer) == 0:
                    return None, "❌ No rendered audio files found in this project. Please synthesize them first."
                    
                # Mix background music (BGM)
                if bgm_obj is not None:
                    output_buffer = mix_audio(output_buffer, bgm_obj.name, bgm_vol, final_sr)
                    
                # Normalize peak volume
                peak = np.max(np.abs(output_buffer))
                if peak > 1.0:
                    output_buffer /= peak
                    
                # Write final output master file
                wav_p = os.path.join(self.output_dir, "projects", f"proj_{self.current_project_id}", f"master_mixdown_{int(time.time())}.wav")
                os.makedirs(os.path.dirname(wav_p), exist_ok=True)
                write_wav(wav_p, output_buffer, final_sr)
                
                if format_studio == "MP3":
                    from tts_utils import convert_to_mp3
                    mp3 = wav_p.replace(".wav", ".mp3")
                    if convert_to_mp3(wav_p, mp3):
                        os.remove(wav_p)
                        wav_p = mp3
                        
                dur = round(len(output_buffer) / final_sr, 2)
                self.history.add("Master Mixdown", {"duration": dur, "output": wav_p, "info": "Done"}, source="Studio")
                
                return wav_p, f"🎉 Dubbed Master Mixdown compiled successfully! Total Duration: {dur}s."
            except Exception as e:
                logger.error(f"Failed to compile master timeline: {e}")
                return None, f"❌ Timeline compilation failed: {e}"

        async def re_render_ai_first_lines(self, review_df: pd.DataFrame, length_adjust: str, thinking_level: str = "medium", progress=gr.Progress()) -> Tuple[pd.DataFrame, str]:
            """
            Phase 10: Iterates through the Review Table, re-renders lines that have modified Myanmar text,
            applies the duration-based local speed stretch, saves clips, and re-assembles the final timeline.
            """
            if review_df is None or review_df.empty:
                return review_df, "❌ No review data loaded."
            
            review_df = self.normalize_dataframe_columns(review_df)
                
            from tts_orchestrator import synthesize_segment
            from tts_utils import write_wav
            from tts_ai_first import post_process_line
            
            data = self.db.load_project(self.current_project_id, 'ai_first')
            if not data:
                return self.denormalize_dataframe_columns(review_df), "❌ Active project not found in database."

            db_lines = data.get("lines", [])
            total = len(review_df)
            rendered_count = 0
            
            disable_stretch = (length_adjust == "Keep Natural AI Voice Speed (Disable Length Adjustment)")
            pure_natural = (length_adjust == "Pure Natural AI Voice (No Local Crop/Pad/Stretch)")
            
            out_dir = os.path.join(self.output_dir, f"ai_first_{self.current_project_id}")
            segments_dir = os.path.join(out_dir, "segments")
            os.makedirs(segments_dir, exist_ok=True)
            
            dubbed_segments = []
            sample_rate = 24000
            
            # Fetch all characters once to sync any manual Character cell edits back to SQLite
            chars = self.db.get_character_registry(self.current_project_id)
            
            for i, row in review_df.iterrows():
                line_idx = i
                duration_sec = float(row["Dur"])
                myanmar_text = str(row["Myanmar Text"])
                voice = str(row["Voice"])
                char_name = str(row.get("Character", "Narrator"))
                
                # Normalize voice name (strip emoji/suffix: e.g. "Aoede 🤖" -> "Aoede")
                norm_voice = voice.split(" ")[0].strip()
                
                # 🧠 Sync manual Character/Voice changes from the UI table cell edit back to SQLite Character Registry
                if char_name != "Narrator" and char_name != "":
                    # Find if this character exists in the registry
                    existing_char = None
                    for c in chars:
                        if c.get("character_name") == char_name:
                            existing_char = c
                            break
                    if existing_char:
                        # Append this line_idx to line_ids if not present
                        l_ids = existing_char.get("line_ids", [])
                        if isinstance(l_ids, str):
                            try: l_ids = json.loads(l_ids)
                            except: l_ids = []
                        l_ids = l_ids or []
                        if line_idx not in l_ids:
                            l_ids.append(line_idx)
                            self.db.upsert_character(
                                project_id=self.current_project_id,
                                character_name=char_name,
                                gender=existing_char.get("gender", "Female"),
                                voice_name=voice,
                                persona=existing_char.get("persona", ""),
                                line_ids=l_ids
                            )
                            # Remove this line_idx from other character registries
                            for c in chars:
                                if c.get("character_name") != char_name:
                                    c_lids = c.get("line_ids", [])
                                    if isinstance(c_lids, str):
                                        try: c_lids = json.loads(c_lids)
                                        except: c_lids = []
                                    c_lids = c_lids or []
                                    if line_idx in c_lids:
                                        c_lids.remove(line_idx)
                                        self.db.upsert_character(
                                            project_id=self.current_project_id,
                                            character_name=c.get("character_name"),
                                            gender=c.get("gender", "Female"),
                                            voice_name=c.get("voice_name", "Kore"),
                                            persona=c.get("persona", ""),
                                            line_ids=c_lids
                                        )
                    else:
                        # Create new character registry entry for this actor
                        self.db.upsert_character(
                            project_id=self.current_project_id,
                            character_name=char_name,
                            gender="Female",
                            voice_name=voice,
                            persona="",
                            line_ids=[line_idx]
                        )
                        # Re-load updated characters list
                        chars = self.db.get_character_registry(self.current_project_id)
                
                # Fetch custom persona for this line from database registries (by matching char_name)
                persona = ""
                for c in chars:
                    if c.get("character_name") == char_name:
                        persona = c.get("persona", "")
                        break
                
                seg_path = os.path.join(segments_dir, f"seg_{line_idx:04d}.wav")
                
                # Detect manual Myanmar Text change vs SQLite to trigger re-rendering
                old_text = ""
                if line_idx < len(db_lines):
                    old_text = db_lines[line_idx].get("text", "")
                    
                text_changed = (myanmar_text.strip() != old_text.strip())
                
                if text_changed or not os.path.exists(seg_path):
                    progress((line_idx, total), desc=f"Re-rendering Line L{line_idx+1} ({norm_voice})...")
                    
                    # Resolve offline vs online engine voice configurations
                    if "🤖" in voice:
                        # Cinematic high-quality online voice
                        from tts_orchestrator import synthesize_segment
                        p_config = self.get_ai_config(scope="prosody")
                        p_config["pitch"] = 0
                        p_config["speed"] = 1.0
                        waveform, sr, _ = await synthesize_segment(
                            text=myanmar_text,
                            script="myanmar",
                            mode="online",
                            voice_type=norm_voice,
                            ai_config=p_config
                        )
                    else:
                        # Offline MMS-TTS / Espeak / Edge standard routing
                        from tts_orchestrator import synthesize_segment
                        waveform, sr, _ = await synthesize_segment(
                            text=myanmar_text,
                            script="myanmar",
                            mode="offline",
                            voice_type="Nilar" if "Nilar" in voice else "Thiha" if "Thiha" in voice else voice,
                            ai_config={"pitch": 0, "speed": 1.0}
                        )
                        
                    if waveform is not None:
                        # Post-process, apply auto stretch & save local audio segment
                        aligned, clean_text, capped, status = post_process_line(
                            waveform, sr, myanmar_text, duration_sec, 
                            disable_stretch=disable_stretch,
                            pure_natural=pure_natural
                        )
                        write_wav(seg_path, aligned, sr)
                        sample_rate = sr
                        
                        review_df.at[line_idx, "Ratio"] = round(capped, 3)
                        review_df.at[line_idx, "Status"] = status
                        review_df.at[line_idx, "Audio Path"] = seg_path
                        
                        if line_idx < len(db_lines):
                            db_lines[line_idx]["text"] = clean_text
                            db_lines[line_idx]["voice"] = voice
                        rendered_count += 1
                
                if os.path.exists(seg_path):
                    from pydub import AudioSegment as PydubSeg
                    seg_aud = PydubSeg.from_file(seg_path)
                    dubbed_segments.append(np.frombuffer(seg_aud.raw_data, dtype=np.int16).astype(np.float32) / 32768.0)
                else:
                    dubbed_segments.append(np.zeros(int(duration_sec * sample_rate), dtype=np.float32))

            self.db.save_project_state(self.current_project_id, db_lines, 'ai_first')

            if dubbed_segments:
                full_audio = np.concatenate(dubbed_segments)
                dubbed_path = os.path.join(out_dir, "dubbed_audio.wav")
                write_wav(dubbed_path, full_audio, sample_rate)
                logger.info(f"✅ Re-assembled dubbed audio: {dubbed_path}")
                
            return self.denormalize_dataframe_columns(review_df), f"✅ Re-rendered {rendered_count} modified lines. Final track re-assembled."

        def clear_db_history(self):
            self.db.clear_history()
            return "🗑️ History cleared."

        def clear_full_database(self):
            self.db.clear_all_data()
            self.current_project_id = None
            return "💥 Database cleaned: All projects, history, and usage logs deleted."

        def group_lines_as_scene(self, current_df: pd.DataFrame, start_line: int, end_line: int, scene_id: str) -> Tuple[pd.DataFrame, str]:
            """
            Phase 10 Scene Grouper:
            Groups a range of consecutive lines (1-indexed) under a given Scene ID.
            """
            if current_df is None or current_df.empty: 
                return pd.DataFrame() if current_df is None else current_df, "❌ No project loaded."
            if not scene_id:
                return current_df, "❌ Please enter a Scene ID."
            
            try:
                start_idx = int(start_line) - 1
                end_idx = int(end_line) - 1
            except ValueError:
                return current_df, "❌ Start Line and End Line must be integers."
            
            if start_idx < 0 or end_idx >= len(current_df) or start_idx > end_idx:
                return current_df, f"❌ Invalid line range: {start_line} to {end_line}. Project has {len(current_df)} lines."
            
            for idx in range(start_idx, end_idx + 1):
                self.scene_map[idx] = scene_id
                current_df.at[idx, "Scene"] = scene_id
                
            return current_df, f"✅ Successfully grouped L{start_line} to L{end_line} as '{scene_id}'!"

        def save_ai_config(self, model, rpm, tpm, rpd, vendor="gemini", scope="translation", system_prompt=None):
            existing = self.get_ai_config(vendor, scope)
            config = {
                "vendor": vendor,
                "model": model,
                "rpm": int(rpm),
                "tpm": int(tpm),
                "rpd": int(rpd),
                "system_prompt": system_prompt if system_prompt is not None else existing.get("system_prompt")
            }
            self.db.set_setting(f"ai_config_{scope}_{vendor}", json.dumps(config))
            return f"✅ {scope.title()} Config for {vendor} ({model}) saved."

        def get_ai_config(self, vendor="gemini", scope="translation"):
            raw = self.db.get_setting(f"ai_config_{scope}_{vendor}")
            if raw: return json.loads(raw)
            
            if scope == "translation":
                return {
                    "vendor": "gemini", "model": "gemini-3.1-flash-lite", "rpm": 15, "tpm": 1000000, "rpd": 1500,
                    "system_prompt": "Role: Professional English to Myanmar translator. \nSTRICT RULES: \n1. MANDATORY TRANSLATION: You MUST translate the text into natural Myanmar Unicode. \n2. FORMAT: Return ONLY a raw JSON array of objects with 'id' and 'text'. \n3. PRESERVE EMOTION: If audio context is provided, analyze the tone, emotion, and pacing to choose the most appropriate Myanmar words."
                }
            elif scope == "prompter":
                return {
                    "vendor": "gemini", "model": "gemini-3.1-flash-lite", "rpm": 15, "tpm": 1000000, "rpd": 1500,
                    "system_prompt": "You are a professional Hollywood screenwriter, director, and cinematographer. Analyze the scene dialogs, pacing, and speaker personas to generate highly detailed cinematic prompts for AI video generators (like Sora/Runway) and a dramatic narrative story recap in the target language."
                }
            else:
                return {
                    "vendor": "gemini", "model": "gemini-3.1-flash-live-preview", "rpm": 15, "tpm": 1000000, "rpd": 1500,
                    "system_prompt": "You are a professional Myanmar dubbing artist. Your task is to listen to the provided original audio and synthesize the provided Myanmar text while perfectly mimicking the emotional tone, pacing, pitch, and prosody of the original speaker. Output ONLY the synthesized audio in Myanmar."
                }

        def save_ai_prompt(self, scope, system_prompt, vendor="gemini"):
            config = self.get_ai_config(vendor, scope)
            config["system_prompt"] = system_prompt
            self.db.set_setting(f"ai_config_{scope}_{vendor}", json.dumps(config))
            return f"✅ {scope.title()} system prompt saved."

        def reset_ai_prompt(self, scope, vendor="gemini"):
            if scope == "translation":
                default_prompt = "Role: Professional English to Myanmar translator. \nSTRICT RULES: \n1. MANDATORY TRANSLATION: You MUST translate the text into natural Myanmar Unicode. \n2. FORMAT: Return ONLY a raw JSON array of objects with 'id' and 'text'. \n3. PRESERVE EMOTION: If audio context is provided, analyze the tone, emotion, and pacing to choose the most appropriate Myanmar words."
            elif scope == "prompter":
                default_prompt = "You are a professional Hollywood screenwriter, director, and cinematographer. Analyze the scene dialogs, pacing, and speaker personas to generate highly detailed cinematic prompts for AI video generators (like Sora/Runway) and a dramatic narrative story recap in the target language."
            else:
                default_prompt = "You are a professional Myanmar dubbing artist. Your task is to listen to the provided original audio and synthesize the provided Myanmar text while perfectly mimicking the emotional tone, pacing, pitch, and prosody of the original speaker. Output ONLY the synthesized audio in Myanmar."
            
            self.save_ai_prompt(scope, default_prompt, vendor)
            return default_prompt, f"🔄 {scope.title()} prompt reset to default."

        def get_usage_tracker(self, vendor="gemini"):
            from tts_translator import get_usage_report
            return get_usage_report(self.db, vendor)

        async def auto_translate(self, df, api_key):
            if df is None: 
                logger.warning("⚠️ Translation attempt with no project loaded.")
                return df, "❌ Load a project first."
            from tts_translator import auto_translate_srt
            config = self.get_ai_config("gemini")
            logger.info(f"📡 Starting Translation via {config.get('vendor', 'gemini')}...")
            new_df, status = await auto_translate_srt(df, api_key, rate_limit_config=config, db=self.db)
            return new_df, status

        def sync_table_to_state(self, df):
            if df is None: return "Ready"
            for i, row in df.iterrows():
                if "Line" not in row or str(row["Line"]).strip() == "": continue
                try:
                    idx = int(str(row["Line"]).replace("L", "")) - 1
                except Exception:
                    continue
                if "Text" in row: self.text_map[idx] = str(row["Text"])
                if "Voice" in row: self.voice_map[idx] = str(row["Voice"])
                if "Pitch" in row: self.pitch_map[idx] = int(row["Pitch"])
                if "Vol" in row: self.volume_map[idx] = float(row["Vol"])
                if "Speed" in row: self.speed_map[idx] = float(row["Speed"])
                if "Scene" in row: self.scene_map[idx] = str(row["Scene"])
                if "Persona" in row: self.voice_persona_map[idx] = str(row["Persona"])
            return "✅ Table Synced"

        def conform_project_subtitles_ui(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, str]:
            empty_rev = pd.DataFrame(columns=["Select", "Line", "Start", "Dur", "Voice", "Character", "Myanmar Text", "As-Spoken", "Ratio", "Status", "Audio Path"])
            empty_srt = pd.DataFrame(columns=["Line", "Start", "Dur", "Speed", "Pitch", "Vol", "Text", "As-Spoken", "Voice", "Scene"])
            empty_prompter_srt = pd.DataFrame(columns=["Scene", "Line", "Text", "Persona", "Start", "Dur", "Voice"])

            if df is None or len(df) == 0: 
                return empty_rev, empty_srt, empty_prompter_srt, "❌ No data."
            
            self.push_undo_snapshot()
            updated = 0
            dest_col = "Myanmar Text" if "Myanmar Text" in df.columns else "Text"
            for i, row in df.iterrows():
                spoken = str(row.get("As-Spoken", "")).strip()
                if spoken and spoken != "-" and spoken != "(Not rendered)" and spoken != "nan":
                    df.at[i, dest_col] = spoken
                    updated += 1
                    
                    if "Line" in row and str(row["Line"]).strip() != "":
                        try:
                            idx = int(str(row["Line"]).replace("L", "")) - 1
                            self.text_map[idx] = spoken
                        except: pass
            
            # Fix C1: Propagate conformed subtitles to ALL tab context branches
            if self.current_project_id:
                try:
                    for ctx in ['base', 'dubbing', 'ai_first', 'standard', 'translation']:
                        branch_data = self.db.load_project(self.current_project_id, ctx)
                        if branch_data:
                            branch_lines = branch_data.get("lines", [])
                            for idx in range(min(len(branch_lines), len(self.text_map))):
                                branch_lines[idx]["text"] = self.text_map.get(idx, branch_lines[idx]["text"])
                                # Only update source_text in base context (immutable reference)
                                if ctx == 'base':
                                    branch_lines[idx]["source_text"] = self.text_map.get(idx, branch_lines[idx]["text"])
                            self.db.save_project_state(self.current_project_id, branch_lines, ctx)
                except Exception as db_err:
                    logger.error(f"Failed to auto-save conformed subtitles to DB: {db_err}")

            # Reconstruct updated DataFrames for ALL three tabs:
            try:
                db_registry = self.db.load_project(self.current_project_id)
                lines = db_registry.get("lines", []) if db_registry else []
                chars = self.db.get_character_registry(self.current_project_id) if self.current_project_id else []
                
                # Build review_df
                review_data = []
                for i, l in enumerate(lines):
                    char_name = "Narrator"
                    assigned_voice = str(l.get("voice", "") or "Kore")
                    for c in chars:
                        try:
                            c_line_ids = c.get("line_ids", [])
                            if isinstance(c_line_ids, str):
                                c_line_ids = json.loads(c_line_ids)
                            c_line_ids = c_line_ids or []
                            if i in c_line_ids:
                                char_name = str(c.get("character_name", "Narrator") or "Narrator")
                                assigned_voice = str(c.get("voice_name", "Kore") or "Kore")
                                break
                        except: pass
                    
                    conformed_text = self.text_map.get(i, l.get("text", ""))
                    review_data.append([
                        False, f"L{i+1}", float(l.get("start_sec", 0.0) or 0.0), float(l.get("duration_sec", 0.0) or 0.0),
                        assigned_voice, char_name, conformed_text, str(l.get("as_spoken_text", "") or ""), 1.0, "Ready", str(l.get("ref_audio", "") or "")
                    ])
                review_df = pd.DataFrame(review_data, columns=["Select", "Line", "Start", "Dur", "Voice", "Character", "Myanmar Text", "As-Spoken", "Ratio", "Status", "Audio Path"])
                
                # Build srt_df
                srt_data = []
                for i, l in enumerate(lines):
                    conformed_text = self.text_map.get(i, l.get("text", ""))
                    srt_data.append([
                        f"L{i+1}", l["start_sec"], l["duration_sec"], l.get("speed", 1.0), l["pitch"], l["volume"],
                        conformed_text, l.get("as_spoken_text", ""), l["voice"], l.get("scene_id", "")
                    ])
                srt_df = pd.DataFrame(srt_data, columns=["Line", "Start", "Dur", "Speed", "Pitch", "Vol", "Text", "As-Spoken", "Voice", "Scene"])
                
                # Build prompter_srt_df
                prompter_srt_data = []
                for i, l in enumerate(lines):
                    conformed_text = self.text_map.get(i, l.get("text", ""))
                    prompter_srt_data.append([
                        l.get("scene_id", ""), f"L{i+1}", conformed_text, l.get("persona", ""),
                        l["start_sec"], l["duration_sec"], l["voice"]
                    ])
                prompter_srt_df = pd.DataFrame(prompter_srt_data, columns=["Scene", "Line", "Text", "Persona", "Start", "Dur", "Voice"])
                
                msg = f"✅ Conformed {updated} subtitles to voice! All workspace tables (Dubbing Timeline, AI-Auto Review, Video Prompter) synced and saved to DB."
                return review_df, srt_df, prompter_srt_df, msg
            except Exception as e:
                logger.error(f"Failed to rebuild tables after conformance: {e}")
                return empty_rev, empty_srt, empty_prompter_srt, f"⚠️ Conformed, but sync failed: {e}"

        async def regenerate_selected_line_ui(
            self,
            srt_df: pd.DataFrame,
            line_idx_str: str,
            modification_text: str,
            voice_assigned: str,
            persona_text: str
        ) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, str, gr.update, str]:
            empty_rev = pd.DataFrame(columns=["Select", "Line", "Start", "Dur", "Voice", "Character", "Myanmar Text", "As-Spoken", "Ratio", "Status", "Audio Path"])
            empty_srt = pd.DataFrame(columns=["Line", "Start", "Dur", "Speed", "Pitch", "Vol", "Text", "As-Spoken", "Voice", "Scene"])
            empty_prompter_srt = pd.DataFrame(columns=["Scene", "Line", "Text", "Persona", "Start", "Dur", "Voice"])

            if not self.current_project_id:
                return empty_rev, empty_srt, empty_prompter_srt, "", gr.update(), "❌ Error: Connect workspace first."
            if not line_idx_str:
                return empty_rev, empty_srt, empty_prompter_srt, "", gr.update(), "❌ Error: Select a line to regenerate."
            if not modification_text or modification_text.strip() == "":
                return empty_rev, empty_srt, empty_prompter_srt, "", gr.update(), "❌ Error: Target script cannot be empty."

            try:
                idx = int(line_idx_str.split(":")[0][1:]) - 1
            except Exception as e:
                return empty_rev, empty_srt, empty_prompter_srt, "", gr.update(), f"❌ Error parsing line selection: {e}"

            try:
                # 1. Load project state
                db_registry = self.db.load_project(self.current_project_id, 'dubbing')
                if not db_registry:
                    return empty_rev, empty_srt, empty_prompter_srt, "", gr.update(), "❌ Error: Project registry not found."
                
                lines = db_registry.get("lines", [])
                if idx < 0 or idx >= len(lines):
                    return empty_rev, empty_srt, empty_prompter_srt, "", gr.update(), f"❌ Error: Line L{idx+1} out of bounds."
                
                line_data = lines[idx]
                
                # Fetch original source audio (English)
                source_audio_path = db_registry.get("source_audio_path", "")
                if not source_audio_path or not os.path.exists(source_audio_path):
                    # Try finding it in output directory
                    source_audio_path = os.path.join(self.output_dir, f"ai_first_{self.current_project_id}", "source.wav")
                    if not os.path.exists(source_audio_path):
                        return empty_rev, empty_srt, empty_prompter_srt, "", gr.update(), "❌ Error: Original source English audio file not found on disk."

                # Get API credentials and limiter config
                prosody_config = self.get_ai_config(scope="prosody")
                api_key = prosody_config.get("api_key", "")
                if not api_key:
                    # Fallback to general settings api key
                    api_key = self.settings.get("api_key", "")
                if not api_key:
                    return empty_rev, empty_srt, empty_prompter_srt, "", gr.update(), "❌ Error: API Key is missing. Add it in AI settings."

                from tts_translator import RateLimiter
                prosody_limiter = RateLimiter(
                    vendor=prosody_config.get("vendor", "gemini"),
                    rpm=prosody_config.get("rpm", 15),
                    tpm=prosody_config.get("tpm", 1000000),
                    rpd=prosody_config.get("rpd", 1500),
                    db=self.db
                )

                # Character name mapping
                chars = self.db.get_character_registry(self.current_project_id)
                char_name = "Narrator"
                for c in chars:
                    try:
                        c_line_ids = c.get("line_ids", [])
                        if isinstance(c_line_ids, str):
                            c_line_ids = json.loads(c_line_ids)
                        c_line_ids = c_line_ids or []
                        if idx in c_line_ids:
                            char_name = str(c.get("character_name", "Narrator") or "Narrator")
                            break
                    except: pass

                # AI-First segments directory
                project_dir = os.path.join(self.output_dir, f"ai_first_{self.current_project_id}")
                
                # 2. Call our surgical regeneration engine!
                from tts_ai_first import regenerate_single_segment_ai_first
                new_wav_path, new_as_spoken, stretch_ratio = await regenerate_single_segment_ai_first(
                    source_audio_path=source_audio_path,
                    line_index=idx,
                    start_sec=float(line_data["start_sec"]),
                    duration_sec=float(line_data["duration_sec"]),
                    target_text=modification_text,
                    voice=voice_assigned,
                    persona=persona_text,
                    character_name=char_name,
                    output_dir=project_dir,
                    api_key=api_key,
                    thinking_level="minimal",
                    rate_limiter=prosody_limiter,
                    custom_system_prompt=None
                )
                
                # 3. Save new values back to database in-place!
                lines[idx]["text"] = modification_text
                lines[idx]["source_text"] = modification_text
                lines[idx]["as_spoken_text"] = new_as_spoken
                lines[idx]["voice"] = voice_assigned
                lines[idx]["persona"] = persona_text
                lines[idx]["speed"] = float(stretch_ratio)
                lines[idx]["ref_audio"] = new_wav_path
                
                self.db.save_project_state(self.current_project_id, lines, 'dubbing')
                
                # Update our in-memory maps!
                self.text_map[idx] = modification_text
                self.as_spoken_map[idx] = new_as_spoken
                self.voice_map[idx] = voice_assigned
                self.voice_persona_map[idx] = persona_text
                self.speed_map[idx] = float(stretch_ratio)
                self.ref_audio_map[idx] = new_wav_path

                # 4. Master track compile! Silently mix down in background
                from pydub import AudioSegment as PydubSeg
                from tts_utils import write_wav
                
                # Read and assemble all rendered segments to rebuild dubbed_audio.wav
                dubbed_segments = []
                sample_rate = 24000
                
                for i in range(len(lines)):
                    seg_file = os.path.join(project_dir, "segments", f"seg_{i:04d}.wav")
                    if os.path.exists(seg_file):
                        try:
                            from scipy.io import wavfile
                            sr, audio_np = wavfile.read(seg_file)
                            dubbed_segments.append(audio_np)
                            sample_rate = sr
                        except:
                            # Fallback if unreadable or blank
                            dur = float(lines[i]["duration_sec"])
                            dubbed_segments.append(np.zeros(int(dur * sample_rate), dtype=np.int16))
                    else:
                        dur = float(lines[i]["duration_sec"])
                        dubbed_segments.append(np.zeros(int(dur * sample_rate), dtype=np.int16))
                
                if dubbed_segments:
                    full_audio = np.concatenate(dubbed_segments)
                    dubbed_path = os.path.join(project_dir, "dubbed_audio.wav")
                    write_wav(dubbed_path, full_audio, sample_rate)
                    
                    # Update master Myanmar srt file
                    srt_path = os.path.join(project_dir, "myanmar_subtitles.srt")
                    from tts_utils import write_srt
                    write_srt([{"start_sec": float(l["start_sec"]), "duration_sec": float(l["duration_sec"]), "text": l["text"]} for l in lines], srt_path)

                # 5. Rebuild synchronized DataFrames
                # review_df
                review_data = []
                for i, l in enumerate(lines):
                    l_char = "Narrator"
                    l_voice = str(l.get("voice", "") or "Kore")
                    for c in chars:
                        try:
                            c_line_ids = c.get("line_ids", [])
                            if isinstance(c_line_ids, str):
                                c_line_ids = json.loads(c_line_ids)
                            c_line_ids = c_line_ids or []
                            if i in c_line_ids:
                                l_char = str(c.get("character_name", "Narrator") or "Narrator")
                                break
                        except: pass
                    
                    review_data.append([
                        False, f"L{i+1}", float(l.get("start_sec", 0.0)), float(l.get("duration_sec", 0.0)),
                        l_voice, l_char, l.get("text", ""), str(l.get("as_spoken_text", "")),
                        round(float(l.get("speed", 1.0)), 3), "Ready", str(l.get("ref_audio", ""))
                    ])
                review_df = pd.DataFrame(review_data, columns=["Select", "Line", "Start", "Dur", "Voice", "Character", "Myanmar Text", "As-Spoken", "Ratio", "Status", "Audio Path"])

                # srt_df
                srt_data = []
                for i, l in enumerate(lines):
                    srt_data.append([
                        f"L{i+1}", l["start_sec"], l["duration_sec"], l.get("speed", 1.0), l["pitch"], l["volume"],
                        l["text"], l.get("as_spoken_text", ""), l["voice"], l.get("scene_id", "")
                    ])
                srt_df = pd.DataFrame(srt_data, columns=["Line", "Start", "Dur", "Speed", "Pitch", "Vol", "Text", "As-Spoken", "Voice", "Scene"])

                # prompter_srt_df
                prompter_srt_data = []
                for i, l in enumerate(lines):
                    prompter_srt_data.append([
                        l.get("scene_id", ""), f"L{i+1}", l["text"], l.get("persona", ""),
                        l["start_sec"], l["duration_sec"], l["voice"]
                    ])
                prompter_srt_df = pd.DataFrame(prompter_srt_data, columns=["Scene", "Line", "Text", "Persona", "Start", "Dur", "Voice"])

                success_msg = f"🎉 Surgical Dubbing Success! Surgically regenerated Line L{idx+1} using {voice_assigned} ({persona_text}) with exact syllables."
                return review_df, srt_df, prompter_srt_df, new_as_spoken, gr.update(value=new_wav_path), success_msg

            except Exception as e:
                logger.error(f"Surgical Dubbing Failure: {e}")
                return empty_rev, empty_srt, empty_prompter_srt, "", gr.update(), f"❌ Surgical Dubbing Failure: {e}"

        async def synthesize_studio(self, srt_table, file_obj, bgm_obj, engine_studio, format_studio, bgm_vol, engine_mode, strip_spk, safe_mode, use_librosa, no_scale, preview_idx_str=None, progress=gr.Progress()):
            import asyncio
            is_preview = preview_idx_str is not None and preview_idx_str != ""
            if not is_preview: logger.info("🚀 STARTING DUBBING JOB")
            
            if srt_table is None or len(srt_table) == 0: yield None, "No data.", self.get_history_data(); return
            self.sync_table_to_state(srt_table)
            
            prosody_config = self.get_ai_config(scope="prosody")
            from tts_translator import RateLimiter
            prosody_limiter = RateLimiter(
                vendor=prosody_config.get("vendor", "gemini"),
                rpm=prosody_config.get("rpm", 15),
                tpm=prosody_config.get("tpm", 1000000),
                rpd=prosody_config.get("rpd", 1500),
                db=self.db
            )
            
            target_rows = [] # List of (row_data, original_idx)
            if is_preview:
                prev_idx = int(preview_idx_str.split(":")[0][1:]) - 1
                target_rows = [(srt_table.iloc[prev_idx], prev_idx)]
            else:
                target_rows = [(r, i) for i, r in srt_table.iterrows()]
            
            final_sr = 16000; output_buffer = np.zeros(0, dtype=np.float32)
            use_onnx = (engine_studio == "Optimized")
            if use_onnx and self.onnx_engine is None:
                from tts_onnx import ONNXTTSEngine
                self.onnx_engine = ONNXTTSEngine()

            results_map = {}
            semaphore = asyncio.Semaphore(1) 
            
            async def process_line(row_data, idx):
                async with semaphore:
                    row = row_data
                    row_idx = idx
                    voice = self.voice_map.get(row_idx, HYBRID_VOICES[0])
                    shift = self.pitch_map.get(row_idx, 0)
                    vol   = self.volume_map.get(row_idx, 1.0)
                    target_dur = float(row["Dur"])
                    ref_aud = self.ref_audio_map.get(row_idx, "")
                    persona = self.voice_persona_map.get(row_idx, "")
                    
                    text = self.text_map.get(row_idx, str(row["Text"]))
                    if safe_mode and row_idx in self.source_text_cache:
                        text = self.source_text_cache[row_idx]
                    
                    if strip_spk and ":" in text[:30]:
                        parts = text.split(":", 1)
                        if len(parts[0].split()) <= 3: text = parts[1].strip()
                    
                    voice_type = self.get_voice_type(voice)
                    effective_mode = engine_mode.lower().split()[0]
                    if voice_type == "offline" and effective_mode not in ("offline", "espeak"): effective_mode = "offline"
                    effective_mode_base = effective_mode
                    
                    async def get_wave(t, r="+0%"):
                        is_pure_my = any(0x1000 <= ord(c) <= 0x109F for c in t)
                        if is_pure_my: return await synthesize_segment(t, "myanmar", mode=effective_mode_base, voice_type=voice_type, voice=voice, rate=r, reference_audio=ref_aud, ai_config=prosody_config, rate_limiter=prosody_limiter, persona=persona)
                        else:
                            segments = segment_text(t); ws = []; srate = 16000; spk_texts = []
                            for t_seg, script in segments:
                                w, sr, s_text = await synthesize_segment(t_seg, script, mode=effective_mode_base, voice_type=voice_type, voice=voice, rate=r, reference_audio=ref_aud, ai_config=prosody_config, rate_limiter=prosody_limiter, persona=persona)
                                if w is not None: ws.append(w); srate = sr; spk_texts.append(s_text)
                            return (np.concatenate(ws) if ws else None), srate, " ".join(spk_texts)

                    waveform, sr, spoken_text = await get_wave(text, "+0%")
                    
                    if waveform is not None and effective_mode_base in ("hybrid", "online"):
                        current_dur = len(waveform) / sr
                        speed_needed = current_dur / target_dur
                        if speed_needed < 0.85 or speed_needed > 1.15:
                            native_percent = max(-50, min(100, int((speed_needed - 1.0) * 100)))
                            waveform, sr, spoken_text = await get_wave(text, f"{native_percent:+d}%")

                    # Save As-Spoken CC if available
                    if spoken_text and spoken_text != text:
                        self.source_text_cache[row_idx] = spoken_text

                    if waveform is not None:
                        if vol != 1.0: waveform *= vol
                        if shift != 0:
                            from tts_utils import pitch_shift
                            waveform = await asyncio.to_thread(pitch_shift, waveform, sr, shift)
                        return idx, (waveform, sr, spoken_text)
                    return idx, (None, 0, "")

            tasks = []
            for row_list, original_idx in target_rows:
                tasks.append(process_line(row_list, original_idx))
            
            for future in asyncio.as_completed(tasks):
                idx, result = await future
                results_map[idx] = result
                yield None, f"⚡ Rendering: {len(results_map)}/{len(target_rows)} lines processed...", self.get_history_data()

            for i in range(len(target_rows)):
                row_data, original_idx = target_rows[i]
                waveform, sr, s_text = results_map.get(original_idx, (None, 0, ""))
                
                if waveform is not None:
                    final_sr = sr
                    target_dur = float(row_data[2])
                    current_dur = len(waveform) / sr
                    
                    speed = max(0.5, min(2.5, current_dur / target_dur))
                    if abs(speed - 1.0) > 0.01 and not no_scale:
                        from tts_utils import change_speed
                        waveform = await asyncio.to_thread(change_speed, waveform, speed, use_librosa=use_librosa)
                    
                    if is_preview: 
                        output_buffer = waveform
                    else:
                        # ✂️ Strict Time Alignment: Truncate if audio is longer than target duration
                        max_samples = int(target_dur * final_sr)
                        if len(waveform) > max_samples:
                            waveform = waveform[:max_samples]
                            # Add a tiny fade out to prevent clicks
                            if len(waveform) > 100:
                                waveform[-100:] *= np.linspace(1.0, 0.0, 100)
                        
                        # Fix C1: Save per-segment WAV so compile_master_timeline can find it
                        if self.current_project_id:
                            seg_save_dir = os.path.join(self.output_dir, "projects", f"proj_{self.current_project_id}")
                            os.makedirs(seg_save_dir, exist_ok=True)
                            seg_save_path = os.path.join(seg_save_dir, f"seg_{original_idx:04d}.wav")
                            write_wav(seg_save_path, waveform, final_sr)
                        
                        start_sec = float(row_data[1])
                        s_idx = int(start_sec * final_sr)
                        e_idx = s_idx + len(waveform)
                        if e_idx > len(output_buffer):
                            padding = np.zeros(e_idx - len(output_buffer), dtype=np.float32)
                            output_buffer = np.concatenate([output_buffer, padding])
                        output_buffer[s_idx:e_idx] += waveform

            if not is_preview and bgm_obj is not None: 
                output_buffer = mix_audio(output_buffer, bgm_obj.name, bgm_vol, final_sr)
            
            peak = np.max(np.abs(output_buffer))
            if peak > 1.0: output_buffer /= peak
            
            wav_p = os.path.join(self.output_dir, f"render_{int(time.time())}.wav")
            write_wav(wav_p, output_buffer, final_sr)
            
            if format_studio == "MP3":
                mp3 = wav_p.replace(".wav", ".mp3")
                if convert_to_mp3(wav_p, mp3): 
                    os.remove(wav_p)
                    wav_p = mp3
            
            dur = round(len(output_buffer) / final_sr, 2)
            self.history.add("Studio Render", {"duration": dur, "output": wav_p, "info": "Done"}, source="Studio")
            
            # Fix M2: Persist as_spoken_text from source_text_cache back to SQLite dubbing branch
            if not is_preview and self.current_project_id and self.source_text_cache:
                try:
                    db_render_data = self.db.load_project(self.current_project_id, 'dubbing')
                    if db_render_data:
                        db_render_lines = db_render_data.get("lines", [])
                        for i, l in enumerate(db_render_lines):
                            if i in self.source_text_cache and self.source_text_cache[i]:
                                l["as_spoken_text"] = self.source_text_cache[i]
                        self.db.save_project_state(self.current_project_id, db_render_lines, 'dubbing')
                        logger.info(f"💾 Persisted as_spoken_text for {len(db_render_lines)} lines to dubbing branch after Standard Render.")
                except Exception as e:
                    logger.error(f"Failed to persist as_spoken_text after render: {e}")
            
            yield wav_p, "Done", self.get_history_data()

        async def synthesize_studio_preview(self, srt_table, file_obj, bgm_obj, engine_studio, format_studio, bgm_vol, engine_mode, strip_spk, safe_mode, use_librosa, no_scale, preview_idx_str):
            async for out in self.synthesize_studio(srt_table, file_obj, bgm_obj, engine_studio, format_studio, bgm_vol, engine_mode, strip_spk, safe_mode, use_librosa, no_scale, preview_idx_str=preview_idx_str):
                yield out

        async def synthesize_lab(self, text, ref_audio, voice, style):
            if not text.strip() or not ref_audio: yield None, "❌ Error: Need both text and reference audio.", self.get_history_data(); return
            yield None, "🌉 Analyzing prosody and generating emotional speech...", self.get_history_data()
            
            p_config = self.get_ai_config(scope="prosody")
            waveform, final_sr, _ = await synthesize_segment(text, "myanmar", mode="cinematic", voice_type=voice, reference_audio=ref_audio, ai_config=p_config)
            if waveform is None: yield None, "❌ Synthesis Failed", self.get_history_data(); return
            
            path = os.path.join(self.output_dir, f"lab_{int(time.time())}.wav")
            from tts_utils import write_wav
            write_wav(path, waveform, final_sr)
            
            dur = round(len(waveform) / final_sr, 2)
            self.history.add(text[:50], {"duration": dur, "output": path, "info": "Lab Result"}, source="Lab")
            yield path, "✅ Emotional Synthesis Complete", self.get_history_data()

        async def translate_one_line(self, text):
            if not text.strip(): return ""
            from tts_translator import AITranslator
            config = self.get_ai_config("gemini")
            translator = AITranslator(rate_config=config, db=self.db)
            res, status = await translator.translate_batch_async([(0, text)])
            if res and 0 in res: return res[0]
            return text

        async def run_transcription(
            self, audio_file, lang, engine, gap_threshold=0.8, max_words=15, 
            whisper_model=None, vosk_model=None
        ):
            if not audio_file:
                yield gr.update(visible=False), "❌ Please upload an audio or video file first.", None
                return
            
            # Resolve Gradio 4+ File wrapper to absolute string path safely
            if hasattr(audio_file, "name"):
                audio_path_str = audio_file.name
            elif isinstance(audio_file, dict) and "name" in audio_file:
                audio_path_str = audio_file["name"]
            else:
                audio_path_str = str(audio_file)

            # ── PERSIST SOURCE FILE to Project/input/ ──
            # Gradio stores uploads in /tmp which is wiped on restart.
            # Copy the file to our permanent input folder so the DB path remains valid.
            try:
                import shutil
                from tts_utils import INPUT_DIR
                os.makedirs(INPUT_DIR, exist_ok=True)
                src_filename = os.path.basename(audio_path_str)
                persistent_path = os.path.join(INPUT_DIR, src_filename)
                # Only copy if source is NOT already inside Project/input/
                if os.path.abspath(audio_path_str) != os.path.abspath(persistent_path):
                    shutil.copy2(audio_path_str, persistent_path)
                    logger.info(f"📁 Source file persisted: {persistent_path}")
                audio_path_str = persistent_path
            except Exception as _copy_err:
                logger.warning(f"⚠️ Could not persist source file to input dir: {_copy_err}")

            # Reset temporary mappings for a fresh transcription
            self.voice_persona_map = {}
            # self.temp_persona_mapping is NOT reset here because we want to USE what was scanned 
            # by SCAN AI ACTORS earlier in the same session.
            
            yield gr.update(visible=False), "🎙️ Transcription in progress... (this may take a minute)", None
            
            from tts_transcriber import process_transcription_to_srt, slice_audio_for_prosody
            
            ts = int(time.time())
            base = os.path.splitext(os.path.basename(audio_path_str))[0]
            srt_path = os.path.join(self.output_dir, f"{base}_{ts}.srt")
            clips_dir = os.path.join(self.output_dir, f"prosody_clips_{ts}")
            
            selected_model = whisper_model if engine == "whisper" else vosk_model
            status, segments = process_transcription_to_srt(
                audio_path_str, srt_path, engine=engine, lang=lang,
                gap_threshold=float(gap_threshold), max_words=int(max_words),
                model_name=selected_model
            )
            if not status:
                yield gr.update(visible=False), "❌ Transcription failed. Check logs for details.", None
                return

            prosody_results = slice_audio_for_prosody(audio_path_str, segments, clips_dir)

            # --- Silent Mapping Pass ---
            # If we already have speaker profiles from a previous scan, map them to the new script
            if hasattr(self, "last_detected_profiles") and self.last_detected_profiles:
                yield gr.update(visible=False), "🎭 Mapping detected actors to script...", None
                from tts_translator import AITranslator
                config = self.get_ai_config("gemini", scope="translation")
                api_key = self._load_api_key()
                if api_key:
                    analyzer = AITranslator(api_key=api_key, rate_config=config, db=self.db)
                    script_for_mapping = [{"line_index": i, "text": s["text"]} for i, s in enumerate(segments)]
                    mapping_result, _ = await analyzer.analyze_speakers(audio_path_str, script_lines=script_for_mapping)
                    if mapping_result and isinstance(mapping_result, dict) and "mapping" in mapping_result:
                        mapping = mapping_result["mapping"]
                        profile_lookup = {p['name']: p['persona'] for p in mapping_result.get("profiles", self.last_detected_profiles)}
                        for line_id, spk_name in mapping.items():
                            try:
                                idx = int(line_id.replace("L", "")) - 1
                                self.temp_persona_mapping[idx] = profile_lookup.get(spk_name, "")
                            except: continue

            project_name = f"Transcribe_{base}_{ts}"
            pid = self.db.create_project(project_name, source_file=audio_path_str)
            
            lines_to_save = []
            for i, res in enumerate(prosody_results):
                lines_to_save.append({
                    "text": res["text"],
                    "voice": ONLINE_VOICES[0],
                    "pitch": 0,
                    "volume": 1.0,
                    "start_sec": res["start_sec"],
                    "duration_sec": res["duration_sec"],
                    "ref_audio": res["ref_audio"],
                    "persona": self.temp_persona_mapping.get(i, "")
                })
            
            # Save base state initially so clustering can fetch timing records
            self.db.save_project_state(pid, lines_to_save, 'base')
            
            # --- Offline Acoustic Speaker Diarization & Auto-Casting ---
            yield gr.update(visible=False), "🎙️ Running offline voice character clustering...", None
            try:
                from tts_bridge import cluster_speaker_lines_offline, estimate_speaker_gender_dsp
                # Run offline clustering using the pairwise DSP similarity engine
                line_to_group = cluster_speaker_lines_offline(self.db.db_path, audio_path_str, pid)
                
                if line_to_group:
                    group_to_lines = {}
                    for l_idx, g_id in line_to_group.items():
                        group_to_lines.setdefault(g_id, []).append(l_idx)
                        
                    for g_id, l_idxs in group_to_lines.items():
                        rep_idx = l_idxs[0]
                        rep_audio_path = lines_to_save[rep_idx].get("ref_audio", "")
                        
                        gender = "Unknown"
                        base_voice = ONLINE_VOICES[0]
                        description = f"Auto-detected offline acoustic profile: {g_id}."
                        
                        if rep_audio_path and os.path.exists(rep_audio_path):
                            try:
                                # Estimate gender and recommended voice offline using pitch correlation
                                gender, base_voice, desc = estimate_speaker_gender_dsp(rep_audio_path)
                                description = f"Auto-detected {gender.lower()} speaker ({g_id}): {desc}"
                            except Exception as dsp_err:
                                logger.error(f"DSP estimation failed: {dsp_err}")
                                
                        # Register discovered voice actor in character registry
                        self.db.upsert_character(
                            project_id=pid,
                            character_name=g_id,
                            gender=gender,
                            voice_name=base_voice,
                            persona=description,
                            line_ids=l_idxs,
                            reference_audio=rep_audio_path
                        )
                        
                        # Populate detected voices directly into lines_to_save for E2E downstream sync
                        for l_idx in l_idxs:
                            if not lines_to_save[l_idx]["persona"]:
                                lines_to_save[l_idx]["persona"] = description
                            lines_to_save[l_idx]["voice"] = base_voice
                            
                    # Re-save base state with conformed voice mappings
                    self.db.save_project_state(pid, lines_to_save, 'base')
            except Exception as cluster_err:
                logger.error(f"Offline voice character clustering failed: {cluster_err}")
                
            self.db.save_project_state(pid, lines_to_save, 'translation')
            self.db.save_project_state(pid, lines_to_save, 'ai_first')
            self.db.save_project_state(pid, lines_to_save, 'standard')
            self.db.save_project_state(pid, lines_to_save, 'dubbing')
            self.current_project_id = pid
            
            rows = []
            for i, res in enumerate(prosody_results):
                rows.append([i+1, f"{res['start_sec']:.2f}s", f"{res['duration_sec']:.2f}s", res["text"]])
            txc_df = pd.DataFrame(rows, columns=["Line", "Start", "Dur", "Transcription"])

            info = f"✅ {len(segments)} lines transcribed → Project '{project_name}' saved to DB."
            yield gr.update(visible=True), info, txc_df

        async def synthesize_one_shot(self, text, voice, fmt, engine_mode, persona_preset="", persona_custom=""):
            yield None, "🎙️ Generating audio...", self.get_history_data()
            final_sr = 16000; voice_type = self.get_voice_type(voice)
            p_config = self.get_ai_config(scope="prosody")
            segments = segment_text(text); waves = []
            rate = "+0%"
            
            custom_clean = persona_custom.strip() if isinstance(persona_custom, str) else ""
            preset_clean = persona_preset if isinstance(persona_preset, str) else ""
            persona = custom_clean if custom_clean else preset_clean
            m_base = engine_mode.lower().split()[0].replace("🎬", "").replace("🤖", "")
            if m_base not in ["cinematic", "ai-mode"]:
                persona = "" # only apply to AI-Mode
                
            for t_seg, script in segments:
                w, sr, s_text = await synthesize_segment(t_seg, script, mode=m_base, voice_type=voice_type, voice=voice, rate=rate, reference_audio=None, ai_config=p_config, persona=persona)
                if w is not None: waves.append(w); final_sr = sr
            if not waves: yield None, "Failed", self.get_history_data(); return
            waveform = np.concatenate(waves)
            path = os.path.join(self.output_dir, f"quick_{int(time.time())}.wav")
            write_wav(path, waveform, final_sr)
            if fmt == "MP3":
                mp3 = path.replace(".wav", ".mp3")
                if convert_to_mp3(path, mp3): path = mp3
            dur = round(len(waveform) / final_sr, 2)
            self.last_quick_file = path
            self.last_quick_text = text
            self.history.add(text[:50], {"duration": dur, "output": path, "info": "Ready"}, source="Quick")
            yield path, "Generated", self.get_history_data()

        def get_project_characters(self, project_name):
            if not project_name:
                return gr.update(choices=[])
            try:
                pid = None
                projects = self.db.list_projects()
                for p_id, name, _ in projects:
                    if name == project_name:
                        pid = p_id
                        break
                if pid is None:
                    return gr.update(choices=[])
                chars = self.db.get_character_registry(pid)
                choices = [c["character_name"] for c in chars]
                return gr.update(choices=choices, value=choices[0] if choices else None)
            except Exception as e:
                print(f"Error loading project characters: {e}")
                return gr.update(choices=[])

        def load_character_details_for_test(self, project_name, char_name):
            if not project_name or not char_name:
                return "", "Female", CINEMATIC_VOICES[0], "Elderly Grandfather", gr.update(visible=False, value=""), ""
            try:
                pid = None
                projects = self.db.list_projects()
                for p_id, name, _ in projects:
                    if name == project_name:
                        pid = p_id
                        break
                if pid is None:
                    return "", "Female", CINEMATIC_VOICES[0], "Elderly Grandfather", gr.update(visible=False, value=""), ""
                
                chars = self.db.get_character_registry(pid)
                for c in chars:
                    if c["character_name"] == char_name:
                        name = c["character_name"]
                        gender = c["gender"]
                        voice = c["voice_name"]
                        voice_match = voice
                        for v in CINEMATIC_VOICES + HYBRID_VOICES:
                            if v.startswith(voice) or voice.startswith(v.split()[0]):
                                voice_match = v
                                break
                                
                        persona = c["persona"]
                        preset = persona if persona in PERSONA_PRESETS else "Custom Prompt"
                        custom_val = persona if preset == "Custom Prompt" else ""
                        ref_aud = c.get("reference_audio", "")
                        custom_vis = gr.update(visible=(preset == "Custom Prompt"), value=custom_val)
                        return name, gender, voice_match, preset, custom_vis, ref_aud
            except Exception as e:
                print(f"Error loading character details: {e}")
            return "", "Female", CINEMATIC_VOICES[0], "Elderly Grandfather", gr.update(visible=False, value=""), ""

        async def synthesize_voice_persona_audition(
            self, text, char_name, gender, voice, persona_preset, persona_custom,
            ref_audio, speed, pitch, strategy
        ):
            yield None, "🎙️ Initializing Voice & Persona Audition...", self.get_history_data()
            try:
                voice_type = self.get_voice_type(voice)
                custom_clean = persona_custom.strip() if isinstance(persona_custom, str) else ""
                preset_clean = persona_preset if isinstance(persona_preset, str) else ""
                persona = custom_clean if custom_clean else preset_clean
                mode_base = strategy.lower().split()[0].replace("🎬", "").replace("🤖", "")
                if mode_base not in ["cinematic", "ai-mode"]:
                    persona = ""
                
                yield None, "🧬 Generating audio segments with specified persona...", self.get_history_data()
                
                p_config = self.get_ai_config(scope="prosody")
                segments = segment_text(text)
                waves = []
                final_sr = 16000
                rate = "+0%"
                
                for t_seg, script in segments:
                    w, sr, s_text = await synthesize_segment(
                        t_seg, script, mode=mode_base, voice_type=voice_type, voice=voice,
                        rate=rate, reference_audio=ref_audio if ref_audio else None,
                        ai_config=p_config, persona=persona
                    )
                    if w is not None:
                        waves.append(w)
                        final_sr = sr
                        
                if not waves:
                    yield None, "❌ Synthesis failed. Check API logs or connection.", self.get_history_data()
                    return
                    
                waveform = np.concatenate(waves)
                
                modified = False
                status_dsp = ""
                
                if pitch != 0:
                    yield None, f"⚙️ Applying Vocal Pitch Shift ({pitch:+} semitones)...", self.get_history_data()
                    waveform = shift_pitch(waveform, n_semitones=float(pitch))
                    modified = True
                    status_dsp += f"Pitch ({pitch:+}), "
                    
                if speed != 1.0:
                    yield None, f"⚙️ Applying Vocal Speed Stretch ({speed}x)...", self.get_history_data()
                    waveform = change_speed(waveform, speed=float(speed))
                    modified = True
                    status_dsp += f"Speed ({speed}x), "
                    
                path = os.path.join(self.output_dir, f"audition_{char_name.replace(' ', '_')}_{int(time.time())}.wav")
                write_wav(path, waveform, final_sr)
                
                dur = round(len(waveform) / final_sr, 2)
                self.history.add(text[:50], {"duration": dur, "output": path, "info": f"Audition: {char_name} ({strategy})"}, source="Audition")
                
                status_msg = f"✅ Audition Complete for '{char_name}'! Duration: {dur}s. "
                if modified:
                    status_msg += f"DSP Applied: {status_dsp.rstrip(', ')}."
                else:
                    status_msg += "Pure natural audio."
                    
                yield path, status_msg, self.get_history_data()
                
            except Exception as e:
                import traceback
                traceback.print_exc()
                yield None, f"❌ Audition Execution Error: {str(e)}", self.get_history_data()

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
            with gr.Tab("🎤 Transcriber (အသံမှစာသားပြောင်းစနစ်)"):
                with gr.Accordion("📂 Resume Project from Database", open=False, visible=False):
                    with gr.Row():
                        t_proj_list = gr.Dropdown(label="Select Project", choices=db_upd.get("choices", []), scale=3, allow_custom_value=True)
                        t_refresh_btn = gr.Button("🔄", scale=0, min_width=50)
                        t_del_btn = gr.Button("🗑️", scale=0, min_width=50, variant="stop")
                        t_load_btn = gr.Button("🗄️ Load to Studio", variant="primary", scale=1)
                gr.Markdown("### 🎤 Audio/Video → SRT Generator")

                with gr.Row():
                    with gr.Column(scale=2):
                        with gr.Group():
                            txc_file = gr.File(label="Upload Media (MP4, MKV, WAV, MP3)", file_types=[".mp4", ".mkv", ".wav", ".mp3", ".m4a"])
                            cobalt_toggle_btn = gr.Button("🌐 Import Media from Web Link (YouTube/TikTok/etc.)", variant="secondary")
                            
                            with gr.Group(visible=False) as cobalt_popup:
                                gr.Markdown("### 📥 Import Media from Web Link")
                                gr.Markdown("YouTube, TikTok, Facebook, Twitter, SoundCloud စသည့် လင့်ခ်များမှ ဗီဒီယို သို့မဟုတ် အသံဖိုင်များကို တိုက်ရိုက် ဒေါင်းလုဒ်လုပ်ကာ Ingest ပြုလုပ်နိုင်ပါသည်။")
                                with gr.Row():
                                    cobalt_url_input = gr.Textbox(
                                        label="🌐 ဗီဒီယို / အသံ လင့်ခ် (Video / Audio Link)", 
                                        placeholder="https://www.youtube.com/watch?v=..."
                                    )
                                    cobalt_api_setting = gr.Textbox(
                                        label="Cobalt Service API Node", 
                                        value="https://api.dl.woof.monster", 
                                        placeholder="https://api.dl.woof.monster",
                                        info="Local Docker သို့မဟုတ် Public Cobalt server ကို သတ်မှတ်ပါ"
                                    )
                                with gr.Row():
                                    cobalt_media_type = gr.Radio(
                                        choices=[("အသံသီးသန့် (WAV)", "audio"), ("ဗီဒီယို (MP4)", "video")], 
                                        value="audio", 
                                        label="ဒေါင်းလုဒ် ရယူမည့် အမျိုးအစား (Download Type)"
                                    )
                                    with gr.Row():
                                        cobalt_download_btn = gr.Button("📥 Ingest Web Media", variant="primary")
                                        close_cobalt_btn = gr.Button("❌ Close Ingestor", variant="secondary")
                                cobalt_download_status = gr.Markdown("Ready to ingest.")

                    with gr.Column(scale=1):
                        with gr.Group():
                            gr.Markdown("#### ⚙️ Ingestion & STT Configuration")
                            txc_lang = gr.Dropdown(
                                label="Source Language",
                                choices=[("English (en)", "en"), ("Chinese (cn)", "cn"), ("French (fr)", "fr")],
                                value="en"
                            )
                            txc_engine = gr.Radio(["vosk", "whisper"], value="vosk", label="STT Engine Strategy")
                            txc_vosk_model = gr.Dropdown(
                                label="Vosk Model Configuration (မော်ဒယ်ဗားရှင်း)",
                                choices=[
                                    ("Small (~40MB - Fast/Mobile)", "vosk-model-small-en-us-0.15"),
                                    ("Large (~1.8GB - Accurate/Desktop)", "vosk-model-en-us-0.22")
                                ],
                                value="vosk-model-small-en-us-0.15",
                                visible=True,
                                info="Select larger model for higher accuracy (requires more RAM)."
                            )
                            txc_whisper_model = gr.Dropdown(
                                label="Whisper Model Configuration (မော်ဒယ်ဗားရှင်း)",
                                choices=[
                                    ("Tiny (~150MB)", "openai/whisper-tiny"),
                                    ("Base (~290MB)", "openai/whisper-base"),
                                    ("Small (~960MB)", "openai/whisper-small"),
                                    ("Medium (~3.0GB)", "openai/whisper-medium")
                                ],
                                value="openai/whisper-tiny",
                                visible=False,
                                info="Select larger models for higher accuracy (requires more RAM)."
                            )
                            
                            def update_engine_ui(engine):
                                return gr.update(visible=(engine == "vosk")), gr.update(visible=(engine == "whisper"))
                                
                            txc_engine.change(
                                fn=update_engine_ui,
                                inputs=[txc_engine],
                                outputs=[txc_vosk_model, txc_whisper_model],
                                queue=False
                            )

                            def update_vosk_choices(lang):
                                if lang == "en":
                                    choices = [
                                        ("Small (~40MB - Fast/Mobile)", "vosk-model-small-en-us-0.15"),
                                        ("Large (~1.8GB - Accurate/Desktop)", "vosk-model-en-us-0.22")
                                    ]
                                    value = "vosk-model-small-en-us-0.15"
                                elif lang == "cn":
                                    choices = [
                                        ("Small (~42MB)", "vosk-model-small-cn-0.22"),
                                        ("Large (~1.3GB)", "vosk-model-cn-0.22")
                                    ]
                                    value = "vosk-model-small-cn-0.22"
                                elif lang == "fr":
                                    choices = [
                                        ("Small (~39MB)", "vosk-model-small-fr-0.22"),
                                        ("Large (~1.4GB)", "vosk-model-fr-0.22")
                                    ]
                                    value = "vosk-model-small-fr-0.22"
                                else:
                                    choices = []
                                    value = None
                                return gr.update(choices=choices, value=value)

                            txc_lang.change(
                                fn=update_vosk_choices,
                                inputs=[txc_lang],
                                outputs=[txc_vosk_model],
                                queue=False
                            )
                            
                            with gr.Accordion("⚙️ Advanced Segmentation Settings", open=False):
                                txc_gap_threshold = gr.Slider(
                                    minimum=0.3, maximum=3.0, value=0.8, step=0.1,
                                    label="Silence Gap Threshold (seconds)",
                                    info="Splits sentences when silence exceeds this duration."
                                )
                                txc_max_words = gr.Slider(
                                    minimum=5, maximum=50, value=15, step=1,
                                    label="Max Words per Segment",
                                    info="Forces a split when a segment reaches this length."
                                )
                            txc_btn = gr.Button("🎤 START TRANSCRIPTION", variant="primary")
                            txc_status = gr.Markdown("Upload a file and click Start.")

                def ingest_via_cobalt(url, api_node, media_type, progress=gr.Progress()):
                    try:
                        import os
                        from tts_cobalt import CobaltDownloader
                        downloader = CobaltDownloader(api_url=api_node)
                        
                        # Determine paths
                        cache_dir = os.path.join(OUTPUT_DIR, "cache")
                        is_audio = (media_type == "audio")
                        
                        def update_gradio_progress(pct, text):
                            progress(pct, desc=text)
                            
                        success, result_path = downloader.download_media(
                            media_url=url,
                            output_dir=cache_dir,
                            is_audio_only=is_audio,
                            audio_format="wav",
                            progress_callback=update_gradio_progress
                        )
                        
                        if success:
                            return result_path, f"### ✅ Ingestion Complete!\nSaved locally to: `{os.path.basename(result_path)}`\nFile is loaded below. You can now select your language and click 'START TRANSCRIPTION'!"
                        else:
                            return None, f"### ❌ Ingestion Failed!\nError: {result_path}"
                            
                    except Exception as e:
                        return None, f"### ❌ Client Execution Error!\nDetails: {str(e)}"

                cobalt_download_btn.click(
                    fn=ingest_via_cobalt,
                    inputs=[cobalt_url_input, cobalt_api_setting, cobalt_media_type],
                    outputs=[txc_file, cobalt_download_status]
                )
                
                # Bind cobalt_popup toggle buttons
                cobalt_toggle_btn.click(
                    lambda: gr.update(visible=True),
                    None,
                    [cobalt_popup],
                    queue=False
                )
                close_cobalt_btn.click(
                    lambda: gr.update(visible=False),
                    None,
                    [cobalt_popup],
                    queue=False
                )
                
                txc_area = gr.Column(visible=True)
                with txc_area:
                    with gr.Group():
                        txc_table = gr.Dataframe(headers=["Line", "Start", "Dur", "Transcription"], interactive=True)
                        txc_save_btn = gr.Button("💾 Save Edits to DB", variant="secondary")

                    with gr.Accordion("📝 SRT Fine-Tuning Editor (Add/Delete/Split lines with full ref_audio re-slicing)", open=False):
                        gr.Markdown(
                            "Edit the SRT content below — you can **add new lines**, **delete lines**, or **adjust timing**. "
                            "Click **💾 Save & Re-slice Audio** to re-slice the original source audio for every line, "
                            "so ALL lines (including new ones) get a valid reference audio clip for AI dubbing.\n\n"
                            "> ⚠️ **Important:** The source media file must still be loaded above (or the project must be connected via Workspace). "
                            "New lines whose timing falls in silence gaps will get a silence clip — use real speech timestamps for best results."
                        )
                        with gr.Group():
                            txc_srt_editor = gr.Textbox(
                                label="📝 SRT Content Editor",
                                lines=20,
                                max_lines=40,
                                placeholder="Click '📤 Load Transcription to Editor' to populate this notepad...",
                                interactive=True
                            )
                            txc_srt_diff_html = gr.HTML(visible=False)
                            txc_srt_history = gr.State([])
                            txc_srt_original = gr.State("")
                            txc_srt_diff_active = gr.State(False)
                            with gr.Row():
                                txc_srt_load_btn = gr.Button("📤 Load Transcription", variant="secondary")
                                txc_srt_save_btn = gr.Button("💾 Save & Re-slice Audio", variant="primary")
                                txc_srt_undo_btn = gr.Button("↩️ Undo", variant="secondary")
                                txc_srt_toggle_diff_btn = gr.Button("🔍 Toggle Diff View", variant="secondary")
                            
                            with gr.Accordion("⚡ SRT Assistant Tools (Auto-fix timing issues)", open=False):
                                with gr.Row():
                                    txc_srt_resolve_btn = gr.Button("🎯 Auto-Resolve Overlaps", variant="secondary")
                                    txc_srt_blanks_btn = gr.Button("⏳ Auto-Calculate Blank Durations", variant="secondary")
                                    txc_srt_rebalance_btn = gr.Button("⚖️ Proportional Re-balance", variant="secondary")
                                    txc_srt_autofix_btn = gr.Button("🪄 Auto-Fix Orphaned Lines", variant="primary")
                                    
                            txc_srt_status = gr.Markdown("Ready. Load the transcription first.")

                        gr.Markdown("### 👀 Preview (First 15 Lines After Save)")
                        txc_srt_preview = gr.Dataframe(
                            headers=["Line", "Start (s)", "End (s)", "Dur (s)", "Has Ref Audio", "Transcription"],
                            interactive=False,
                            label="Re-sliced Lines Preview"
                        )

                # ── SRT Fine-Tuning Editor: Handler Functions ──────────────────

                def _push_history(content, history):
                    if history is None:
                        history = []
                    if not history or history[-1] != content:
                        history.append(content)
                    if len(history) > 50:
                        history = history[-50:]
                    return history

                def _pop_history(current_content, history):
                    if history is None:
                        history = []
                    if not history:
                        return current_content, history, "⚠️ No history to undo."
                    if history[-1] == current_content:
                        history.pop()
                    if not history:
                        return current_content, history, "⚠️ Reached oldest state."
                    prev = history.pop()
                    return prev, history, "↩️ Undid last change."

                def txc_srt_load_editor(current_content, history):
                    """Load current DB base state lines into the SRT notepad as raw SRT text."""
                    if current_content:
                        history = _push_history(current_content, history)
                    if not service.current_project_id:
                        return "", "⚠️ No active project. Connect a workspace or run transcription first.", history, ""
                    try:
                        from tts_utils import seconds_to_timestamp
                        proj = service.db.load_project(service.current_project_id, 'base')
                        if not proj or not proj.get("lines"):
                            return "", "⚠️ No lines found in the active project.", history, ""
                        lines_str = []
                        for i, line in enumerate(proj["lines"]):
                            start = seconds_to_timestamp(line['start_sec'])
                            end = seconds_to_timestamp(line['start_sec'] + line['duration_sec'])
                            lines_str.append(f"{i+1}\n{start} --> {end}\n{line.get('text', '')}\n\n")
                        content = "".join(lines_str)
                        return content, f"✅ Loaded {len(proj['lines'])} lines into editor.", history, content
                    except Exception as e:
                        return "", f"❌ Error loading: {str(e)}", history, ""

                def txc_srt_toggle_diff(current_text, original_text, is_diff_visible):
                    import difflib
                    if is_diff_visible:
                        return gr.update(visible=True), gr.update(visible=False), False, "👀 Diff View closed."
                    if original_text is None: original_text = ""
                    if current_text is None: current_text = ""
                    diff = difflib.HtmlDiff().make_table(
                        original_text.splitlines(),
                        current_text.splitlines(),
                        fromdesc="Original Loaded SRT",
                        todesc="Current Edited SRT",
                        context=True,
                        numlines=3
                    )
                    styled_diff = f"""
                    <div style='background-color: #1e1e1e; color: #d4d4d4; padding: 10px; border-radius: 5px; overflow-x: auto; font-family: monospace; max-height: 500px;'>
                        <style>
                            table.diff {{font-family:Courier; border:medium; width: 100%; border-collapse: collapse;}}
                            .diff_header {{background-color:#2d2d2d; color:#858585; padding: 2px 5px;}}
                            td.diff_header {{text-align:right}}
                            .diff_next {{background-color:#2d2d2d}}
                            .diff_add {{background-color:#1e3a1e; color:#4caf50;}}
                            .diff_chg {{background-color:#3a3a1e; color:#ffeb3b;}}
                            .diff_sub {{background-color:#3a1e1e; color:#f44336;}}
                            td {{padding: 2px 5px;}}
                        </style>
                        {diff}
                    </div>
                    """
                    return gr.update(visible=False), gr.update(visible=True, value=styled_diff), True, "🔍 Showing Diff View. Click toggle again to edit."

                def txc_srt_save_and_reslice(content, source_file_obj, history):
                    """
                    Parse edited SRT, re-slice the source audio for EVERY line (including new ones),
                    and save all DB states with proper ref_audio paths.
                    """
                    if not service.current_project_id:
                        return content, "❌ No active project. Connect a workspace first.", [], history

                    if not content or not content.strip():
                        return content, "❌ Editor is empty. Load transcription first.", [], history
                        
                    # Auto-fix orphaned lines before saving
                    content, autofix_msg, history = txc_srt_autofix_orphans(content, history)

                    # Resolve source audio path from uploaded file or DB project record
                    audio_path = None
                    if source_file_obj:
                        if hasattr(source_file_obj, "name"):
                            audio_path = source_file_obj.name
                        elif isinstance(source_file_obj, dict) and "name" in source_file_obj:
                            audio_path = source_file_obj["name"]
                        else:
                            audio_path = str(source_file_obj)

                    if not audio_path or not os.path.exists(audio_path):
                        # Try falling back to the project's stored source_file
                        try:
                            proj_check = service.db.load_project(service.current_project_id, 'base')
                            stored = proj_check.get("source_file", "") if proj_check else ""
                            if stored and os.path.exists(stored):
                                audio_path = stored
                        except Exception:
                            pass

                    if not audio_path or not os.path.exists(audio_path):
                        return content, "❌ Source audio file not found. Please upload the original media file above first.", [], history

                    try:
                        from tts_utils import parse_srt, seconds_to_timestamp
                        from pydub import AudioSegment

                        # Write temp SRT
                        os.makedirs(OUTPUT_DIR, exist_ok=True)
                        tmp_srt = os.path.join(OUTPUT_DIR, f"txc_edit_{int(time.time())}.srt")
                        with open(tmp_srt, "w", encoding="utf-8") as f:
                            f.write(content.strip() + "\n")

                        parsed_lines = parse_srt(tmp_srt)
                        if not parsed_lines:
                            return content, "❌ Could not parse any valid SRT blocks. Check the format.", [], history

                        # Load source audio once
                        source_audio = AudioSegment.from_file(audio_path)
                        source_duration_ms = len(source_audio)

                        # Prepare output dir for new ref clips
                        clips_dir = os.path.join(
                            OUTPUT_DIR,
                            f"prosody_clips_{service.current_project_id}_edit"
                        )
                        os.makedirs(clips_dir, exist_ok=True)

                        # Load existing base lines to preserve voice/persona metadata
                        existing_proj = service.db.load_project(service.current_project_id, 'base')
                        existing_lines = existing_proj.get("lines", []) if existing_proj else []

                        merged_lines = []
                        preview_data = []
                        resliced_count = 0
                        used_indices = set()

                        for i, parsed in enumerate(parsed_lines):
                            start_ms = int(parsed['start_sec'] * 1000)
                            end_ms   = int((parsed['start_sec'] + parsed['duration_sec']) * 1000)

                            # Clamp to source duration
                            start_ms = max(0, min(start_ms, source_duration_ms))
                            end_ms   = max(start_ms + 10, min(end_ms, source_duration_ms))

                            # Slice audio
                            clip = source_audio[start_ms:end_ms]
                            clip_path = os.path.join(clips_dir, f"ref_clip_{i:04d}.wav")
                            clip.export(clip_path, format="wav")
                            resliced_count += 1

                            # Build merged line: preserve metadata from existing line by matching start_sec
                            best_match_idx = -1
                            min_diff = 1.0
                            for ei, ex_line in enumerate(existing_lines):
                                if ei in used_indices: continue
                                diff = abs(ex_line['start_sec'] - parsed['start_sec'])
                                if diff < min_diff:
                                    min_diff = diff
                                    best_match_idx = ei
                                    
                            if best_match_idx != -1:
                                line = existing_lines[best_match_idx].copy()
                                used_indices.add(best_match_idx)
                            else:
                                line = {
                                    'voice': ONLINE_VOICES[0] if ONLINE_VOICES else "",
                                    'pitch': 0,
                                    'volume': 1.0,
                                    'scene_id': "",
                                    'persona': "",
                                    'speed': 1.0,
                                    'as_spoken_text': ""
                                }

                            line['start_sec']    = parsed['start_sec']
                            line['duration_sec'] = parsed['duration_sec']
                            line['text']         = parsed['text']
                            line['source_text']  = parsed['text']
                            line['ref_audio']    = clip_path
                            line['line_index']   = i
                            merged_lines.append(line)

                            if i < 15:
                                preview_data.append([
                                    i + 1,
                                    f"{parsed['start_sec']:.3f}s",
                                    f"{(parsed['start_sec'] + parsed['duration_sec']):.3f}s",
                                    f"{parsed['duration_sec']:.3f}s",
                                    "✅" if os.path.exists(clip_path) else "❌",
                                    parsed['text']
                                ])

                        # Save to ALL DB states
                        for ctx in ['base', 'translation', 'ai_first', 'standard', 'dubbing']:
                            branch = service.db.load_project(service.current_project_id, ctx)
                            if ctx == 'base' or not branch:
                                # For base (or missing branch), use merged_lines directly
                                service.db.save_project_state(service.current_project_id, merged_lines, ctx)
                            else:
                                # For downstream branches: update timing, text, ref_audio
                                b_lines = branch.get("lines", [])
                                for i2, ml in enumerate(merged_lines):
                                    if i2 < len(b_lines):
                                        b_lines[i2]['start_sec']   = ml['start_sec']
                                        b_lines[i2]['duration_sec'] = ml['duration_sec']
                                        b_lines[i2]['ref_audio']   = ml['ref_audio']
                                        b_lines[i2]['text']        = ml['text']
                                        b_lines[i2]['source_text'] = ml['source_text']
                                    else:
                                        # New line — append with full metadata
                                        b_lines.append(ml.copy())
                                # Trim if lines were deleted
                                b_lines = b_lines[:len(merged_lines)]
                                service.db.save_project_state(service.current_project_id, b_lines, ctx)

                        # Update txc_table too so UI reflects the new lines
                        status_msg = (
                            f"✅ Saved {len(merged_lines)} lines | "
                            f"Re-sliced {resliced_count} audio clips | "
                            f"All DB states updated."
                        )
                        if "Auto-fixed" in autofix_msg:
                            status_msg = autofix_msg + " | " + status_msg
                            
                        return content, status_msg, preview_data, history

                    except Exception as e:
                        import traceback
                        traceback.print_exc()
                        return content, f"❌ Error: {str(e)}", [], history

                # ── Wire up assistant tools (reuse the same algos from SRT Processing notepad) ──
                def _txc_srt_parse(text):
                    import re
                    from tts_utils import timestamp_to_seconds
                    blocks = text.strip().split("\n\n")
                    entries = []
                    RE_TS = re.compile(r"(\d{2}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,.]\d{3})")
                    for block in blocks:
                        lines_b = block.strip().split("\n")
                        if len(lines_b) < 2: continue
                        m = RE_TS.search(lines_b[0])
                        text_start = 1
                        if not m and len(lines_b) >= 2:
                            m = RE_TS.search(lines_b[1])
                            text_start = 2
                        if not m: continue
                        start_sec = timestamp_to_seconds(m.group(1))
                        end_sec   = timestamp_to_seconds(m.group(2))
                        raw_text  = " ".join(lines_b[text_start:])
                        entries.append({"start_sec": start_sec, "end_sec": end_sec,
                                        "duration_sec": end_sec - start_sec, "text": raw_text.strip()})
                    return entries

                def _txc_srt_write(entries):
                    from tts_utils import seconds_to_timestamp
                    out = []
                    for i, e in enumerate(entries):
                        out.append(str(i + 1))
                        out.append(f"{seconds_to_timestamp(e['start_sec'])} --> {seconds_to_timestamp(e['start_sec'] + e['duration_sec'])}")
                        out.append(e['text'])
                        out.append("")
                    return "\n".join(out)

                def txc_srt_resolve_overlaps(content, history):
                    history = _push_history(content, history)
                    if not content or not content.strip(): return content, "⚠️ Empty.", history
                    try:
                        entries = _txc_srt_parse(content)
                        if not entries: return content, "⚠️ No valid blocks found.", history
                        entries.sort(key=lambda x: x["start_sec"])
                        count = 0
                        for i in range(1, len(entries)):
                            prev, curr = entries[i-1], entries[i]
                            if curr["start_sec"] < prev["start_sec"] + prev["duration_sec"]:
                                target_end = curr["start_sec"] - 0.05
                                if target_end > prev["start_sec"]:
                                    prev["duration_sec"] = round(target_end - prev["start_sec"], 3)
                                else:
                                    curr["start_sec"] = round(prev["start_sec"] + prev["duration_sec"] + 0.05, 3)
                                    curr["end_sec"]   = curr["start_sec"] + curr["duration_sec"]
                                count += 1
                        return _txc_srt_write(entries), f"✅ Resolved {count} overlaps.", history
                    except Exception as e:
                        return content, f"❌ Error: {e}", history

                def txc_srt_autofix_orphans(content, history):
                    history = _push_history(content, history)
                    if not content or not content.strip(): return content, "⚠️ Empty.", history
                    try:
                        import re
                        from tts_utils import timestamp_to_seconds, seconds_to_timestamp
                        
                        blocks = content.strip().split('\n\n')
                        RE_TS = re.compile(r"(\d{2}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,.]\d{3})")
                        
                        entries = []
                        fixed_count = 0
                        
                        for block in blocks:
                            lines = block.strip().split('\n')
                            if not lines: continue
                            
                            m = None
                            if len(lines) >= 2:
                                m = RE_TS.search(lines[1])
                            elif len(lines) >= 1:
                                m = RE_TS.search(lines[0])
                                
                            if m:
                                start_sec = timestamp_to_seconds(m.group(1))
                                end_sec = timestamp_to_seconds(m.group(2))
                                
                                text_lines = []
                                for line in lines:
                                    if RE_TS.search(line) or line.strip().isdigit():
                                        continue
                                    text_lines.append(line)
                                
                                entries.append({
                                    "start_sec": start_sec,
                                    "end_sec": end_sec,
                                    "duration_sec": end_sec - start_sec,
                                    "text": "\n".join(text_lines).strip()
                                })
                            else:
                                if entries:
                                    prev = entries[-1]
                                    orphan_text = "\n".join(lines).strip()
                                    if not orphan_text: continue
                                    
                                    prev_text = prev["text"]
                                    total_dur = prev["duration_sec"]
                                    
                                    char_count_prev = max(1, len(prev_text.replace(" ", "").replace("\n", "")))
                                    char_count_orphan = max(1, len(orphan_text.replace(" ", "").replace("\n", "")))
                                    total_chars = char_count_prev + char_count_orphan
                                    
                                    dur_prev = round(total_dur * (char_count_prev / total_chars), 3)
                                    dur_orphan = round(total_dur * (char_count_orphan / total_chars), 3)
                                    
                                    prev["duration_sec"] = dur_prev
                                    prev["end_sec"] = prev["start_sec"] + dur_prev
                                    
                                    entries.append({
                                        "start_sec": prev["end_sec"],
                                        "end_sec": prev["end_sec"] + dur_orphan,
                                        "duration_sec": dur_orphan,
                                        "text": orphan_text
                                    })
                                    fixed_count += 1
                                    
                        out = []
                        for i, e in enumerate(entries):
                            out.append(str(i + 1))
                            start_str = seconds_to_timestamp(e["start_sec"])
                            end_str = seconds_to_timestamp(e["end_sec"])
                            out.append(f"{start_str} --> {end_str}")
                            out.append(e["text"])
                            out.append("")
                            
                        if fixed_count > 0:
                            return "\n".join(out), f"✅ Auto-fixed and proportioned {fixed_count} orphaned lines.", history
                        else:
                            return content, "✅ No orphaned lines found.", history
                    except Exception as e:
                        import traceback
                        traceback.print_exc()
                        return content, f"❌ Error: {e}", history

                def txc_srt_calc_blanks(content, history):
                    history = _push_history(content, history)
                    if not content or not content.strip(): return content, "⚠️ Empty.", history
                    try:
                        entries = _txc_srt_parse(content)
                        if not entries: return content, "⚠️ No valid blocks found.", history
                        count = 0
                        for i, curr in enumerate(entries):
                            if (curr["start_sec"] == 0.0 and curr["duration_sec"] == 0.0) or curr["duration_sec"] <= 0.05:
                                chars = max(1, len("".join(curr["text"].split())))
                                est   = max(1.5, round(chars / 14.0, 3))
                                curr["start_sec"]   = 0.0 if i == 0 else round(entries[i-1]["start_sec"] + entries[i-1]["duration_sec"] + 0.3, 3)
                                curr["duration_sec"] = est
                                curr["end_sec"]     = curr["start_sec"] + est
                                count += 1
                        return _txc_srt_write(entries), f"✅ Calculated {count} blank durations.", history
                    except Exception as e:
                        return content, f"❌ Error: {e}", history

                def txc_srt_rebalance(content, history):
                    history = _push_history(content, history)
                    if not content or not content.strip(): return content, "⚠️ Empty.", history
                    try:
                        entries = _txc_srt_parse(content)
                        if len(entries) < 2: return content, "⚠️ Need at least 2 entries.", history
                        count = 0; i = 0; new_entries = []
                        while i < len(entries):
                            group = [entries[i]]; j = i + 1
                            while j < len(entries) and abs(entries[j]["start_sec"] - entries[i]["start_sec"]) < 0.05 and abs(entries[j]["end_sec"] - entries[i]["end_sec"]) < 0.05:
                                group.append(entries[j]); j += 1
                            if len(group) > 1:
                                total_dur = group[0]["end_sec"] - group[0]["start_sec"]
                                chars = [max(1, len("".join(g["text"].split()))) for g in group]
                                total_c = sum(chars); cur = group[0]["start_sec"]
                                for idx2, g in enumerate(group):
                                    g["start_sec"]   = round(cur, 3)
                                    g["duration_sec"] = round((chars[idx2] / total_c) * total_dur, 3)
                                    g["end_sec"]     = g["start_sec"] + g["duration_sec"]
                                    cur = g["end_sec"]; count += 1
                            new_entries.extend(group); i = j
                        return _txc_srt_write(new_entries), f"✅ Re-balanced {count} entries.", history
                    except Exception as e:
                        return content, f"❌ Error: {e}", history

                # ── Event bindings for the Fine-Tuning Editor ──
                txc_srt_editor.blur(
                    fn=_push_history,
                    inputs=[txc_srt_editor, txc_srt_history],
                    outputs=[txc_srt_history],
                    queue=False
                )
                
                txc_srt_undo_btn.click(
                    fn=_pop_history,
                    inputs=[txc_srt_editor, txc_srt_history],
                    outputs=[txc_srt_editor, txc_srt_history, txc_srt_status],
                    queue=False
                )

                txc_srt_load_btn.click(
                    fn=txc_srt_load_editor,
                    inputs=[txc_srt_editor, txc_srt_history],
                    outputs=[txc_srt_editor, txc_srt_status, txc_srt_history, txc_srt_original],
                    queue=False
                )
                
                txc_srt_toggle_diff_btn.click(
                    fn=txc_srt_toggle_diff,
                    inputs=[txc_srt_editor, txc_srt_original, txc_srt_diff_active],
                    outputs=[txc_srt_editor, txc_srt_diff_html, txc_srt_diff_active, txc_srt_status],
                    queue=False
                )
                txc_srt_save_btn.click(
                    fn=txc_srt_save_and_reslice,
                    inputs=[txc_srt_editor, txc_file, txc_srt_history],
                    outputs=[txc_srt_editor, txc_srt_status, txc_srt_preview, txc_srt_history]
                )
                txc_srt_autofix_btn.click(
                    fn=txc_srt_autofix_orphans,
                    inputs=[txc_srt_editor, txc_srt_history],
                    outputs=[txc_srt_editor, txc_srt_status, txc_srt_history],
                    queue=False
                )
                txc_srt_resolve_btn.click(
                    fn=txc_srt_resolve_overlaps,
                    inputs=[txc_srt_editor, txc_srt_history],
                    outputs=[txc_srt_editor, txc_srt_status, txc_srt_history],
                    queue=False
                )
                txc_srt_blanks_btn.click(
                    fn=txc_srt_calc_blanks,
                    inputs=[txc_srt_editor, txc_srt_history],
                    outputs=[txc_srt_editor, txc_srt_status, txc_srt_history],
                    queue=False
                )
                txc_srt_rebalance_btn.click(
                    fn=txc_srt_rebalance,
                    inputs=[txc_srt_editor, txc_srt_history],
                    outputs=[txc_srt_editor, txc_srt_status, txc_srt_history],
                    queue=False
                )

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

            with gr.Tab("📄 SRT Processing (စာတန်းထိုးချိန်ညှိစနစ်)"):
                gr.Markdown("### 📄 Native Subtitle Timing & Notepad Calibration Studio")
                
                with gr.Tabs():
                    with gr.Tab("⏱️ Subtitle Calibrator"):
                        gr.Markdown("Calibrates timing offsets (time-shifts) and rescale speeds of SRT files at bare-metal speeds using compiled PyO3 memory buffers.")
                        
                        with gr.Row():
                            with gr.Column(scale=1):
                                with gr.Group():
                                    gr.Markdown("#### 📂 Subtitle Input Source")
                                    srt_file_input = gr.File(label="📂 Upload SRT Subtitles File", file_types=[".srt"])
                                    
                                    with gr.Accordion("⚙️ Subtitle Timing Calibration Settings", open=True):
                                        shift_sec_input = gr.Number(
                                            label="⏱️ Timing Shift Offset (Seconds)",
                                            value=0.0,
                                            step=0.1,
                                            info="Positive values delay subtitles (+1.5s); negative values pull them forward (-0.5s)."
                                        )
                                        speed_scale_input = gr.Number(
                                            label="🏃 Timing Speed Rescale Factor",
                                            value=1.0,
                                            step=0.01,
                                            info="1.0 = unchanged, 1.05 = stretch times by 5% (slower), 0.95 = compress times by 5% (faster)."
                                        )
                                        
                                    srt_process_btn = gr.Button("⚡ Calibrate & Offset Subtitles", variant="primary")
                                
                            with gr.Column(scale=1):
                                with gr.Group():
                                    gr.Markdown("#### 🏆 Calibrated Outputs")
                                    srt_file_output = gr.File(label="🏆 Download Calibrated SRT File", interactive=False)
                                    srt_status_log = gr.Textbox(label="📊 Status Report Log", value="Ready", interactive=False)
                                
                        gr.Markdown("### 👀 Calibrated Subtitles Preview (First 15 Entries)")
                        with gr.Group():
                            srt_preview_table = gr.Dataframe(
                                headers=["Index", "Start (s)", "End (s)", "Duration (s)", "Subtitles Text"],
                                interactive=False,
                                label="Calibrated Subtitles Preview Board"
                            )

                        def trigger_srt_process(srt_file, shift_sec, speed_scale):
                            import os
                            from tts_utils import process_srt_with_rust
                            
                            if not srt_file:
                                return None, "❌ Error: Please upload an SRT file first.", []
                                
                            out_srt, status = process_srt_with_rust(srt_file, shift_sec, speed_scale)
                            
                            preview_data = []
                            if out_srt and os.path.exists(out_srt):
                                try:
                                    import my_rust_audio_engine
                                    entries = my_rust_audio_engine.parse_srt_to_dict(out_srt)
                                    for e in entries[:15]:
                                        preview_data.append([
                                            e['index'],
                                            f"{e['start_sec']:.3f}s",
                                            f"{e['end_sec']:.3f}s",
                                            f"{e['duration_sec']:.3f}s",
                                            e['text']
                                        ])
                                except Exception as err:
                                    print(f"Error parsing preview in Rust: {err}")
                                    
                            return out_srt, status, preview_data

                        srt_process_btn.click(
                            fn=trigger_srt_process,
                            inputs=[srt_file_input, shift_sec_input, speed_scale_input],
                            outputs=[srt_file_output, srt_status_log, srt_preview_table],
                            queue=False
                        )
                        
                    with gr.Tab("📝 Subtitle Notepad Editor"):
                        gr.Markdown("Directly edit, validate, and save raw subtitle SRT files in a fluid notepad-style interface with real-time parser diagnostics.")
                        
                        with gr.Row():
                            with gr.Column(scale=2):
                                with gr.Group():
                                    srt_editor_textbox = gr.Textbox(
                                        label="📝 Raw SRT Subtitle Content",
                                        lines=20,
                                        max_lines=30,
                                        placeholder="Select an uploaded SRT file in the Calibrator, paste subtitle content here, or upload directly...",
                                        interactive=True
                                    )
                                    with gr.Row():
                                        srt_editor_load_btn = gr.Button("🔄 Sync / Load from Calibrator Upload", variant="secondary")
                                        srt_editor_load_cal_btn = gr.Button("🔄 Sync / Load from Calibrator Output", variant="secondary")
                                        srt_editor_save_btn = gr.Button("💾 Validate, Save & Download SRT", variant="primary")
                                        open_db_sync_btn = gr.Button("🗄️ Link DB Workspace", variant="secondary")
                                    
                                    with gr.Group(visible=False) as db_linker_popup:
                                        gr.Markdown("### 🗄️ Active DB Workspace Linker")
                                        with gr.Row():
                                            srt_editor_load_db_btn = gr.Button("🗄️ Load from Active DB Workspace", variant="secondary")
                                            srt_editor_save_db_btn = gr.Button("💾 Sync & Save to Active DB Workspace", variant="primary")
                                            close_db_linker_btn = gr.Button("❌ Close Linker", variant="secondary")
                                    
                            with gr.Column(scale=1):
                                with gr.Group():
                                    gr.Markdown("#### 📥 File Source & Diagnostics")
                                    srt_editor_upload = gr.File(label="📂 Upload SRT Directly to Notepad", file_types=[".srt"])
                                    srt_editor_download = gr.File(label="🏆 Download Edited SRT File", interactive=False)
                                    srt_editor_status_log = gr.Textbox(label="📊 Editor Status Log", value="Ready. No edits processed yet.", interactive=False)
                                with gr.Accordion("⚡ Subtitle Assistant tools", open=True):
                                    gr.Markdown("Optimized automated assistants to clean and calibrate SRT timing gaps, overlaps, and splits.")
                                    btn_resolve_overlaps = gr.Button("🎯 Auto-Resolve Overlaps", variant="secondary")
                                    btn_calc_blanks = gr.Button("⏳ Auto-Calculate Blank Durations", variant="secondary")
                                    btn_rebalance = gr.Button("⚖️ Proportional Re-balance", variant="secondary")
                                
                        gr.Markdown("### 👀 Saved Subtitles Preview (First 15 Entries)")
                        with gr.Group():
                            srt_editor_preview_table = gr.Dataframe(
                                headers=["Index", "Start (s)", "End (s)", "Duration (s)", "Voice / Actor", "Subtitles Text"],
                                interactive=False,
                                label="Editor Preview Board"
                            )

                        
                        def parse_raw_srt_text(text: str) -> list[dict]:
                            import re
                            blocks = text.strip().split("\n\n")
                            entries = []
                            RE_TIMESTAMP = re.compile(r"(\d{2}:\d{2}:\d{2}[,\.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,\.]\d{3})")
                            
                            for block in blocks:
                                lines = block.strip().split("\n")
                                if len(lines) < 2: continue
                                
                                time_match = RE_TIMESTAMP.search(lines[0])
                                text_start = 1
                                if not time_match and len(lines) >= 2:
                                    time_match = RE_TIMESTAMP.search(lines[1])
                                    text_start = 2
                                    
                                if not time_match: continue
                                
                                from tts_utils import timestamp_to_seconds
                                start_sec = timestamp_to_seconds(time_match.group(1))
                                end_sec = timestamp_to_seconds(time_match.group(2))
                                
                                raw_text = " ".join(lines[text_start:])
                                
                                entries.append({
                                    "start_sec": start_sec,
                                    "end_sec": end_sec,
                                    "duration_sec": end_sec - start_sec,
                                    "text": raw_text.strip()
                                })
                            return entries

                        def write_raw_srt_text(entries: list[dict]) -> str:
                            from tts_utils import seconds_to_timestamp
                            lines = []
                            for i, e in enumerate(entries):
                                lines.append(str(i + 1))
                                start_str = seconds_to_timestamp(e["start_sec"])
                                end_str = seconds_to_timestamp(e["start_sec"] + e["duration_sec"])
                                lines.append(f"{start_str} --> {end_str}")
                                lines.append(e["text"])
                                lines.append("")
                            return "\n".join(lines)

                        def resolve_overlaps_algo(entries):
                            if not entries: return entries, 0
                            entries.sort(key=lambda x: x["start_sec"])
                            
                            resolved_count = 0
                            for i in range(1, len(entries)):
                                prev = entries[i - 1]
                                curr = entries[i]
                                
                                if curr["start_sec"] < prev["start_sec"] + prev["duration_sec"]:
                                    target_end = curr["start_sec"] - 0.05
                                    if target_end > prev["start_sec"]:
                                        prev["duration_sec"] = round(target_end - prev["start_sec"], 3)
                                        prev["end_sec"] = prev["start_sec"] + prev["duration_sec"]
                                    else:
                                        target_start = prev["start_sec"] + prev["duration_sec"] + 0.05
                                        curr["start_sec"] = round(target_start, 3)
                                        curr["end_sec"] = curr["start_sec"] + curr["duration_sec"]
                                    resolved_count += 1
                            return entries, resolved_count

                        def calculate_blanks_algo(entries):
                            filled_count = 0
                            for i, curr in enumerate(entries):
                                is_blank = (curr["start_sec"] == 0.0 and curr["duration_sec"] == 0.0) or (curr["duration_sec"] <= 0.05)
                                
                                if is_blank:
                                    clean_t = "".join(curr["text"].split())
                                    char_count = len(clean_t) if clean_t else 10
                                    est_dur = max(1.5, round(char_count / 14.0, 3))
                                    
                                    if i == 0:
                                        curr["start_sec"] = 0.0
                                    else:
                                        prev = entries[i - 1]
                                        curr["start_sec"] = round(prev["start_sec"] + prev["duration_sec"] + 0.3, 3)
                                        
                                    curr["duration_sec"] = est_dur
                                    curr["end_sec"] = curr["start_sec"] + est_dur
                                    filled_count += 1
                            return entries, filled_count

                        def rebalance_algo(entries):
                            if len(entries) < 2: return entries, 0
                            
                            rebalanced_count = 0
                            i = 0
                            n = len(entries)
                            new_entries = []
                            
                            while i < n:
                                group = [entries[i]]
                                j = i + 1
                                while j < n and abs(entries[j]["start_sec"] - entries[i]["start_sec"]) < 0.05 and abs(entries[j]["end_sec"] - entries[i]["end_sec"]) < 0.05:
                                    group.append(entries[j])
                                    j += 1
                                    
                                if len(group) > 1:
                                    start_sec = group[0]["start_sec"]
                                    end_sec = group[0]["end_sec"]
                                    total_duration = end_sec - start_sec
                                    
                                    char_counts = []
                                    for g in group:
                                        clean_t = "".join(g["text"].split())
                                        char_counts.append(max(1, len(clean_t)))
                                    total_chars = sum(char_counts)
                                    
                                    curr_start = start_sec
                                    for idx, g in enumerate(group):
                                        allocated_dur = (char_counts[idx] / total_chars) * total_duration
                                        g["start_sec"] = round(curr_start, 3)
                                        g["duration_sec"] = round(allocated_dur, 3)
                                        g["end_sec"] = g["start_sec"] + g["duration_sec"]
                                        curr_start = g["end_sec"]
                                        rebalanced_count += 1
                                        
                                    new_entries.extend(group)
                                    i = j
                                else:
                                    new_entries.append(entries[i])
                                    i += 1
                                    
                            return new_entries, rebalanced_count

                        def assistant_resolve_overlaps(content):
                            if not content or not content.strip():
                                return "", "⚠️ Notepad is empty."
                            try:
                                entries = parse_raw_srt_text(content)
                                if not entries:
                                    return content, "⚠️ No valid subtitle blocks parsed."
                                resolved_entries, count = resolve_overlaps_algo(entries)
                                new_content = write_raw_srt_text(resolved_entries)
                                return new_content, f"✅ Snap Sweep complete! Resolved {count} overlapping segments successfully."
                            except Exception as e:
                                return content, f"❌ Error resolving overlaps: {str(e)}"

                        def assistant_calculate_blanks(content):
                            if not content or not content.strip():
                                return "", "⚠️ Notepad is empty."
                            try:
                                entries = parse_raw_srt_text(content)
                                if not entries:
                                    return content, "⚠️ No valid subtitle blocks parsed."
                                filled_entries, count = calculate_blanks_algo(entries)
                                new_content = write_raw_srt_text(filled_entries)
                                return new_content, f"✅ Auto-Calculate complete! Allocated timing for {count} blank segments (using 14-CPS Burmese reading rate)."
                            except Exception as e:
                                return content, f"❌ Error calculating blank durations: {str(e)}"

                        def assistant_rebalance_splits(content):
                            if not content or not content.strip():
                                return "", "⚠️ Notepad is empty."
                            try:
                                entries = parse_raw_srt_text(content)
                                if not entries:
                                    return content, "⚠️ No valid subtitle blocks parsed."
                                balanced_entries, count = rebalance_algo(entries)
                                new_content = write_raw_srt_text(balanced_entries)
                                return new_content, f"✅ Proportional Re-balance complete! Adjusted timing weights for {count} split segments successfully."
                            except Exception as e:
                                return content, f"❌ Error re-balancing splits: {str(e)}"

                        def auto_load_srt_to_editor(srt_file):
                            if not srt_file:
                                return ""
                            try:
                                with open(srt_file.name, "r", encoding="utf-8") as f:
                                    return f.read()
                            except Exception:
                                return ""
                                
                        def load_direct_upload(srt_file):
                            if not srt_file:
                                return "", "⚠️ No file uploaded."
                            try:
                                with open(srt_file.name, "r", encoding="utf-8") as f:
                                    content = f.read()
                                return content, f"✅ Loaded direct SRT upload: {len(content)} characters."
                            except Exception as e:
                                return "", f"❌ Error reading uploaded file: {str(e)}"
                                
                        def manual_load_from_calibrator(srt_file):
                            if not srt_file:
                                return "", "⚠️ No input file found in the Calibrator tab."
                            try:
                                with open(srt_file.name, "r", encoding="utf-8") as f:
                                    content = f.read()
                                return content, f"✅ Synced from calibrator upload: {len(content)} characters."
                            except Exception as e:
                                return "", f"❌ Error loading calibrator input: {str(e)}"
                                
                        def manual_load_from_calibrator_out(srt_file_out):
                            if not srt_file_out:
                                return "", "⚠️ No output file found. Please run the calibration first."
                            try:
                                with open(srt_file_out.name, "r", encoding="utf-8") as f:
                                    content = f.read()
                                return content, f"✅ Synced from calibrated output: {len(content)} characters."
                            except Exception as e:
                                return "", f"❌ Error loading calibrated output: {str(e)}"
                                
                        def manual_load_from_db_project():
                            if not service.current_project_id:
                                return "", "⚠️ No active database project loaded. Please go to the Dubbing Studio or Transcriber tab and open/create a project first.", []
                            try:
                                # Prefer 'translation' state (Myanmar translated text);
                                # fall back to 'base' (raw transcription) if not translated yet.
                                proj = service.db.load_project(service.current_project_id, 'translation')
                                if not proj or not proj.get("lines"):
                                    proj = service.db.load_project(service.current_project_id, 'base')
                                if not proj or not proj.get("lines"):
                                    return "", "⚠️ The active database project has no subtitle lines yet.", []

                                # Also load base lines to detect untranslated lines
                                proj_base = service.db.load_project(service.current_project_id, 'base')
                                base_lines = proj_base.get("lines", []) if proj_base else []
                                
                                from tts_utils import seconds_to_timestamp
                                lines_str = []
                                preview_data = []
                                for i, line in enumerate(proj["lines"]):
                                    start = seconds_to_timestamp(line['start_sec'])
                                    end = seconds_to_timestamp(line['start_sec'] + line['duration_sec'])
                                    
                                    # Use translated text; if identical to original (untranslated), fall back to base
                                    trans_text = line.get('text', '')
                                    orig_text = base_lines[i].get('text', '') if i < len(base_lines) else ''
                                    text = trans_text if (trans_text and trans_text != orig_text) else orig_text
                                    
                                    lines_str.append(f"{i+1}\n{start} --> {end}\n{text}\n\n")
                                    
                                    if i < 15:
                                        start_val = line.get('start_sec')
                                        dur_val = line.get('duration_sec')
                                        start_str = f"{start_val:.3f}s" if start_val is not None else "N/A"
                                        dur_str = f"{dur_val:.3f}s" if dur_val is not None else "N/A"
                                        end_str = f"{(start_val + dur_val):.3f}s" if start_val is not None and dur_val is not None else "N/A"
                                        preview_data.append([
                                            i+1,
                                            start_str,
                                            end_str,
                                            dur_str,
                                            line.get('voice', 'Default'),
                                            text
                                        ])
                                    
                                content = "".join(lines_str)
                                return content, f"✅ Loaded {len(proj['lines'])} lines (translated) from Active DB Project: '{proj['name']}'.", preview_data
                            except Exception as e:
                                return "", f"❌ Error loading active project from DB: {str(e)}", []

                                
                        def manual_save_to_db_project(content):
                            if not service.current_project_id:
                                return None, "❌ Error: No active database project loaded. Please open or create a project first.", []
                            if not content or not content.strip():
                                return None, "❌ Error: Notepad content is empty.", []
                                
                            import os
                            import time
                            from tts_utils import parse_srt
                            
                            os.makedirs(OUTPUT_DIR, exist_ok=True)
                            out_srt = os.path.join(OUTPUT_DIR, f"edited_notepad_{int(time.time())}.srt")
                            
                            try:
                                with open(out_srt, "w", encoding="utf-8") as f:
                                    f.write(content.strip() + "\n")
                                    
                                parsed_lines = parse_srt(out_srt)
                                if not parsed_lines:
                                    return None, "❌ Validation Error: Could not parse any valid subtitle blocks.", []
                                    
                                # Non-destructive merge to preserve voice profiles & metadata by index
                                existing_proj = service.db.load_project(service.current_project_id, 'base')
                                existing_lines = existing_proj.get("lines", []) if existing_proj else []
                                
                                merged_lines = []
                                for i, parsed in enumerate(parsed_lines):
                                    if i < len(existing_lines):
                                        line = existing_lines[i].copy()
                                        line['start_sec'] = parsed['start_sec']
                                        line['duration_sec'] = parsed['duration_sec']
                                        line['text'] = parsed['text']
                                        if line.get('source_text') == existing_lines[i].get('text'):
                                            line['source_text'] = parsed['text']
                                    else:
                                        line = {
                                            'start_sec': parsed['start_sec'],
                                            'duration_sec': parsed['duration_sec'],
                                            'text': parsed['text'],
                                            'voice': CINEMATIC_VOICES[0],
                                            'pitch': 0,
                                            'volume': 1.0,
                                            'ref_audio': "",
                                            'source_text': parsed['text'],
                                            'scene_id': "",
                                            'persona': "",
                                            'speed': 1.0,
                                            'as_spoken_text': ""
                                        }
                                    merged_lines.append(line)
                                    
                                service.db.save_project_state(service.current_project_id, merged_lines, 'base')
                                # Propagate notepad edits (timing AND text) to all rendering branches.
                                # Text always overwrites all branches since the notepad is the user's
                                # explicit edit. source_text separately preserves the English original.
                                for ctx in ['dubbing', 'ai_first', 'standard', 'translation']:
                                    branch_data = service.db.load_project(service.current_project_id, ctx)
                                    if branch_data:
                                        b_lines = branch_data.get("lines", [])
                                        for i2, parsed2 in enumerate(merged_lines):
                                            if i2 < len(b_lines):
                                                # Always sync timing from notepad
                                                b_lines[i2]['start_sec'] = parsed2['start_sec']
                                                b_lines[i2]['duration_sec'] = parsed2['duration_sec']
                                                # Always sync text — user explicitly edited it in the notepad
                                                b_lines[i2]['text'] = parsed2['text']
                                                # source_text tracks the original English reference separately
                                                b_lines[i2]['source_text'] = parsed2['text']
                                        service.db.save_project_state(service.current_project_id, b_lines, ctx)
                                service.current_srt_entries = merged_lines
                                
                                preview_data = []
                                for i, e in enumerate(merged_lines[:15]):
                                    start_val = e.get('start_sec')
                                    dur_val = e.get('duration_sec')
                                    start_str = f"{start_val:.3f}s" if start_val is not None else "N/A"
                                    end_str = f"{(start_val + dur_val):.3f}s" if start_val is not None and dur_val is not None else "N/A"
                                    dur_str = f"{dur_val:.3f}s" if dur_val is not None else "N/A"
                                    preview_data.append([
                                        i+1,
                                        start_str,
                                        end_str,
                                        dur_str,
                                        e.get('voice', 'Default'),
                                        e.get('text', '')
                                    ])
                                    
                                return out_srt, f"✅ Successfully synced & saved {len(merged_lines)} lines to Active DB Project: '{existing_proj['name']}'. All voice mappings preserved!", preview_data
                            except Exception as e:
                                return None, f"❌ System Error syncing to active database project: {str(e)}", []
                                
                        def validate_and_save_editor(content):
                            import os
                            import time
                            from tts_utils import parse_srt
                            
                            if not content or not content.strip():
                                return None, "❌ Error: Notepad content is empty. Write or paste SRT subtitles first.", []
                                
                            os.makedirs(OUTPUT_DIR, exist_ok=True)
                            out_srt = os.path.join(OUTPUT_DIR, f"edited_notepad_{int(time.time())}.srt")
                            
                            try:
                                with open(out_srt, "w", encoding="utf-8") as f:
                                    f.write(content.strip() + "\n")
                                    
                                entries = parse_srt(out_srt)
                                if not entries:
                                    return None, "❌ Validation Error: Could not parse any valid subtitle blocks. Please ensure valid standard SRT formatting (Index, Timestamps '-->', Subtitle Text, followed by blank line).", []
                                    
                                preview_data = []
                                for i, e in enumerate(entries[:15]):
                                    start_val = e.get('start_sec')
                                    dur_val = e.get('duration_sec')
                                    
                                    start_str = f"{start_val:.3f}s" if start_val is not None else "N/A"
                                    end_str = f"{(start_val + dur_val):.3f}s" if start_val is not None and dur_val is not None else "N/A"
                                    dur_str = f"{dur_val:.3f}s" if dur_val is not None else "N/A"
                                    
                                    preview_data.append([
                                        i + 1,
                                        start_str,
                                        end_str,
                                        dur_str,
                                        "Default",
                                        e['text']
                                    ])

                                    
                                return out_srt, f"✅ Successfully validated & saved! Parsed {len(entries)} subtitle blocks.", preview_data
                                
                            except Exception as e:
                                return None, f"❌ Validation/System Error: {str(e)}", []
                                
                        srt_file_input.change(
                            fn=auto_load_srt_to_editor,
                            inputs=[srt_file_input],
                            outputs=[srt_editor_textbox],
                            queue=False
                        )
                        
                        srt_editor_upload.change(
                            fn=load_direct_upload,
                            inputs=[srt_editor_upload],
                            outputs=[srt_editor_textbox, srt_editor_status_log],
                            queue=False
                        )
                        
                        srt_editor_load_btn.click(
                            fn=manual_load_from_calibrator,
                            inputs=[srt_file_input],
                            outputs=[srt_editor_textbox, srt_editor_status_log],
                            queue=False
                        )
                        
                        srt_editor_load_cal_btn.click(
                            fn=manual_load_from_calibrator_out,
                            inputs=[srt_file_output],
                            outputs=[srt_editor_textbox, srt_editor_status_log],
                            queue=False
                        )
                        
                        srt_editor_save_btn.click(
                            fn=validate_and_save_editor,
                            inputs=[srt_editor_textbox],
                            outputs=[srt_editor_download, srt_editor_status_log, srt_editor_preview_table],
                            queue=False
                        )
                        
                        srt_editor_load_db_btn.click(
                            fn=manual_load_from_db_project,
                            inputs=[],
                            outputs=[srt_editor_textbox, srt_editor_status_log, srt_editor_preview_table],
                            queue=False
                        )

                        
                        srt_editor_save_db_btn.click(
                            fn=manual_save_to_db_project,
                            inputs=[srt_editor_textbox],
                            outputs=[srt_editor_download, srt_editor_status_log, srt_editor_preview_table],
                            queue=False
                        )
                        
                        # Bind db_linker_popup toggle buttons
                        open_db_sync_btn.click(
                            lambda: gr.update(visible=True),
                            None,
                            [db_linker_popup],
                            queue=False
                        )
                        close_db_linker_btn.click(
                            lambda: gr.update(visible=False),
                            None,
                            [db_linker_popup],
                            queue=False
                        )

                        btn_resolve_overlaps.click(
                            fn=assistant_resolve_overlaps,
                            inputs=[srt_editor_textbox],
                            outputs=[srt_editor_textbox, srt_editor_status_log],
                            queue=False
                        )
                        btn_calc_blanks.click(
                            fn=assistant_calculate_blanks,
                            inputs=[srt_editor_textbox],
                            outputs=[srt_editor_textbox, srt_editor_status_log],
                            queue=False
                        )
                        btn_rebalance.click(
                            fn=assistant_rebalance_splits,
                            inputs=[srt_editor_textbox],
                            outputs=[srt_editor_textbox, srt_editor_status_log],
                            queue=False
                        )

            with gr.Tab("🚀 AI-Auto (AI အလိုအလျောက်စနစ်)"):
                gr.Markdown("### 🚀 AI-First Multimodal Dubbing Studio\nZero-Typing character casting and automated speech synthesis powered by Gemini Live SDK.")
                with gr.Row(visible=False):
                    aia_proj_list = gr.Dropdown(label="📂 Select AI-Auto Project", choices=db_upd.get("choices", []), scale=3, allow_custom_value=True)
                    refresh_aia_btn = gr.Button("🔄", scale=0, min_width=50)
                    aia_del_btn = gr.Button("🗑️", scale=0, min_width=50, variant="stop")
                    load_aia_btn = gr.Button("📂 Load to AI-Auto Studio", variant="primary", scale=2)
                
                aia_studio_area = gr.Column(visible=False)
                with aia_studio_area:
                    gr.Markdown("### Step 1 — AI Speaker Discovery & Auto-Casting")
                    with gr.Group():
                        gr.Markdown("First, let Gemini analyze the subtitle script file to dynamically scan and identify all speaking actors, gender categories, and suggest appropriate voice personas.")
                        ai_actor_scan_btn = gr.Button("🎭 Scan Subtitles & Auto-Map Actors", variant="primary")
                    
                    # --- 👤 AI Discovered Actors Proposal Board ---
                    with gr.Group(visible=False) as ai_proposal_popup:
                        gr.Markdown("### 👤 AI Discovered Actors Proposal")
                        gr.Markdown("Gemini has scanned your script and identified the following speakers and vocal personas. You can edit their names, genders, suggested voices, or personas directly in the table below before registering.")
                        ai_proposal_table = gr.Dataframe(
                            headers=["Name", "Gender", "Suggested Voice", "Persona", "Line Indices"],
                            interactive=True,
                            label="Proposed Actor Board (Double-click cells to modify name, gender, voice, or persona)"
                        )
                        # ── Inline Voice Audition & Quick Apply ──
                        with gr.Group():
                            gr.Markdown("#### 🎙️ Audition a Voice & Apply to Selected Row")
                            gr.Markdown("Select a row in the table above, then press a voice button to hear a sample. Click **🎯 Apply Voice to Row** to inject that voice into the selected row's _Suggested Voice_ column.")
                            with gr.Row():
                                proposal_btn_aoede  = gr.Button("🔊 Aoede (F)",  variant="secondary", size="sm")
                                proposal_btn_kore   = gr.Button("🔊 Kore (F)",   variant="secondary", size="sm")
                                proposal_btn_puck   = gr.Button("🔊 Puck (M)",   variant="secondary", size="sm")
                                proposal_btn_charon = gr.Button("🔊 Charon (M)", variant="secondary", size="sm")
                                proposal_btn_fenrir = gr.Button("🔊 Fenrir (M)", variant="secondary", size="sm")
                                proposal_apply_voice_btn = gr.Button("🎯 Apply Voice to Row", variant="primary", size="sm")
                            with gr.Row():
                                proposal_audition_voice  = gr.State("Aoede")
                                proposal_selected_row    = gr.Number(value=-1, visible=False)
                                proposal_audition_player = gr.Audio(label="Voice Preview", interactive=False, visible=False, type="filepath", autoplay=True)
                            proposal_audition_status = gr.Markdown("▶ Select a row, audition a voice, then click Apply.")
                        with gr.Row():
                            register_proposed_btn = gr.Button("➕ Register Proposed Actors & Auto-Map", variant="primary")
                            close_proposal_btn = gr.Button("❌ Close Proposal Board", variant="secondary")

                    # Step 2 — Review Board placed right after Proposal so cast assignments
                    # are immediately visible after clicking "Register Proposed Actors".
                    gr.Markdown("### Step 2 — Multimodal Review & Translation Editorial Board")
                    with gr.Group():
                        gr.Markdown("#### 🎭 Quick-Cast: Select Actor to Assign")
                        actor_radio = gr.Radio(
                            label="Casted Actors (auto-refreshes from Registry)",
                            choices=[],
                            interactive=True,
                            info="Select an actor here, check lines in the table below, then click ’🎯 Assign Actor to Line’."
                        )
                        with gr.Row():
                            selected_line_txt = gr.Textbox(label="Selected SRT Line", value="None Selected", interactive=False, scale=3)
                            assign_actor_line_btn = gr.Button("🎯 Assign Actor to Line", variant="primary", scale=2)
                            undo_cast_btn = gr.Button("↩️ Undo", variant="stop", scale=1)
                    review_table = gr.Dataframe(
                        headers=["Select", "Line", "Start", "Dur", "Voice", "Character", "Myanmar Text", "As-Spoken", "Ratio", "Status", "Audio Path"],
                        datatype=["bool", "str", "number", "number", "str", "str", "str", "str", "number", "str", "str"],
                        interactive=True,
                        column_widths=[60, 65, 80, 80, 110, 110, 320, 260, 80, 95, 180],
                        label="Review & Edit Board (Check boxes under 'Select' column to batch-cast multiple lines at once!)"
                    )
                    with gr.Row():
                        re_render_btn = gr.Button("🔄 Re-synthesize Edited Lines Only", variant="secondary")
                        scan_pacing_btn = gr.Button("⏳ Scan Pacing Safety (CPS)", variant="secondary")
                        conform_auto_btn = gr.Button("✍️ CONFORM SUBTITLES TO VOICE", variant="primary")

                    with gr.Group():
                        gr.Markdown("### 🎙️ Google AI Voice Audition & Quick Cast")
                        with gr.Row():
                            btn_aoede = gr.Button("🔊 Aoede (Female)", variant="secondary", size="sm")
                            btn_kore = gr.Button("🔊 Kore (Female)", variant="secondary", size="sm")
                            btn_puck = gr.Button("🔊 Puck (Male)", variant="secondary", size="sm")
                            btn_charon = gr.Button("🔊 Charon (Male)", variant="secondary", size="sm")
                            btn_fenrir = gr.Button("🔊 Fenrir (Male)", variant="secondary", size="sm")
                        with gr.Row():
                            current_audition_voice = gr.State("Aoede")
                            aia_quick_cast_btn = gr.Button("➕ QUICK CAST NEW CHARACTER", variant="primary")
                            open_char_manager_btn = gr.Button("➕ MANAGE CUSTOM ACTORS", variant="secondary")
                            aia_audition_player = gr.Audio(label="Voice Sample Playback", interactive=False, visible=False, type="filepath", autoplay=True)
                        aia_audition_status = gr.Markdown("Select a voice button above to listen to a baseline preview sample.")
                    
                    with gr.Group(visible=False) as add_del_popup:
                        gr.Markdown("### ➕ Custom Character Management Panel")
                        new_actor_name = gr.Textbox(label="New Actor Name")
                        new_actor_gender = gr.Dropdown(label="Gender", choices=["Male", "Female"])
                        new_actor_voice = gr.Dropdown(label="Voice", choices=CINEMATIC_VOICES, value=CINEMATIC_VOICES[0], allow_custom_value=True)
                        new_actor_preset = gr.Dropdown(label="Preset", choices=PERSONA_PRESETS, value=PERSONA_PRESETS[0])
                        new_actor_custom = gr.Textbox(
                            label="Custom Prompt",
                            lines=2,
                            visible=True,
                            interactive=True,
                            placeholder="(Select 'Custom Prompt' preset above to enable)",
                            render=True
                        )
                        with gr.Row():
                            add_actor_btn = gr.Button("➕ Add Character", variant="secondary")
                            delete_actor_btn = gr.Button("🗑️ Delete Character", variant="stop")
                            close_char_manager_btn = gr.Button("❌ Close Panel", variant="primary")

                    gr.Markdown("### Step 3 — Casted Actor Registry")
                    with gr.Group():
                        character_registry_table = gr.Dataframe(
                            headers=["Name", "Gender", "Voice", "Persona", "Line Count"],
                            interactive=False,
                            label="Casted Actor Registry (Double-click cells is disabled to prevent typographical errors)"
                        )
                    
                    with gr.Column(scale=2, visible=False):
                        with gr.Group():
                            gr.Markdown("#### 🎭 Selected Actor Creative Profile")
                            cast_actor_name = gr.Textbox(label="Character Name (Read-Only)", interactive=False)
                            cast_actor_gender = gr.Dropdown(label="Gender", choices=["Male", "Female"], value="Female", interactive=True)
                            cast_voice_dropdown = gr.Dropdown(label="Cinematic Voice Assigned", choices=CINEMATIC_VOICES, value=CINEMATIC_VOICES[0], interactive=True)
                            cast_persona_preset = gr.Dropdown(
                                label="Voice Persona Preset",
                                choices=PERSONA_PRESETS,
                                value=PERSONA_PRESETS[0],
                                interactive=True
                            )
                            cast_persona_custom = gr.Textbox(label="Custom Voice Persona Prompt", lines=3, visible=False, placeholder="Enter custom prompt...", interactive=True)
                            
                            with gr.Accordion("🎙️ Cross-Engine Voice Cloning Profile", open=False):
                                gr.Markdown("Sync your physical reference WAV to AI-Mode using offline DSP pitch or online Gemini Multimodal analysis.")
                                with gr.Row():
                                    char_ref_audio = gr.File(label="WAV Reference Audio (Leave blank to auto-slice from timeline)", file_types=["audio"], file_count="single", scale=3)
                                    sync_ref_btn = gr.Button("✨ Sync Reference to AI-Mode", variant="primary", scale=2)
                            
                            apply_cast_btn = gr.Button("🎯 Apply Cast Settings to Character", variant="secondary")
                    
                    gr.Markdown("### Step 4 — Automated Pipeline Synthesis Strategy")
                    with gr.Row():
                        cast_mode_toggle = gr.Radio(["Single Character", "Multi Character (AI Scan)"], value="Multi Character (AI Scan)", label="Casting Mode Strategy")
                        aia_length_adjust = gr.Radio([
                            "Adjust Speed to Fit Original Duration", 
                            "Keep Natural AI Voice Speed (Disable Length Adjustment)",
                            "Pure Natural AI Voice (No Local Crop/Pad/Stretch)"
                        ], value="Adjust Speed to Fit Original Duration", label="Length Alignment Strategy")
                    with gr.Row():
                        ai_thinking_level = gr.Dropdown(
                            label="Dynamic AI Thinking Level",
                            choices=["minimal", "low", "medium", "high"],
                            value="medium",
                            interactive=True,
                            info="Determines reasoning depth at the API level (Medium is recommended for speech, High for creative writing/Prompter)."
                        )
                    with gr.Row():
                        run_ai_first_btn = gr.Button("🚀 RUN AI-FIRST MULTIMODAL RENDER BATCH", variant="primary")
                    with gr.Accordion("🎭 AI Vocal Emotion Prompt Tuning", open=False):
                        prosody_prompt = gr.Textbox(
                            label="Prosody System Prompt Instructions",
                            lines=4,
                            value=service.get_ai_config("gemini", scope="prosody").get("system_prompt", ""),
                            placeholder="Rules for vocal style transfer..."
                        )
                        with gr.Row():
                            save_prosody_prompt_btn = gr.Button("💾 Save Prompt", variant="secondary", size="sm")
                            reset_prosody_prompt_btn = gr.Button("🔄 Reset to Default", variant="stop", size="sm")
                    
                    # Hidden groups to preserve backward-compatibility with handlers
                    selected_line_idx = gr.Number(value=-1, visible=False)
                    with gr.Group(visible=False):
                        single_char_group = gr.Group(visible=True)
                        with single_char_group:
                            single_voice_sel = gr.Dropdown(label="Voice", choices=CINEMATIC_VOICES, value=CINEMATIC_VOICES[0])
                            single_persona_edit = gr.Textbox(label="🧠 Voice Persona", lines=1)
                            single_char_name = gr.Textbox(label="Character Name")
                        multi_char_group = gr.Group(visible=True)
                        

            with gr.Tab("🎤 Standard Render (စံနှုန်းကိုက်အသံထုတ်စနစ်)"):
                gr.Markdown("### 🎤 Standard Batch Audio Rendering\nBulk-synthesize dubbed audio using traditional High-Quality Online (Edge-TTS) or Robust Offline (Meta MMS) voice strategies.")
                with gr.Row(visible=False):
                    std_proj_list = gr.Dropdown(label="📂 Select Standard Project", choices=db_upd.get("choices", []), scale=3, allow_custom_value=True)
                    refresh_std_btn = gr.Button("🔄", scale=0, min_width=50)
                    std_del_btn = gr.Button("🗑️", scale=0, min_width=50, variant="stop")
                    load_std_btn = gr.Button("📂 Load to Standard Studio", variant="primary", scale=2)
                
                std_studio_area = gr.Column(visible=False)
                with std_studio_area:
                    with gr.Row():
                        with gr.Column(scale=1):
                            with gr.Group():
                                gr.Markdown("### Step 1 — Traditional Synthesis Strategy")
                                mode_std = gr.Radio(["Online (Edge-TTS) 🌐", "Offline (Meta MMS) 📴", "Espeak-NG 🔊"], value="Online (Edge-TTS) 🌐", label="Synthesis Engine Strategy")
                                engine_std = gr.Radio(["Standard", "Optimized"], value="Standard", label="Local Model Optimization")
                                std_mode_info = gr.Markdown("🌐 Online Strategy: High-quality Microsoft Edge-TTS voice generation.")
                            
                            with gr.Group():
                                gr.Markdown("### Step 2 — Advanced Parameters")
                                std_strip_spk_check = gr.Checkbox(label="✂️ Strip Speaker Names from subtitles", value=True)
                                std_safe_mode_check = gr.Checkbox(label="🛡️ Safe Text filtering", value=True)
                                std_librosa_check = gr.Checkbox(label="🎹 HQ Stretching (Librosa)", value=True)
                                std_no_scale_check = gr.Checkbox(label="🔕 Raw Unscaled Duration", value=False)
                                
                        with gr.Column(scale=1):
                            with gr.Group():
                                gr.Markdown("### Step 3 — Subtitle Scripts Review")
                                std_review_table = gr.Dataframe(
                                    headers=["Line", "Text", "Voice", "Pitch", "Vol", "Start", "Dur"],
                                    interactive=False,
                                    label="Subtitle Render List"
                                )
                                run_std_batch_btn = gr.Button("🚀 BULK RENDER STANDARD SPEECH", variant="primary")

            with gr.Tab("🎬 Dubbing Studio (နောက်ခံစကားပြောစတူဒီယို)"):
                gr.Markdown("### 🎬 Subtitle Assembly, Tuning & Mastering Studio\nAdjust vocal pitch and speed locally and master the final dubbed timeline package.")
                with gr.Row(visible=False):
                    db_proj_list = gr.Dropdown(label="📂 Select Project", choices=db_upd.get("choices", []), scale=4, allow_custom_value=True)
                    refresh_proj_btn = gr.Button("🔄", scale=0, min_width=50)
                    db_del_btn = gr.Button("🗑️", scale=0, min_width=50, variant="stop")
                    load_db_btn = gr.Button("🗄️ Load Project", variant="primary", scale=2)
                
                with gr.Accordion("📥 Manual Import (Legacy)", open=False):
                    with gr.Row():
                        srt_file = gr.File(label="Upload SRT", file_types=[".srt"], height=100)
                        proj_file_q = gr.File(label="Load JSON", file_types=[".json"], height=100)
                    
                    with gr.Accordion("🚀 Bulk Prosody Linker", open=False, visible=False) as bulk_prosody_area:
                        gr.Markdown("### 📂 Folder-to-Line Auto-Linker\nUpload multiple audio files (e.g. `1.wav`, `L2.mp3`). The system will match them to SRT lines automatically.")
                        with gr.Row():
                            bulk_prosody_input = gr.File(label="Select Reference Clips", file_count="multiple", file_types=["audio"])
                            bulk_prosody_btn = gr.Button("🔗 Auto-Link to Lines", variant="primary")
                        bulk_prosody_status = gr.Markdown("Ready.")
                
                studio_area = gr.Column(visible=False)
                with studio_area:
                    gr.Markdown("### Step 1 — Local Vocal Multipliers (Offline DSP)")
                    with gr.Row():
                        with gr.Column(scale=2):
                            with gr.Group():
                                line_sel = gr.Dropdown(label="Select Line Number to Edit", choices=[], scale=2, allow_custom_value=True)
                                voice_sel = gr.Dropdown(label="Voice Assigned", choices=HYBRID_VOICES, value=HYBRID_VOICES[0], scale=2, interactive=True, allow_custom_value=True)
                                text_edit = gr.Textbox(label="Subtitles Text (Myanmar) - target modification", lines=2, placeholder="Script text...", scale=2)
                                persona_edit = gr.Textbox(label="🧠 Voice Persona", lines=2, placeholder="Describe persona...", scale=1, interactive=True)
                                as_spoken_preview = gr.Textbox(label="🎙️ As-Spoken Script (Read-Only)", lines=2, placeholder="Exact performance text...", scale=2, interactive=False)
                                ref_audio_studio = gr.Audio(label="🌉 Prosody Bridge (Original Voice Ref)", type="filepath", visible=False, interactive=False)
                                dubbed_audio_studio = gr.Audio(label="🔊 AI Generated Dubbed Voice Playback", type="filepath", interactive=False)
                                open_dsp_btn = gr.Button("🔧 Open Vocal DSP Tuning Panel", variant="secondary")
                        
                        with gr.Column(scale=3, visible=False) as dsp_tuning_popup:
                            with gr.Group():
                                gr.Markdown("#### 🎹 DSP Tuning Controls")
                                vocal_pitch_slider = gr.Slider(minimum=-12, maximum=12, step=1, value=0, label="Vocal Pitch Shift (semitones)")
                                vocal_speed_slider = gr.Slider(minimum=0.5, maximum=2.0, step=0.05, value=1.0, label="Local Time-Stretching (Speed multiplier)")
                                
                                # Placeholders for old sliders to preserve backward-compatibility with handlers
                                with gr.Group(visible=False):
                                    start_sel = gr.Number(label="Start", value=0.0)
                                    dur_sel = gr.Number(label="Dur", value=1.0)
                                    pitch_sel = gr.Number(label="Pitch Legacy", value=0)
                                    vol_sel = gr.Number(label="Vol Legacy", value=1.0)
                                    minus_p_s = gr.Button("➖")
                                    plus_p_s = gr.Button("➕")
                                    minus_v_s = gr.Button("➖")
                                    plus_v_s = gr.Button("➕")
                                    mode_studio = gr.Radio(["Hybrid 🔀", "Online 🌐", "AI-Mode 🤖", "Offline 💾", "Espeak 🔊", "AI-First 🚀"], value="Hybrid 🔀", label="Synthesis Strategy")
                                    engine_studio = gr.Radio(["Standard", "Optimized"], value="Standard", label="Local Engine (Offline Only)")
                                    mode_info = gr.Markdown("🔀 Hybrid Strategy: Cloud first with Local fallback.")
                                    strip_spk_check = gr.Checkbox(label="✂️ Strip Names", value=True)
                                    safe_mode_check = gr.Checkbox(label="🛡️ Safe Text", value=True)
                                    librosa_studio = gr.Checkbox(label="🎹 HQ Stretching", value=True)
                                    no_scale_check = gr.Checkbox(label="🔕 Raw Length", value=False)
                                    preview_btn = gr.Button("👂 Preview")
                                    render_btn = gr.Button("🚀 RENDER")
                                    legacy_assignment_ui = gr.Column()
                                    ai_first_ui = gr.Column()

                                with gr.Row():
                                    apply_btn = gr.Button("✅ Update Line Text", variant="secondary", scale=1)
                                    apply_multipliers_btn = gr.Button("🔊 Apply Vocal Multiplier & Preview", variant="primary", scale=2)
                                with gr.Row():
                                    regenerate_btn = gr.Button("🔄 Regenerate Selected Voice Segment", variant="primary", scale=2)
                                with gr.Row():
                                    close_dsp_btn = gr.Button("❌ Close Tuning Panel", variant="secondary", scale=1)
                                    reset_voice_btn = gr.Button("🔄 Reset Timeline Settings", scale=1)
                                    export_srt_btn = gr.Button("📄 Export Subtitles (SRT)", scale=1)
                    
                    # Bind dsp_tuning_popup toggle clicks
                    open_dsp_btn.click(
                        lambda: gr.update(visible=True),
                        None,
                        [dsp_tuning_popup],
                        queue=False
                    )
                    close_dsp_btn.click(
                        lambda: gr.update(visible=False),
                        None,
                        [dsp_tuning_popup],
                        queue=False
                    )
                    
                    gr.Markdown("### Step 2 — Unified Dubbing Timeline Board")
                    with gr.Group():
                        srt_table = gr.Dataframe(
                            headers=["Line", "Start", "Dur", "Speed", "Pitch", "Vol", "Text", "As-Spoken", "Voice", "Scene"],
                            interactive=True,
                            label="Timeline Editor (Double-click to modify timing, text, or scene mappings directly!)"
                        )
                    
                    gr.Markdown("### Step 3 — Timeline Editorial Tools")
                    with gr.Group():
                        with gr.Row():
                            apply_all_btn = gr.Button("✨ Apply Settings to ALL")
                            conform_studio_btn = gr.Button("✍️ Conform Subtitles to Voice", variant="primary")
                            auto_alt_btn = gr.Button("🔀 Alternate Speakers", visible=False)
                            auto_spk_btn = gr.Button("👤 Auto Speaker Detect", visible=False)
                        with gr.Row():
                            save_proj_btn = gr.Button("💾 Save Project State", scale=2)
                            proj_out = gr.DownloadButton("📥 Download Timeline File", visible=False, scale=2)
                    
                    with gr.Accordion("🎬 Scene Grouper", open=False):
                        gr.Markdown("Assign a specific Scene ID to a range of consecutive lines quickly.")
                        with gr.Row():
                            grouper_start = gr.Number(label="Start Line", value=1, precision=0, scale=1)
                            grouper_end = gr.Number(label="End Line", value=5, precision=0, scale=1)
                            grouper_scene_id = gr.Textbox(label="Scene ID", placeholder="e.g. Scene_1", scale=2)
                            grouper_apply_btn = gr.Button("🎬 Group as Scene", variant="secondary", scale=1)
                        grouper_status = gr.Markdown("Ready.")
                        
                    gr.Markdown("### Step 4 — Timeline Mastering")
                    with gr.Group():
                        with gr.Accordion("Audio Settings & Backing Tracks", open=False):
                            with gr.Row():
                                format_studio = gr.Radio(["WAV", "MP3"], value="WAV", label="Export Audio Format")
                                cinematic_blend = gr.Checkbox(label="Cinematic Blend Mode (Allow natural overlapping of lines, no strict cutting-off)", value=True)
                            with gr.Row():
                                bgm_studio = gr.File(label="Background Music (BGM)", height=100)
                                bgm_vol = gr.Slider(0.0, 1.0, 0.1, label="BGM Volume")
                        with gr.Row():
                            compile_timeline_btn = gr.Button("🚀 COMPILE DUBBED MASTER MIXDOWN", variant="primary")
                        studio_audio_out = gr.Audio(label="Dubbed Master Track Playback", type="filepath")

            with gr.Tab("🎞️ Video Prompter (ဗီဒီယိုညွှန်ကြားချက်ထုတ်စနစ်)"):
                gr.Markdown("### 1. Generate Scene Video Prompts & Recaps")
                gr.Markdown("Groups your Dubbing Studio lines by `Scene ID` and automatically generates Video Generation prompts and narrative recaps based on the original audio emotions.")
                with gr.Group():
                    with gr.Row():
                        recap_lang_sel = gr.Dropdown(["Myanmar", "English", "Thai", "Chinese"], value="Myanmar", label="Recap Language")
                        gen_scene_btn = gr.Button("🎬 Generate Prompts for Scenes", variant="primary")
                        gen_recap_btn = gr.Button("🎙️ Generate Scene Recap", variant="secondary")
                    
                    with gr.Accordion("🎬 Scene Analysis System Prompts", open=False):
                        prompter_prompt = gr.Textbox(
                            label="Video Prompter System Prompt Instructions",
                            lines=4,
                            value=service.get_ai_config("gemini", scope="prompter").get("system_prompt", ""),
                            placeholder="Rules for scene analysis and video prompt/recap generation..."
                        )
                        with gr.Row():
                            save_prompter_prompt_btn = gr.Button("💾 Save Prompt", variant="secondary", size="sm")
                            reset_prompter_prompt_btn = gr.Button("🔄 Reset to Default", variant="stop", size="sm")
                
                with gr.Group():
                    recap_audio_out = gr.Audio(label="🎙️ Recap Playback (Latest Scene)", type="filepath")
                    prompter_table = gr.Dataframe(headers=["Scene", "AI Video Prompt", "AI Narrative Recap", "AI Emotion Tags"], interactive=True)
                    prompter_status = gr.Markdown("Assign Scene IDs in the Dubbing Studio or in the board below then click Generate.")
                    with gr.Row():
                        export_prompts_txt = gr.Button("💾 Export to TXT / Copy to Clipboard")
                        export_prompts_json = gr.Button("💾 Export to JSON")
                        export_package_btn = gr.Button("📦 Export Production Package", variant="primary")
                    export_package_file = gr.File(label="⬇️ Download Production Package (ZIP)", visible=False)
                
                gr.Markdown("### 2. Unified Dubbing Timeline Board")
                gr.Markdown("Double-click the 'Scene' column to assign Scene IDs to your lines directly, then click 'Save Timeline State' to persist changes.")
                with gr.Group():
                    prompter_srt_table = gr.Dataframe(
                        headers=["Scene", "Line", "Text", "Persona", "Start", "Dur", "Voice"],
                        interactive=True,
                        label="Unified Dubbing Timeline Board (Double-click to modify timing, text, or scene mappings directly!)"
                    )
                    with gr.Row():
                        prompter_save_btn = gr.Button("💾 Save Timeline State", variant="primary")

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

            with gr.Tab("🎙️ Quick TTS (အမြန်စာသားမှအသံပြောင်းစနစ်)"):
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

            with gr.Tab("⚙️ System (စနစ်ပိုင်းဆိုင်ရာဆက်တင်)"):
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
                exit_btn = gr.Button("⏹ Shutdown", variant="stop")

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
            return hist, db_text, upd, upd, upd, upd, upd, upd, upd, msg

        for btn, inp in zip([q_del_btn, p_del_btn, t_del_btn, trl_del_btn, db_del_btn, aia_del_btn, std_del_btn], 
                            [q_proj_list, p_proj_list, t_proj_list, trl_proj_list, db_proj_list, aia_proj_list, std_proj_list]):
            btn.click(global_delete_and_refresh, [inp], [global_proj_dropdown, q_proj_list, p_proj_list, t_proj_list, trl_proj_list, db_proj_list, aia_proj_list, std_proj_list, vp_proj_list, info_out])

        clear_hist_btn.click(lambda: (service.clear_db_history(), service.get_history_data()), None, [info_out, hist_table], queue=False)
        clean_db_btn.click(clean_all_and_refresh, None, [hist_table, db_projects_out, global_proj_dropdown, q_proj_list, p_proj_list, t_proj_list, trl_proj_list, db_proj_list, vp_proj_list, info_out])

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
