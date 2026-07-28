import os
import sys
import numpy as np
import soundfile as sf
import sherpa_onnx

def debug():
    test_wav = "/home/nanaungoo/project/myanmar_tts_autowork/Project/input/stress_test_low_pitch_(-8).wav"
    
    print(f"🔊 Loading genuine WAV from {test_wav}...")
    
    # 2. Read wav
    try:
        from pydub import AudioSegment
        audio = AudioSegment.from_file(test_wav)
        audio = audio.set_frame_rate(16000).set_channels(1)
        samples = np.array(audio.get_array_of_samples(), dtype=np.float32) / 32768.0
        print(f"✅ Loaded audio: shape={samples.shape}, sample_rate=16000")
        print(f"  Min value: {np.min(samples)}, Max value: {np.max(samples)}")
    except Exception as e:
        print(f"❌ Failed to load audio: {e}")
        return

    # 3. Test Offline SenseVoice model
    print("\n--- Testing SenseVoice (Offline) ---")
    model_dir = "/home/nanaungoo/project/myanmar_tts_autowork/models/sherpa-onnx/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17"
    model_path = os.path.join(model_dir, "model.int8.onnx")
    tokens_path = os.path.join(model_dir, "tokens.txt")
    
    try:
        recognizer = sherpa_onnx.OfflineRecognizer.from_sense_voice(
            model=model_path,
            tokens=tokens_path,
            num_threads=2,
            use_itn=True
        )
        print("✅ SenseVoice Recognizer initialized.")
        
        # Test 1: Transcribe the whole audio directly
        stream = recognizer.create_stream()
        stream.accept_waveform(16000, samples)
        recognizer.decode_stream(stream)
        print(f"🔍 Transcription (Whole Audio): '{stream.result.text.strip()}'")
        
        # Test 2: Run VAD and transcribe segment
        vad_config = sherpa_onnx.VadModelConfig()
        vad_config.silero_vad.model = "/home/nanaungoo/project/myanmar_tts_autowork/models/sherpa-onnx/silero_vad.onnx"
        vad_config.silero_vad.threshold = 0.5
        vad_config.silero_vad.min_silence_duration = 0.8
        vad_config.silero_vad.min_speech_duration = 0.1
        vad_config.sample_rate = 16000
        vad = sherpa_onnx.VoiceActivityDetector(vad_config, 100)
        
        # Feed chunks
        window_size = vad_config.silero_vad.window_size
        audio_padded = np.concatenate([samples, np.zeros(16000 * 2, dtype=np.float32)])
        i = 0
        while i < len(audio_padded):
            chunk = audio_padded[i:i+window_size]
            if len(chunk) < window_size:
                chunk = np.pad(chunk, (0, window_size-len(chunk)), 'constant')
            vad.accept_waveform(chunk)
            i += window_size
            
        while not vad.empty():
            seg = vad.front
            print(f"🎙️ VAD Segment: start={seg.start/16000.0:.2f}s, len={len(seg.samples)/16000.0:.2f}s")
            # Try segment samples as list vs numpy array
            print(f"  Type of seg.samples: {type(seg.samples)}")
            
            s1 = recognizer.create_stream()
            s1.accept_waveform(16000, seg.samples)
            recognizer.decode_stream(s1)
            print(f"    Transcribed (as list): '{s1.result.text.strip()}'")
            
            s2 = recognizer.create_stream()
            s2.accept_waveform(16000, np.array(seg.samples, dtype=np.float32))
            recognizer.decode_stream(s2)
            print(f"    Transcribed (as np.array): '{s2.result.text.strip()}'")
            
            vad.pop()
            
    except Exception as e:
        print(f"❌ SenseVoice test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug()
