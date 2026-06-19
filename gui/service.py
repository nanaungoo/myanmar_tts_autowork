import os
import time
import json
import logging
import numpy as np
import pandas as pd
import gradio as gr
from typing import Tuple, List, Dict, Any, Optional

from tts_orchestrator import segment_text, get_engine, synthesize_segment
from tts_utils import write_wav, read_input_file, History, change_speed, mix_audio, parse_srt, convert_to_mp3, shift_pitch, is_online, OUTPUT_DIR
from tts_diagnostic import run_diagnostic
from tts_translator import auto_translate_srt
from tts_logger import logger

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
        whisper_model=None, vosk_model=None, sherpa_model=None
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
        
        if engine == "whisper":
            selected_model = whisper_model
        elif engine == "vosk":
            selected_model = vosk_model
        elif engine == "sherpa-onnx":
            selected_model = sherpa_model
        else:
            selected_model = None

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

