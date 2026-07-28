import os
import sys
import numpy as np
import time
from ubuntu_test.tts_utils import parse_srt, change_speed, shift_pitch, write_wav, segment_text, mix_audio
from ubuntu_test.tts_orchestrator import synthesize_segment

def final_validation_render(srt_path="sample.srt"):
    print(f"🚀 STARTING FINAL VALIDATION RENDER: {srt_path}")
    
    entries = parse_srt(srt_path)
    if not entries:
        print("❌ Failed to parse SRT")
        return

    final_sr = 16000
    # Final length based on last entry
    max_time = entries[-1]["end_sec"]
    output_buffer = np.zeros(int((max_time + 2) * final_sr), dtype=np.float32)
    
    # MIXED VOICES TEST PLAN:
    # L1: Deep Male (Lower pitch)
    # L2: Child (High pitch)
    # L3: Mature Male
    # L4: High Female
    # L5: Default
    voice_plan = {
        0: ("Deep Male", -4),
        1: ("Child", 8),
        2: ("Mature Male", -2),
        3: ("High Female", 5),
        4: ("Default", 0)
    }

    print("📋 Character Assignment Plan:")
    for i, (name, shift) in voice_plan.items():
        print(f"   - Line {i+1}: {name} (Shift {shift})")

    for i, entry in enumerate(entries):
        persona_name, shift = voice_plan.get(i, ("Default", 0))
        text = entry["text"]
        target_dur = entry["duration_sec"]
        start_sec = entry["start_sec"]
        
        print(f"   ➤ Processing L{i+1} as {persona_name}...")
        
        # 1. Synthesize
        is_pure_my = all('\u1000' <= c <= '\u109F' or c.isspace() or c.isdigit() or c in ' .!?,;:\'\"()[]{}' for c in text)
        if is_pure_my:
            w, sr = synthesize_segment(text, "myanmar")
            waveform = w
        else:
            segments = segment_text(text); waves = []
            for t_seg, script in segments:
                w, sr = synthesize_segment(t_seg, script)
                if w is not None: waves.append(w)
            waveform = np.concatenate(waves) if waves else None

        if waveform is not None:
            # 2. PRO LOGIC: Character Style FIRST
            if shift != 0:
                waveform = shift_pitch(waveform, shift)
            
            # 3. Video Timing SECOND (using our new OLA speed stretch)
            actual_dur = len(waveform) / final_sr
            speed = max(0.5, min(2.5, actual_dur / target_dur))
            waveform = change_speed(waveform, speed)
            
            # 4. Timeline Placement
            s_idx = int(start_sec * final_sr)
            e_idx = s_idx + len(waveform)
            
            if e_idx > len(output_buffer):
                output_buffer = np.concatenate([output_buffer, np.zeros(e_idx - len(output_buffer), dtype=np.float32)])
            
            output_buffer[s_idx:e_idx] += waveform

    # Final Output
    output_path = "final_studio_validation.wav"
    write_wav(output_path, output_buffer, final_sr)
    
    final_dur = len(output_buffer) / final_sr
    print(f"\n✅ RENDER COMPLETE.")
    print(f"📊 Final Duration: {final_dur:.2f}s")
    print(f"📂 Verification File: {output_path}")
    
    if abs(final_dur - 34.0) < 1.0:
        print("🎯 LOGIC VERIFIED: Duration matches expected video length.")
    else:
        print(f"⚠️ DURATION MISMATCH: {final_dur}s (Expected ~34s)")

if __name__ == "__main__":
    sys.path.append(os.getcwd())
    final_validation_render()
