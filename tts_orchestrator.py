import os
import argparse
import sys
import asyncio
import collections
import gc
from typing import Optional, Tuple, List, Any

import numpy as np

from tts_utils import write_wav, read_input_file, segment_text, is_online
from tts_logger import logger

# Global cache for loaded models (LRU Cache with strict limits)
MAX_MODELS_IN_RAM = 2
model_cache = collections.OrderedDict()

# Map scripts to language codes for MMS-TTS
SCRIPT_TO_LANG = {
    'myanmar': 'facebook/mms-tts-mya',
    'latin': 'facebook/mms-tts-eng',
    'thai': 'facebook/mms-tts-tha',
    'vietnamese': 'facebook/mms-tts-vie',
    'korean': 'facebook/mms-tts-kor',
    'chinese': 'BricksDisplay/vits-cmn',
}

def get_engine(script: str) -> Optional[Tuple[Any, Any, str]]:
    """Loads and caches models, enforcing strict memory limits."""
    if script not in SCRIPT_TO_LANG:
        return None
    
    if script in model_cache:
        model_cache.move_to_end(script)
        return model_cache[script]
        
    from tts_mms import load_model
    model_name = SCRIPT_TO_LANG[script]
    logger.info(f"Loading model for {script}: {model_name}")
    
    _enforce_memory_policy()

    try:
        model_cache[script] = load_model(model_name)
        return model_cache[script]
    except Exception as e:
        logger.error(f"Error loading model {model_name}: {e}")
        return None

def _enforce_memory_policy() -> None:
    """Evicts oldest model if cache is full to save RAM."""
    if len(model_cache) >= MAX_MODELS_IN_RAM:
        oldest_script, oldest_model = model_cache.popitem(last=False)
        logger.info(f"🧹 Freeing RAM: Unloading '{oldest_script}' model")
        del oldest_model
        
        gc.collect()
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except:
            pass

# Global Semaphore for Online Synthesis (VTR Logic: Avoid IP blocking)
online_semaphore = asyncio.Semaphore(1) 

async def synthesize_segment(
    text: str, 
    script: str, 
    mode: str = "hybrid", 
    voice_type: str = "online", 
    voice: str = "Nilar",
    rate: str = "+0%", 
    reference_audio: Optional[str] = None,
    ai_config: Optional[dict] = None,
    rate_limiter: Optional[Any] = None,
    persona: str = ""
) -> Tuple[Optional[np.ndarray], int, str]:
    """Orchestrates synthesis based on the selected strategy."""
    mode_base = mode.lower().split()[0]
    
    # Strip Emojis from voice name for API compatibility
    import re
    voice = re.sub(r'[^\w\s]', '', voice).strip()
    
    # 1. AI-Mode / Cinematic Mode: Pure Gemini Performance
    if mode_base in ["cinematic", "ai-mode"]:
        return await _synthesize_via_gemini(text, script, reference_audio, ai_config, voice, rate_limiter, persona)
    
    # 2. Espeak Mode: Pure CPU Low-Resource
    if mode_base == "espeak":
        w, sr = await _synthesize_via_espeak(text, script)
        return w, sr, text
    
    # 3. Hybrid / Online: Attempt Cloud first
    if mode_base in ["hybrid", "online"]:
        cinematic_names = ["puff", "puck", "charis", "charon", "kore", "fenris", "fenrir", "aoide", "aoede"]
        is_cinematic = any(v in voice.lower() for v in cinematic_names)
        if mode_base == "hybrid" and (persona or is_cinematic):
             w, sr, s_text = await _synthesize_via_gemini(text, script, reference_audio, ai_config, voice, rate_limiter, persona)
             if w is not None: return w, sr, s_text

        waveform, sr = await _synthesize_via_edge(text, script, mode_base, voice_type, rate)
        if waveform is not None:
            return waveform, sr, text
        
        if mode_base == "online":
            return None, 0, ""

    waveform, sr = await _synthesize_via_mms(text, script)
    return waveform, sr, text

async def _synthesize_via_espeak(text: str, script: str) -> Tuple[Optional[np.ndarray], int]:
    from tts_espeak import synthesize_espeak
    logger.info(f"Synthesizing {script} (ESPEAK): {text[:30]}...")
    return await asyncio.to_thread(synthesize_espeak, text, script)

