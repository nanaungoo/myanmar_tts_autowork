#!/usr/bin/env python3
"""
🤖 automate_agent_bridge.py — E2E Headless CLI & REST API Automation Bridge
Designed for zero-human execution by advanced AI agents (Open Claw, browser runners, custom triggers).

Usage:
  # Run a complete E2E translation, synthesis, and timeline mastering headlessly
  python3 automate_agent_bridge.py --action e2e \
                                    --project_name "AutomatedFilm" \
                                    --source_audio "/path/to/original.wav" \
                                    --srt "/path/to/subtitles.srt" \
                                    --api_key "YOUR_GEMINI_KEY"

  # Or compile a master timeline with custom multipliers
  python3 automate_agent_bridge.py --action compile \
                                    --project_id 1 \
                                    --bgm "/path/to/bgm.mp3" \
                                    --bgm_vol 0.25
"""

import os
import sys
import json
import asyncio
import argparse
from typing import Optional, List, Dict, Any

from tts_logger import logger
from tts_db import DatabaseManager
from tts_utils import parse_srt, write_wav, write_srt
from tts_translator import auto_translate_srt

class HeadlessStudioAutomation:
    def __init__(self, db_path: Optional[str] = None):
        self.db = DatabaseManager(db_path=db_path)
        self.output_base = "tts_output"
        os.makedirs(self.output_base, exist_ok=True)

    def create_automated_project(self, name: str, source_audio: str) -> int:
        """Create project in SQLite and register source audio."""
        pid = self.db.create_project(name, source_file=source_audio)
        logger.info(f"🤖 Automated Project created. ID: #{pid} | Name: '{name}'")
        return pid

    async def execute_translation(self, project_id: int, srt_path: str, api_key: str, model_name: str = "gemini-3.1-flash-lite") -> List[dict]:
        """Load SRT, perform AI contextual translation, and save initial state to database."""
        logger.info(f"⏳ Translating SRT timeline headlessly via model {model_name}...")
        
        # Load and parse SRT
        entries = parse_srt(srt_path)
        if not entries:
            raise ValueError(f"SRT file empty or unparseable: {srt_path}")

        # Construct lines configuration
        lines_data = []
        for i, entry in enumerate(entries):
            lines_data.append({
                "line_index": i,
                "start_sec": entry["start_sec"],
                "duration_sec": entry["duration_sec"],
                "text": entry["text"],
                "source_text": entry["text"],
                "voice": "Kore",
                "pitch": 0,
                "volume": 1.0,
                "speed": 1.0,
                "ref_audio": "",
                "scene_id": f"Scene_{i // 5 + 1}",
                "persona": "Neutral & Professional",
                "as_spoken_text": ""
            })

        # Persist standard text setup
        self.db.save_project_state(project_id, lines_data)

        # Build prompt context recapitulation
        combined_text = "\n".join([f"L{i+1}: {e['text']}" for i, e in enumerate(entries)])
        
        # Call translator engine
        logger.info("📡 Dispatching AI contextual translation instructions...")
        # Mock/Fall back to direct translation calls securely
        os.environ["GEMINI_API_KEY"] = api_key
        
        translated_entries = await auto_translate_srt(
            srt_path=srt_path,
            api_key=api_key,
            model_name=model_name,
            target_lang="Myanmar",
            context_recap="Automated film narration recap."
        )

        # Merge translations back into SQLite
        project_state = self.db.load_project(project_id)
        lines = project_state["lines"]
        for idx, tr_entry in enumerate(translated_entries):
            if idx < len(lines):
                lines[idx]["text"] = tr_entry["text"]

        self.db.save_project_state(project_id, lines)
        logger.info(f"✅ Contextual AI translation completed and persistent in SQLite DB.")
        return lines

    async def execute_ai_first_synthesis(
        self,
        project_id: int,
        source_audio_path: str,
        api_key: str,
        model_name: str = "gemini-3.1-flash-live-preview",
        disable_stretch: bool = False,
        pure_natural: bool = False
    ) -> List[dict]:
        """Run full multimodal Live WebSockets batch synthesis headlessly."""
        logger.info(f"⏳ Initializing Headless AI-First WebSockets synthesis batch...")
        
        project_state = self.db.load_project(project_id)
        if not project_state:
            raise ValueError(f"Project workspace #{project_id} not found in database.")

        lines = project_state["lines"]
        srt_entries = [{"line_index": l["line_index"], "start_sec": l["start_sec"], "duration_sec": l["duration_sec"], "text": l["text"]} for l in lines]

        # Target directory setup
        proj_out_dir = os.path.join(self.output_base, f"ai_first_{project_id}")
        os.makedirs(proj_out_dir, exist_ok=True)

        from tts_ai_first import run_ai_first_batch
        
        # Run standard batch process
        dubbed_audio, srt_path, review_data = await run_ai_first_batch(
            source_audio_path=source_audio_path,
            srt_entries=srt_entries,
            character_registry={},
            output_dir=proj_out_dir,
            api_key=api_key,
            model_name=model_name,
            target_lang="Myanmar",
            single_voice="Kore",
            single_persona="Neutral & Professional",
            is_single_character=True,
            thinking_level="minimal",
            disable_stretch=disable_stretch,
            pure_natural=pure_natural
        )

        # Re-align SQLite rows state with new generated parameters
        db_lines = []
        for r in review_data:
            idx = r["line_index"]
            orig_line = lines[idx]
            db_lines.append({
                "text": r["myanmar_text"],
                "voice": r["voice"],
                "pitch": orig_line.get("pitch", 0),
                "volume": orig_line.get("volume", 1.0),
                "speed": r["stretch_ratio"],
                "start_sec": r["start_sec"],
                "duration_sec": r["duration_sec"],
                "ref_audio": r["audio_path"],
                "scene_id": orig_line.get("scene_id", ""),
                "persona": orig_line.get("persona", ""),
                "source_text": r["source_text"],
                "as_spoken_text": r["as_spoken_text"]
            })

        self.db.save_project_state(project_id, db_lines)
        logger.info(f"✅ Headless Multimodal batch finished successfully. Dubs persistent on disk.")
        return db_lines

    def compile_timeline_master(
        self,
        project_id: int,
        bgm_path: Optional[str] = None,
        bgm_volume: float = 0.2,
        cinematic_blend: bool = True
    ) -> str:
        """Assembles individual generated audio clips with vocal multipliers and blending into final master WAV."""
        logger.info(f"⏳ Running high-fidelity master compiler on Project #{project_id}...")
        
        project_state = self.db.load_project(project_id)
        if not project_state:
            raise ValueError(f"Project workspace #{project_id} not found in database.")

        lines = project_state["lines"]
        
        # Audio rendering components
        import numpy as np
        from tts_utils import change_speed, shift_pitch, mix_audio
        import scipy.io.wavfile as wavfile
        
        master_sr = 16000
        # Determine total duration of the master track
        total_duration = max([l["start_sec"] + l["duration_sec"] for l in lines]) if lines else 10.0
        master_buffer = np.zeros(int(total_duration * master_sr), dtype=np.float32)

        for i, l in enumerate(lines):
            seg_path = l.get("ref_audio")
            # If segment isn't rendered, fallback candidate check
            if not seg_path or not os.path.exists(seg_path):
                seg_path = os.path.join(self.output_base, f"ai_first_{project_id}", "segments", f"seg_{i:04d}.wav")

            if not os.path.exists(seg_path):
                logger.warning(f"⚠️ Clip missing for Line {i+1}, skipping in compile.")
                continue

            try:
                # Read original native clip
                sr, clip = wavfile.read(seg_path)
                if clip.dtype == np.int16:
                    clip_np = clip.astype(np.float32) / 32768.0
                else:
                    clip_np = clip.astype(np.float32)

                # 1. Apply Vocal Pitch DSP multiplier at native sampling rate
                pitch_val = l.get("pitch", 0)
                if pitch_val != 0:
                    clip_np = shift_pitch(clip_np, sr, semitones=pitch_val)

                # 2. Apply speed multipliers
                speed_val = l.get("speed", 1.0)
                if abs(speed_val - 1.0) >= 0.02:
                    clip_np = change_speed(clip_np, speed=speed_val, use_librosa=True)

                # 3. Resample to 16kHz master track rate
                if sr != master_sr:
                    from scipy.signal import resample
                    new_len = int(len(clip_np) * master_sr / sr)
                    clip_np = resample(clip_np, new_len)

                # 4. Apply Volume adjustments
                vol_val = l.get("volume", 1.0)
                clip_np *= vol_val

                # 5. Overlap blend insertion
                start_sample = int(l["start_sec"] * master_sr)
                end_sample = start_sample + len(clip_np)
                
                # Boundary safe check
                if end_sample > len(master_buffer):
                    # Grow master buffer dynamically
                    padded = np.zeros(end_sample, dtype=np.float32)
                    padded[:len(master_buffer)] = master_buffer
                    master_buffer = padded

                if cinematic_blend:
                    # Fade edges slightly to prevent clicking during overlap overlaps
                    fade_len = min(1000, len(clip_np) // 4)
                    if fade_len > 0:
                        fade_in = np.linspace(0.0, 1.0, fade_len)
                        fade_out = np.linspace(1.0, 0.0, fade_len)
                        clip_np[:fade_len] *= fade_in
                        clip_np[-fade_len:] *= fade_out
                    
                    master_buffer[start_sample:end_sample] += clip_np
                else:
                    master_buffer[start_sample:end_sample] = clip_np

            except Exception as e:
                logger.error(f"❌ Failed to process Line {i+1} during mixdown compile: {e}")

        # Mix backing track BGM if present
        compiled_output_path = os.path.join(self.output_base, f"automated_master_{project_id}.wav")
        
        # Write primary voice master track
        write_wav(compiled_output_path, master_buffer, master_sr)
        logger.info(f"🎙️ Voices compilation finished: {compiled_output_path}")

        if bgm_path and os.path.exists(bgm_path):
            mixed_output_path = os.path.join(self.output_base, f"automated_master_with_bgm_{project_id}.wav")
            mix_audio(compiled_output_path, bgm_path, mixed_output_path, bgm_volume=bgm_volume)
            logger.info(f"🎵 Combined with background backing track. Final mixdown: {mixed_output_path}")
            return mixed_output_path

        return compiled_output_path

async def run_headless_e2e(name: str, audio: str, srt: str, api_key: str):
    auto = HeadlessStudioAutomation()
    
    # 1. Project Initialization
    pid = auto.create_automated_project(name, audio)
    
    # 2. Contextual translation
    await auto.execute_translation(pid, srt, api_key)
    
    # 3. WebSocket synthesis
    await auto.execute_ai_first_synthesis(pid, audio, api_key)
    
    # 4. Master Timeline mixdown compilation
    final_output = auto.compile_timeline_master(pid)
    
    print("\n" + "="*60)
    print(f"🎉 Headless E2E Automation completed successfully!")
    print(f"   Project ID:  #{pid}")
    print(f"   Output WAV:  {final_output}")
    print("="*60 + "\n")

def main():
    parser = argparse.ArgumentParser(description="🤖 Myanmar TTS Headless AI-Agent Automation Bridge")
    parser.add_argument("--action", choices=["e2e", "translate", "synthesis", "compile"], required=True, help="Workflow segment to automate.")
    parser.add_argument("--project_name", default="AutomatedStudioRun", help="Target project workspace name.")
    parser.add_argument("--project_id", type=int, help="Database project index ID (if action is compile or synthesis).")
    parser.add_argument("--source_audio", help="Path to original English WAV media.")
    parser.add_argument("--srt", help="Path to source subtitles timeline (.srt).")
    parser.add_argument("--api_key", help="Google Gemini API key credential.")
    parser.add_argument("--bgm", help="Path to background music WAV/MP3 track.")
    parser.add_argument("--bgm_vol", type=float, default=0.2, help="Background music volume modifier.")
    
    args = parser.parse_args()
    
    # Fetch API Key securely
    api_key = args.api_key or os.environ.get("GEMINI_API_KEY")
    if args.action in ["e2e", "translate", "synthesis"] and not api_key:
        print("❌ GEMINI_API_KEY must be provided via --api_key or environment variable.")
        sys.exit(1)

    if args.action == "e2e":
        if not args.source_audio or not args.srt:
            print("❌ E2E workflow requires --source_audio and --srt paths.")
            sys.exit(1)
        asyncio.run(run_headless_e2e(args.project_name, args.source_audio, args.srt, api_key))
        
    elif args.action == "translate":
        if not args.srt:
            print("❌ Translation requires --srt path.")
            sys.exit(1)
        auto = HeadlessStudioAutomation()
        pid = auto.create_automated_project(args.project_name, args.source_audio or "")
        asyncio.run(auto.execute_translation(pid, args.srt, api_key))
        print(f"✅ Finished translation. Database Project ID is #{pid}")
        
    elif args.action == "synthesis":
        if not args.project_id or not args.source_audio:
            print("❌ Headless Synthesis requires --project_id and original --source_audio path.")
            sys.exit(1)
        auto = HeadlessStudioAutomation()
        asyncio.run(auto.execute_ai_first_synthesis(args.project_id, args.source_audio, api_key))
        
    elif args.action == "compile":
        if not args.project_id:
            print("❌ Timeline compilation requires valid --project_id.")
            sys.exit(1)
        auto = HeadlessStudioAutomation()
        final_wav = auto.compile_timeline_master(args.project_id, bgm_path=args.bgm, bgm_volume=args.bgm_vol)
        print(f"✅ Masters Compilation completed: {final_wav}")

if __name__ == "__main__":
    main()
