import asyncio
import os
import numpy as np
import tempfile
import hashlib
from typing import Optional, Tuple

# Mapping scripts to Edge-TTS voices
EDGE_VOICES = {
    "myanmar": {
        "female": "my-MM-NilarNeural",
        "male": "my-MM-ThihaNeural",
        "default": "my-MM-NilarNeural"
    },
    "latin": {
        "female": "en-US-AriaNeural",
        "male": "en-US-GuyNeural",
        "default": "en-US-AriaNeural"
    }
}

CACHE_DIR = ".edge_cache"
os.makedirs(CACHE_DIR, exist_ok=True)

async def _synthesize_async(text: str, voice: str, output_path: str, rate: str = "+0%") -> None:
    import edge_tts
    communicate = edge_tts.Communicate(text, voice, rate=rate)
    await communicate.save(output_path)

async def synthesize_edge(
    text: str, 
    script: str = "myanmar", 
    voice_type: str = "default", 
    rate: str = "+0%"
) -> Tuple[Optional[np.ndarray], int]:
    """Synthesizes text using Microsoft Edge TTS asynchronously with local caching."""
    if not text or not text.strip():
        return None, 0
        
    voice = _get_voice(script, voice_type)
    cache_path = _get_cache_path(text, voice, rate)
    
    waveform = _get_cached_waveform(cache_path)
    if waveform is not None:
        return waveform, 16000

    return await _perform_edge_synthesis(text, voice, rate, cache_path)

def _get_voice(script: str, voice_type: str) -> str:
    script_voices = EDGE_VOICES.get(script, EDGE_VOICES["myanmar"])
    return script_voices.get(voice_type.lower(), script_voices["default"])

def _get_cache_path(text: str, voice: str, rate: str) -> str:
    cache_key = hashlib.md5(f"{text}_{voice}_{rate}".encode()).hexdigest()
    return os.path.join(CACHE_DIR, f"{cache_key}.npy")

def _get_cached_waveform(cache_path: str) -> Optional[np.ndarray]:
    if os.path.exists(cache_path):
        from tts_logger import logger
        try:
            return np.load(cache_path)
        except Exception as e:
            logger.warning(f"Failed to load cache: {e}")
    return None

async def _perform_edge_synthesis(text: str, voice: str, rate: str, cache_path: str) -> Tuple[Optional[np.ndarray], int]:
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
        tmp_path = tmp.name
    
    try:
        await _synthesize_async(text, voice, tmp_path, rate=rate)
        waveform = _process_edge_output(tmp_path)
        if waveform is not None:
            np.save(cache_path, waveform)
            return waveform, 16000
        return None, 0
    except Exception as e:
        from tts_logger import logger
        logger.error(f"Edge-TTS Error: {e}")
        return None, 0
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

def _process_edge_output(tmp_path: str) -> Optional[np.ndarray]:
    try:
        from pydub import AudioSegment
        audio = AudioSegment.from_mp3(tmp_path)
        audio = audio.set_frame_rate(16000).set_channels(1)
        return np.array(audio.get_array_of_samples(), dtype=np.float32) / 32768.0
    except Exception:
        return None

if __name__ == "__main__":
    # Test
    from tts_logger import logger
    w, sr = asyncio.run(synthesize_edge("Hello world. မင်္ဂလာပါ", "myanmar"))
    if w is not None:
        logger.info(f"Success! Waveform length: {len(w)}, SR: {sr}")
