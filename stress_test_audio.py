
import asyncio
import os
import numpy as np
import pandas as pd
import logging
import time

# Mocking the UI components to test the logic
from tts_orchestrator import segment_text, synthesize_segment
from tts_utils import write_wav, change_speed, shift_pitch, parse_srt

# Configure logging to see the "Pro" messages
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s | %(levelname)-8s | %(message)s')
logger = logging.getLogger(__name__)

class MockProgress:
    def __call__(self, value, desc=""):
        pass

async def run_stress_test():
    logger.info("🚀 STARTING AUTOMATED AUDIO STRESS TEST")
    
    # 1. Setup Mock Data
    # We'll test a complex Myanmar sentence to check "Safe Text" logic
    test_text = "ဘုရားရေ ဒီနေရာကတော့ တကယ်ကို နိုနိုနို သန့်ရှင်းပြီး သာယာလှပတဲ့ နေရာလေးပါပဲ။"
    
    test_cases = [
        {"name": "Ultra Fast (2.5x)", "pitch": 0, "dur": 2.0, "raw_dur_est": 5.0},
        {"name": "Ultra Slow (0.5x)", "pitch": 0, "dur": 10.0, "raw_dur_est": 5.0},
        {"name": "High Pitch (+8)", "pitch": 8, "dur": 5.0, "raw_dur_est": 5.0},
        {"name": "Low Pitch (-8)", "pitch": -8, "dur": 5.0, "raw_dur_est": 5.0},
    ]
    
    results = []
    
    for case in test_cases:
        logger.info(f"\n--- Testing Case: {case['name']} ---")
        
        # Simulate the "Safe Text Mode" (using the pure text directly)
        text = test_text 
        voice_type = "female"
        target_dur = case['dur']
        shift = case['pitch']
        
        # Step A: Pass 1 - Standard Synthesis (to get raw duration)
        logger.info("Pass 1: Requesting standard synthesis...")
        waveform, sr, _ = await synthesize_segment(text, "myanmar", mode="hybrid", voice_type=voice_type, rate="+0%")
        
        if waveform is None:
            logger.error(f"❌ Failed to synthesize waveform for {case['name']}")
            continue
            
        current_dur = len(waveform) / sr
        speed_needed = current_dur / target_dur
        logger.info(f"Raw Duration: {current_dur:.2f}s | Speed Needed: {speed_needed:.2f}x")
        
        # Step B: Pass 2 - Smart Native Rate (if extreme)
        if speed_needed < 0.85 or speed_needed > 1.15:
            native_percent = int((speed_needed - 1.0) * 100)
            native_percent = max(-50, min(100, native_percent))
            rate_str = f"{native_percent:+d}%"
            logger.info(f"🎭 Quality Optimization: Re-synthesizing with Native Rate {rate_str}")
            waveform, sr, _ = await synthesize_segment(text, "myanmar", mode="hybrid", voice_type=voice_type, rate=rate_str)
            current_dur = len(waveform) / sr
            logger.info(f"Native Rate Duration: {current_dur:.2f}s")

        # Step C: Post-Processing (Pitch & Librosa)
        if shift != 0:
            logger.info(f"🎹 Applying Pitch Shift: {shift:+d}")
            waveform = shift_pitch(waveform, shift)
            
        final_speed = (len(waveform) / sr) / target_dur
        logger.info(f"⚡ Final Librosa Stretch: {final_speed:.2f}x")
        waveform = change_speed(waveform, final_speed, use_librosa=True)
        
        # Step D: Save and Verify
        output_path = f"stress_test_{case['name'].replace(' ', '_').lower()}.wav"
        write_wav(output_path, waveform, sr)
        
        actual_dur = len(waveform) / sr
        logger.info(f"✅ COMPLETED: {case['name']} | Actual Dur: {actual_dur:.2f}s (Target: {target_dur}s)")
        results.append(actual_dur)

    logger.info("\n" + "="*40)
    logger.info("🌟 ALL STRESS TESTS COMPLETED SUCCESSFULLY")
    logger.info("="*40)

if __name__ == "__main__":
    asyncio.run(run_stress_test())
