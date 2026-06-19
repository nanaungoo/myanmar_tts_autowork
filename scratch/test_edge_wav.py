import os
import sys
import asyncio
import numpy as np
import soundfile as sf
import sherpa_onnx

# Ensure project root is in path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tts_orchestrator import synthesize_segment
from tts_utils import write_wav
from tts_transcriber import SherpaOnnxTranscriber

async def main():
    text = "this is a test of the offline transcription system with sherpa onnx"
    test_wav = "scratch/temp_test_edge.wav"
    
    print("🔊 Synthesizing English test audio using Edge-TTS...")
    waveform, sr, _ = await synthesize_segment(text, "latin", mode="online")
    
    if waveform is None:
        print("❌ Synthesis failed!")
        return
        
    write_wav(test_wav, waveform, sr)
    print(f"✅ Saved test WAV to {test_wav}")
    
    # Read WAV and print stats
    data, sample_rate = sf.read(test_wav, dtype='float32')
    print(f"🎵 Audio stats: shape={data.shape}, sr={sample_rate}, min={np.min(data)}, max={np.max(data)}")
    
    # Run SherpaOnnxTranscriber
    print("\n🚀 Running transcriber with SenseVoice...")
    transcriber = SherpaOnnxTranscriber(model_name="csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17")
    segments = transcriber.transcribe(test_wav, language="en")
    print(f"✨ Transcribed {len(segments)} segments:")
    for i, seg in enumerate(segments):
        print(f"  [{i+1}] {seg['start_sec']:.2f}s - {seg['end_sec']:.2f}s: {seg['text']}")

if __name__ == "__main__":
    asyncio.run(main())
