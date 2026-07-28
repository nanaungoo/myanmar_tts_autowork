import os
import sys

# Ensure project root is in path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tts_transcriber import SherpaOnnxTranscriber

def test_models():
    models = [
        ("Whisper-Tiny", "csukuangfj/sherpa-onnx-whisper-tiny.en"),
        ("Nemotron (Streaming)", "csukuangfj/sherpa-onnx-nemotron-speech-streaming-en-0.6b-int8-2026-01-14"),
        ("SenseVoice (Multilingual)", "csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17")
    ]
    
    test_wav = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "test", "stress_test_high_pitch_(+8).wav"
    )
    
    if not os.path.exists(test_wav):
        print(f"❌ Test wav file not found at: {test_wav}")
        sys.exit(1)
        
    print(f"🎵 Using test wav: {test_wav}")
    
    all_success = True
    for name, model_id in models:
        print(f"\n🚀 Initializing SherpaOnnxTranscriber with {name} model ({model_id})...")
        try:
            transcriber = SherpaOnnxTranscriber(model_name=model_id)
            print(f"⏳ Running transcription...")
            segments = transcriber.transcribe(test_wav, language="en", gap_threshold=0.8, max_words=15)
            print(f"✅ Success: Transcribed {len(segments)} segments.")
            for i, seg in enumerate(segments):
                print(f"  [{i+1}] {seg['start_sec']:.2f}s - {seg['end_sec']:.2f}s: {seg['text']}")
        except Exception as e:
            print(f"❌ ERROR: Failed to transcribe with {name}: {e}")
            import traceback
            traceback.print_exc()
            all_success = False
            
    if not all_success:
        print("\n❌ FAILED: Some models encountered errors during transcription.")
        sys.exit(1)
        
    print("\n✅ SUCCESS: All models initialized and ran successfully without errors!")

if __name__ == "__main__":
    test_models()
