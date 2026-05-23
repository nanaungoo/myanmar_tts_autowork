import os
import time
import pandas as pd
from tts_orchestrator import synthesize_segment

# Standardized Test Sentences for Myanmar TTS
TEST_CASES = [
    {"id": "base_greeting", "text": "မင်္ဂလာပါ၊ နေကောင်းလားခင်ဗျာ။", "desc": "Basic Greeting"},
    {"id": "complex_conjunct", "text": "မြန်မာ့ယဉ်ကျေးမှု အစဉ်အလာများကို ထိန်းသိမ်းကြပါစို့။", "desc": "Complex Conjuncts & Stacking"},
    {"id": "numbers_symbols", "text": "၂၀၂၄ ခုနှစ်၊ မေလ (၁၁) ရက်နေ့တွင် စတင်ခဲ့သည်။", "desc": "Numbers and Parentheses"},
    {"id": "loan_words", "text": "ကွန်ပျူတာနှင့် အင်တာနက် နည်းပညာများ တိုးတက်လာနေသည်။", "desc": "English Loanwords (Computer/Internet)"},
    {"id": "interrogative", "text": "ဘယ်အချိန်မှာ ပြန်လာမလဲဆိုတာ ပြောပြပေးနိုင်မလား?", "desc": "Question Forms"}
]

def run_benchmark():
    print("\n📊 Myanmar TTS — Accuracy Benchmarking Suite")
    print("="*50)
    
    results = []
    output_dir = "benchmark_results"
    os.makedirs(output_dir, exist_ok=True)
    
    engines = ["offline", "online", "espeak"]
    
    for case in TEST_CASES:
        print(f"\n📝 Testing: {case['desc']}")
        for engine in engines:
            try:
                t0 = time.time()
                waveform, sr = synthesize_segment(case['text'], "myanmar", mode=engine)
                duration = time.time() - t0
                
                if waveform is not None:
                    out_path = os.path.join(output_dir, f"{case['id']}_{engine}.wav")
                    from tts_utils import write_wav
                    write_wav(out_path, waveform, sr)
                    
                    results.append({
                        "Test Case": case['desc'],
                        "Engine": engine,
                        "Status": "✅ Success",
                        "Latency (s)": round(duration, 2),
                        "Audio Path": out_path
                    })
                    print(f"  - {engine:8}: Success ({duration:.2f}s)")
                else:
                    results.append({"Test Case": case['desc'], "Engine": engine, "Status": "❌ Failed", "Latency (s)": 0, "Audio Path": "-"})
                    print(f"  - {engine:8}: Failed")
            except Exception as e:
                print(f"  - {engine:8}: Error: {e}")

    # Generate Report
    df = pd.DataFrame(results)
    report_path = "accuracy_report.csv"
    df.to_csv(report_path, index=False)
    
    print("\n" + "="*50)
    print(f"✅ Benchmarking Complete! Report saved to: {report_path}")
    print(f"📁 Audio files stored in: {output_dir}/")
    print("="*50)

if __name__ == "__main__":
    run_benchmark()
