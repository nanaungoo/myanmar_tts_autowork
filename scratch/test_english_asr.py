import os
import sys
import asyncio
import numpy as np

# Ensure project root is in path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tts_orchestrator import synthesize_segment
from tts_utils import write_wav
from tts_transcriber import SherpaOnnxTranscriber

async def test_english():
    text = "this is a test of the offline transcription system with sherpa onnx"
    test_wav = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "scratch", "temp_english_test.wav"
    )
    
    print("🔊 Synthesizing English test audio using Edge-TTS...")
    # Use 'latin' for English Edge-TTS
    waveform, sr, _ = await synthesize_segment(text, "latin", mode="online")
    
    if waveform is None:
        print("❌ Synthesis failed!")
        return
        
    write_wav(test_wav, waveform, sr)
    print(f"✅ Saved test WAV to {test_wav}")
    
    models = [
        ("Nemotron (Streaming)", "csukuangfj/sherpa-onnx-nemotron-speech-streaming-en-0.6b-int8-2026-01-14"),
        ("SenseVoice (Multilingual)", "csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17")
    ]
    
    for name, model_id in models:
        print(f"\n🚀 Transcribing English audio with {name}...")
        try:
            transcriber = SherpaOnnxTranscriber(model_name=model_id)
            segments = transcriber.transcribe(test_wav, language="en", gap_threshold=0.8, max_words=15)
            print(f"✨ Found {len(segments)} transcribed segments:")
            for i, seg in enumerate(segments):
                print(f"  [{i+1}] {seg['start_sec']:.2f}s - {seg['end_sec']:.2f}s: {seg['text']}")
        except Exception as e:
            print(f"❌ Error during transcription with {name}: {e}")
            import traceback
            traceback.print_exc()

    # Cleanup temp file
    if os.path.exists(test_wav):
        os.remove(test_wav)
        print("\n🧹 Cleaned up temporary test WAV.")

if __name__ == "__main__":
    asyncio.run(test_english())
