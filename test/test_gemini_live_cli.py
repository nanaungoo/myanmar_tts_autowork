
import asyncio
import time
import os
import json
import logging
from tts_gemini_live import synthesize_gemini_live
from tts_logger import logger

# Set logging to show timing
logging.basicConfig(level=logging.INFO)

async def run_benchmark():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("❌ Please set GEMINI_API_KEY environment variable.")
        return

    test_text = "လွန်ခဲ့သော နှစ်ပေါင်း ၅၆၀ သန်းခန့်က ကမ္ဘာမြေသည် အလွန်ထူးခြားသော နေရာတစ်ခု ဖြစ်ခဲ့သည်။"
    # Try to find a reference clip from the tts_output
    ref_audio = None
    if os.path.exists("tts_output"):
        clips = [os.path.join("tts_output", f) for f in os.listdir("tts_output") if f.endswith(".wav")]
        if clips:
            ref_audio = clips[0]
            print(f"📂 Using reference audio: {ref_audio}")

    print("\n🚀 STARTING GEMINI LIVE BOTTLENECK TEST...")
    start_time = time.time()
    
    # We will wrap the synthesize call with more granular timing inside tts_gemini_live
    # But for now, let's just time the total call
    print(f"📝 Text: {test_text[:50]}...")
    
    s_time = time.time()
    waveform, sr = await synthesize_gemini_live(
        text=test_text,
        api_key=api_key,
        model_name="gemini-3.1-flash-live-preview",
        reference_audio_path=ref_audio
    )
    e_time = time.time()
    
    total_duration = e_time - s_time
    
    if waveform is not None:
        audio_dur = len(waveform) / sr
        print(f"\n✅ SUCCESS!")
        print(f"⏱️ Total Response Time: {total_duration:.2f} seconds")
        print(f"🎵 Generated Audio Duration: {audio_dur:.2f} seconds")
        print(f"⚡ Speed Factor: {audio_dur / total_duration:.2f}x (Higher is better)")
        
        if total_duration > audio_dur:
            print("⚠️ BOTTLENECK DETECTED: AI response is slower than real-time speech.")
        else:
            print("✨ PERFORMANCE GOOD: AI is faster than real-time.")
    else:
        print("\n❌ FAILED to synthesize.")

if __name__ == "__main__":
    asyncio.run(run_benchmark())
