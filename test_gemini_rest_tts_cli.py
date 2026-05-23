
import asyncio
import time
import os
import json
import logging
from tts_gemini import synthesize_gemini
from tts_logger import logger

# Set logging to show timing
logging.basicConfig(level=logging.INFO)

async def run_benchmark():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("❌ Please set GEMINI_API_KEY environment variable.")
        return

    test_text = "လွန်ခဲ့သော နှစ်ပေါင်း ၅၆၀ သန်းခန့်က ကမ္ဘာမြေသည် အလွန်ထူးခြားသော နေရာတစ်ခု ဖြစ်ခဲ့သည်။"
    
    print("\n🚀 STARTING GEMINI REST (3.1-TTS-PREVIEW) BENCHMARK...")
    
    s_time = time.time()
    waveform, sr = await synthesize_gemini(
        text=test_text,
        script="myanmar",
        ai_config={"api_key": api_key, "model": "gemini-3.1-flash-tts-preview"}
    )
    e_time = time.time()
    
    total_duration = e_time - s_time
    
    if waveform is not None:
        audio_dur = len(waveform) / sr
        print(f"\n✅ SUCCESS!")
        print(f"⏱️ Total Response Time: {total_duration:.2f} seconds")
        print(f"🎵 Generated Audio Duration: {audio_dur:.2f} seconds")
        print(f"⚡ Speed Factor: {audio_dur / total_duration:.2f}x (Higher is better)")
    else:
        print("\n❌ FAILED to synthesize.")

if __name__ == "__main__":
    asyncio.run(run_benchmark())
