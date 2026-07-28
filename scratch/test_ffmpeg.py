import subprocess
import os
import soundfile as sf
import numpy as np

def test_ffmpeg():
    input_path = "/home/nanaungoo/project/myanmar_tts_autowork/test/stress_test_high_pitch_(+8).wav"
    output_path = "/home/nanaungoo/project/myanmar_tts_autowork/test/temp_16k_test.wav"
    
    cmd = [
        "ffmpeg", "-y", "-i", input_path,
        "-ar", "16000", "-ac", "1",
        "-acodec", "pcm_s16le",
        output_path
    ]
    
    print(f"Running command: {' '.join(cmd)}")
    try:
        subprocess.run(cmd, check=True)
        print("✅ ffmpeg completed successfully!")
    except Exception as e:
        print(f"❌ ffmpeg failed: {e}")
        return
        
    if os.path.exists(output_path):
        audio, sr = sf.read(output_path)
        print(f"Converted file: {output_path}")
        print(f"Shape: {audio.shape}, SR: {sr}")
        print(f"Min: {np.min(audio)}, Max: {np.max(audio)}")
        os.remove(output_path)
    else:
        print("❌ Converted file does not exist!")

if __name__ == "__main__":
    test_ffmpeg()
