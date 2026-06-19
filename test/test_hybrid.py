from tts_orchestrator import run_orchestrator
import os
import time

def test_hybrid():
    test_text = "Hello. This is a test. မင်္ဂလာပါ၊ စမ်းသပ်ချက် ဖြစ်ပါသည်။"
    output = "hybrid_test_output.wav"
    
    print("--- Starting Hybrid TTS Test ---")
    t0 = time.time()
    
    # run_orchestrator uses 'hybrid' mode by default now
    run_orchestrator(test_text, output)
    
    t1 = time.time()
    
    if os.path.exists(output):
        print(f"\n✅ Success! Generated: {output}")
        print(f"Total time: {t1 - t0:.2f}s")
    else:
        print("\n❌ Failed to generate audio.")

if __name__ == "__main__":
    test_hybrid()
