import os
import sys
import numpy as np
import soundfile as sf
import sherpa_onnx

def debug_vad():
    test_wav = "/home/nanaungoo/project/myanmar_tts_autowork/test/stress_test_high_pitch_(+8).wav"
    vad_model_path = "/home/nanaungoo/project/myanmar_tts_autowork/models/sherpa-onnx/silero_vad.onnx"
    
    audio_data, sample_rate = sf.read(test_wav, dtype='float32')
    print(f"Audio file: {test_wav}")
    print(f"Sample rate: {sample_rate}")
    print(f"Audio shape: {audio_data.shape}")
    print(f"Min value: {np.min(audio_data)}")
    print(f"Max value: {np.max(audio_data)}")
    
    # Pad with 2.0 seconds of silence to flush VAD segments at the end of the audio
    silence_padding = np.zeros(int(16000 * 2.0), dtype=np.float32)
    audio_data_padded = np.concatenate([audio_data, silence_padding])
    
    for min_silence in [0.2, 0.3, 0.4, 0.5, 0.6, 0.8]:
        for min_speech in [0.05, 0.1, 0.15, 0.2, 0.25]:
            vad_config = sherpa_onnx.VadModelConfig()
            vad_config.silero_vad.model = vad_model_path
            vad_config.silero_vad.threshold = 0.5
            vad_config.silero_vad.min_silence_duration = min_silence
            vad_config.silero_vad.min_speech_duration = min_speech
            vad_config.sample_rate = 16000
            
            vad = sherpa_onnx.VoiceActivityDetector(vad_config, buffer_size_in_seconds=100)
            window_size = vad_config.silero_vad.window_size
            
            i = 0
            while i < len(audio_data_padded):
                chunk = audio_data_padded[i:i + window_size]
                if len(chunk) < window_size:
                    chunk = np.pad(chunk, (0, window_size - len(chunk)), 'constant')
                vad.accept_waveform(chunk)
                i += window_size
                
            speech_segments = []
            while not vad.empty():
                segment = vad.front
                speech_segments.append(segment)
                vad.pop()
            
            print(f"min_silence: {min_silence}s, min_speech: {min_speech}s => Detected segments: {len(speech_segments)}")
            if speech_segments:
                for idx, seg in enumerate(speech_segments):
                    print(f"  Segment {idx+1}: start {seg.start/16000.0:.2f}s, length {len(seg.samples)/16000.0:.2f}s")

if __name__ == "__main__":
    debug_vad()
