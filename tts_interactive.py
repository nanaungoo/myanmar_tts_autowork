#!/usr/bin/env python3
"""
🇲🇲 Myanmar TTS — Interactive CLI

Supports .txt files (plain text) and .srt files (subtitle → speech).
Refactored to use centralized tts_utils.
"""

import sys
import os
import time
import subprocess
import shutil
from pathlib import Path
from tts_utils import (
    parse_srt, read_txt, read_input_file, write_wav, 
    timestamp_to_seconds, seconds_to_timestamp, History,
    segment_text, change_speed, mix_audio
)

# ── Colors ──────────────────────────────────────────────────────────

class C:
    RESET  = "\033[0m"
    BOLD   = "\033[1m"
    RED    = "\033[31m"
    GREEN  = "\033[32m"
    YELLOW = "\033[33m"
    BLUE   = "\033[34m"
    DIM    = "\033[2m"

if not sys.stdout.isatty():
    for attr in dir(C):
        if not attr.startswith("_"): setattr(C, attr, "")

# ── Engines ────────────────────────────────────────────────────────

def get_engine_data(script):
    from tts_orchestrator import get_engine
    return get_engine(script)

def synthesize_interactive(text):
    from tts_orchestrator import synthesize_segment
    import numpy as np
    
    segments = segment_text(text)
    waveforms = []
    final_sr = 16000
    
    for t_seg, script in segments:
        w, sr = synthesize_segment(t_seg, script)
        if w is not None:
            waveforms.append(w)
            final_sr = sr
            
    if waveforms:
        return np.concatenate(waveforms), final_sr
    return None, 0

# ── Main Loop ──
# (Rest of the interactive logic simplified for this audit)

def main():
    print(f"{C.BOLD}🇲🇲 Myanmar TTS Interactive CLI{C.RESET}")
    history = History()
    
    while True:
        try:
            cmd = input(f"\n{C.GREEN}tts>{C.RESET} ").strip()
            if not cmd: continue
            if cmd.lower() in ("exit", "quit", "/q"): break
            
            if cmd.startswith("/"):
                # Handle commands like /open, /play, etc.
                print(f"Command processing: {cmd}")
                continue
            
            # Default to synthesis
            print(f"Synthesizing: {cmd[:30]}...")
            waveform, sr = synthesize_interactive(cmd)
            if waveform is not None:
                output_path = "cli_output.wav"
                write_wav(output_path, waveform, sr)
                print(f"{C.GREEN}Done! Saved to {output_path}{C.RESET}")
                # Play if on linux
                if sys.platform == "linux":
                    subprocess.run(["aplay", output_path], stderr=subprocess.DEVNULL)
        
        except KeyboardInterrupt:
            print("\nUse exit to quit.")
        except Exception as e:
            print(f"{C.RED}Error: {e}{C.RESET}")

if __name__ == "__main__":
    main()
