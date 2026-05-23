import subprocess
import tempfile
import os
from typing import Optional, Tuple
import numpy as np
from scipy.io import wavfile

def synthesize_espeak(text: str, script: str = "myanmar") -> Tuple[Optional[np.ndarray], int]:
    """
    Synthesizes text using espeak-ng.
    Language code for Myanmar is 'my'.
    """
    # Mapping scripts to espeak voice codes
    # 'my' for Burmese, 'en-us' for English
    lang = "my" if script == "myanmar" else "en-us"
    
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp_path = tmp.name
    
    try:
        # Command: espeak-ng -v <lang> -w <output> "<text>"
        # Note: espeak-ng must be installed on the system
        subprocess.run(["espeak-ng", "-v", lang, "-w", tmp_path, text], check=True, capture_output=True)
        
        # Read the generated WAV file
        sr, audio = wavfile.read(tmp_path)
        
        # Convert to mono if stereo
        if len(audio.shape) > 1:
            audio = np.mean(audio, axis=1)
            
        # Convert to float32 normalization (-1.0 to 1.0)
        if audio.dtype == np.int16:
            waveform = audio.astype(np.float32) / 32768.0
        elif audio.dtype == np.int32:
            waveform = audio.astype(np.float32) / 2147483648.0
        else:
            waveform = audio.astype(np.float32)
            
        return waveform, sr
    except FileNotFoundError:
        print("Error: espeak-ng binary not found. Please install it (sudo apt install espeak-ng / pkg install espeak-ng).")
        return None, 0
    except Exception as e:
        print(f"Espeak-ng Error: {e}")
        return None, 0
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except:
                pass

if __name__ == "__main__":
    # Quick test
    w, sr = synthesize_espeak("Hello. မင်္ဂလာပါ", "myanmar")
    if w is not None:
        print(f"Success! Waveform length: {len(w)}, SR: {sr}")
