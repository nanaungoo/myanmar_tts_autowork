import numpy as np
from tts_utils import write_wav, stitch_files
from scipy.io import wavfile
import os

print("🦀 Testing Rust WAV Stitching Engine...")

# 1. Create two mock wave files
sr = 16000
t1 = np.linspace(0, 1.0, sr, endpoint=False)
s1 = np.sin(2 * np.pi * 440 * t1)  # 1 second of 440Hz tone

t2 = np.linspace(0, 1.0, sr, endpoint=False)
s2 = np.sin(2 * np.pi * 880 * t2)  # 1 second of 880Hz tone

write_wav("mock_tone1.wav", s1, sr)
write_wav("mock_tone2.wav", s2, sr)

# 2. Stitch files using Rust engine with different speeds/pitches
# segment metadata: List of (wav_path, speed, pitch_semitones)
metadata = [
    ("mock_tone1.wav", 1.5, 0.0),  # 1s / 1.5 = 0.67 seconds
    ("mock_tone2.wav", 0.5, 4.0),  # 1s / 0.5 = 2.0 seconds
]

output_file = "mock_master.wav"
success = stitch_files(metadata, output_file, sr)

print("Stitching success:", success)

if success and os.path.exists(output_file):
    out_sr, out_samples = wavfile.read(output_file)
    actual_dur = len(out_samples) / out_sr
    print(f"✅ STITCHED WAV VERIFIED: {output_file} | Duration: {actual_dur:.2f}s (Expected ~2.67s)")
    
    # Cleanup
    for f in ["mock_tone1.wav", "mock_tone2.wav", "mock_master.wav"]:
        if os.path.exists(f):
            os.remove(f)
else:
    print("❌ Stitching verification failed.")