async def _synthesize_via_gemini(text: str, script: str, reference_audio: Optional[str], ai_config: Optional[dict] = None, voice: str = "Kore", rate_limiter: Optional[Any] = None, persona: str = "") -> Tuple[Optional[np.ndarray], int, str]:
    from tts_gemini import synthesize_gemini
    logger.info(f"🎬 CINEMATIC MODE: Using Gemini for {script} (Text: {text[:30]}...)")
    async with online_semaphore:
        return await synthesize_gemini(text, script=script, voice=voice, reference_audio_path=reference_audio, ai_config=ai_config, rate_limiter=rate_limiter, persona=persona)

async def _synthesize_via_edge(text: str, script: str, mode: str, voice_type: str, rate: str) -> Tuple[Optional[np.ndarray], int]:
    online_check = is_online()
    if mode != "online" and not online_check:
        return None, 0
        
    from tts_edge import synthesize_edge
    max_retries = 3
    async with online_semaphore:
        for attempt in range(max_retries):
            try:
                waveform, sr = await synthesize_edge(text, script, voice_type=voice_type, rate=rate)
                if waveform is not None:
                    await asyncio.sleep(0.2) 
                    return waveform, sr
            except Exception as e:
                logger.warning(f"⚠️ Edge-TTS Exception on attempt {attempt+1}: {e}")
            
            if attempt < max_retries - 1:
                wait_secs = 2 ** attempt 
                await asyncio.sleep(wait_secs)
    return None, 0

async def _synthesize_via_mms(text: str, script: str) -> Tuple[Optional[np.ndarray], int]:
    engine_data = get_engine(script)
    if not engine_data:
        logger.error(f"No engine configured for {script}, skipping.")
        return None, 0
        
    from tts_mms import synthesize
    logger.warning(f"🤖 OFFLINE MODE: Using robotic MMS-TTS for {script}")
    model, tokenizer, device = engine_data
    
    if script == 'chinese':
        text = _preprocess_chinese(text)
            
    return await asyncio.to_thread(synthesize, model, tokenizer, device, text)

def _preprocess_chinese(text: str) -> str:
    try:
        from pypinyin import lazy_pinyin, Style
        return ''.join(lazy_pinyin(text, style=Style.TONE, tone_sandhi=True))
    except ImportError:
        logger.warning("pypinyin not installed, using raw text for Chinese.")
        return text

def concatenate_waves(waveforms: List[np.ndarray], sample_rate: int, output_path: str) -> None:
    """Joins a list of numpy arrays into one WAV file."""
    if not waveforms: return
    combined = np.concatenate(waveforms)
    write_wav(output_path, combined, sample_rate)
    logger.info(f"Saved merged audio to {output_path}")

async def run_orchestrator(text: str, output_path: str = "multilingual_output.wav", mode: str = "hybrid") -> None:
    segments = segment_text(text)
    waveforms: List[np.ndarray] = []
    final_sr = 16000
    
    for text_seg, script in segments:
        waveform, sr = await synthesize_segment(text_seg, script, mode=mode)
        if waveform is not None:
            waveforms.append(waveform)
            # Add 0.3s of silence between segments
            silence = np.zeros(int(sr * 0.3), dtype=np.float32)
            waveforms.append(silence)
            final_sr = sr
            
    if waveforms:
        waveforms.pop() # Remove trailing silence
        concatenate_waves(waveforms, final_sr, output_path)
    else:
        logger.warning("No audio generated.")

def main():
    parser = argparse.ArgumentParser(description="Multi-lingual TTS Orchestrator")
    parser.add_argument("input", nargs="?", help="Input text or file path")
    parser.add_argument("-o", "--output", default="multilingual_output.wav", help="Output WAV file")
    parser.add_argument("--text", help="Direct text input")
    args = parser.parse_args()

    input_text = ""
    if args.text:
        input_text = args.text
    elif args.input:
        if os.path.exists(args.input):
            entries = read_input_file(args.input)
            input_text = " ".join([e['text'] for e in entries])
        else:
            input_text = args.input
    
    if not input_text:
        input_text = "Hello world. မင်္ဂလာပါ. สวัสดี. 안녕하세요"
        logger.info(f"No input provided, running demo: {input_text}")

    asyncio.run(run_orchestrator(input_text, args.output))

if __name__ == "__main__":
    main()
