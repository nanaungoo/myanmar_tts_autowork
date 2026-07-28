import os
import sys

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tts_transcriber import VoskTranscriber
from download_models import download_all as download_tts_models

def main():
    print("🚀 Starting download of all remaining required models...")
    
    # 1. Download TTS models (MMS engines)
    print("\n--- 1. Downloading TTS models ---")
    download_tts_models()
    
    # 2. Download Vosk models (ASR engines)
    print("\n--- 2. Downloading Vosk ASR models ---")
    vosk_transcriber = VoskTranscriber()
    for lang in ["en", "cn", "fr"]:
        print(f"Checking Vosk model for: {lang}...")
        path = vosk_transcriber.download_model(lang)
        print(f"✅ Vosk model for {lang} is ready at: {path}")
        
    print("\n--- All required models downloaded successfully! ---")

if __name__ == "__main__":
    main()
