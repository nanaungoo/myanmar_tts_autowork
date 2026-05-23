import os
import json
import base64
import asyncio
import numpy as np
from typing import Optional, Tuple, Any

from tts_logger import logger

# Try importing official Google GenAI SDK
try:
    from google import genai
    from google.genai import types
    GENAI_SDK_AVAILABLE = True
except ImportError:
    GENAI_SDK_AVAILABLE = False
    logger.warning("⚠️ google-genai SDK not available. Gemini Synthesis requires it.")

async def synthesize_gemini(
    text: str, 
    script: str = "myanmar", 
    voice: str = "Kore", 
    style: str = "cinematic", 
    reference_audio_path: Optional[str] = None,
    ai_config: Optional[dict] = None,
    rate_limiter: Optional[Any] = None,
    persona: str = ""
) -> Tuple[Optional[np.ndarray], int, str]:
    """
    Synthesize speech using Gemini (Online) via the official Python GenAI SDK.
    Supports high-fidelity synthesis and 'Prosody Bridge' (Style Transfer).
    """
    if not GENAI_SDK_AVAILABLE:
        logger.error("❌ google-genai SDK not available. Skipping Gemini synthesis.")
        return None, 0, ""

    api_key = (ai_config or {}).get("api_key") or os.environ.get("GEMINI_API_KEY")
    if not api_key:
        logger.error("❌ GEMINI_API_KEY not found. Skipping Gemini synthesis.")
        return None, 0, ""

    model_id = (ai_config or {}).get("model") or "gemini-3.1-flash-tts-preview"
    
    # 🧠 Smart Switcher: 'tts-preview' models are TEXT-ONLY and cannot handle Prosody Bridge (audio input).
    if reference_audio_path and "tts-preview" in model_id:
        logger.info(f"🔄 Auto-switching to 'gemini-3.1-flash-live-preview' for Prosody Bridge (Style Transfer)")
        model_id = "gemini-3.1-flash-live-preview"

    # --- Apply Rate Limiting ---
    if rate_limiter:
        estimated_tokens = len(text) * 2 # Rough estimate for speech synthesis tokens
        status, msg = await rate_limiter.check_and_wait(estimated_tokens=estimated_tokens, model=model_id)
        if not status:
            logger.error(f"🛑 Rate Limiter Blocked Synthesis: {msg}")
            return None, 0, ""

    # Map friendly/emoji voice names to official Gemini prebuilt voices (Aoede, Kore, Puck, Charon, Fenrir)
    gemini_voice = "Kore" # Default fallback
    voice_lower = voice.lower()
    if "aoede" in voice_lower or "aoide" in voice_lower: gemini_voice = "Aoede"
    elif "kore" in voice_lower: gemini_voice = "Kore"
    elif "puck" in voice_lower or "puff" in voice_lower: gemini_voice = "Puck"
    elif "charon" in voice_lower or "charis" in voice_lower: gemini_voice = "Charon"
    elif "fenrir" in voice_lower or "fenris" in voice_lower: gemini_voice = "Fenrir"
    elif "thiha" in voice_lower: gemini_voice = "Aoede"
    elif "nilar" in voice_lower: gemini_voice = "Kore"
    elif "male" in voice_lower: gemini_voice = "Aoede"

    # 📡 Protocol Switcher: Use WebSockets for Live models, REST/Python SDK for others.
    if "live" in model_id:
        from tts_gemini_live import synthesize_gemini_live
        logger.info(f"📡 Using WebSocket Protocol for {model_id} with voice: {gemini_voice}")
        
        return await synthesize_gemini_live(
            text=text, 
            api_key=api_key, 
            model_name=model_id, 
            voice=gemini_voice, 
            reference_audio_path=reference_audio_path,
            system_prompt=(ai_config or {}).get("system_prompt"),
            persona=persona
        )

    # 🐍 Official Google GenAI Python SDK for standard synthesis:
    try:
        client = genai.Client(api_key=api_key)
        
        contents = []
        if reference_audio_path and os.path.exists(reference_audio_path):
            logger.info(f"🌉 Prosody Bridge: Using '{os.path.basename(reference_audio_path)}' as style reference.")
            with open(reference_audio_path, "rb") as f:
                ref_bytes = f.read()
            ext = os.path.splitext(reference_audio_path)[1].lower()
            mime_map = {".wav": "audio/wav", ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".aac": "audio/aac", ".ogg": "audio/ogg", ".flac": "audio/flac"}
            mime_type = mime_map.get(ext, "audio/wav")
            
            contents.append(types.Part.from_bytes(data=ref_bytes, mime_type=mime_type))
            instruction = f"Analyze the emotional delivery, pacing, and tone of the attached audio. Synthesize the following Myanmar text while mimicking that exact prosody style."
            if persona: instruction += f" Adopt the following voice persona: {persona}."
            contents.append(f"{instruction}\n\nText: {text}")
        else:
            style_prefix = _get_style_prefix(style)
            if persona: style_prefix += f" (Persona: {persona})"
            contents.append(f"{style_prefix}\nText: {text}")
            
        logger.info(f"📡 Standard SDK Synthesis via {model_id} with voice {gemini_voice}")
        
        # Call generate_content in standard threadpool to preserve async safety
        response = await asyncio.to_thread(
            client.models.generate_content,
            model=model_id,
            contents=contents,
            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(
                            voice_name=gemini_voice
                        )
                    )
                )
            )
        )
        
        audio_np = None
        sr = 24000
        spoken_text = text
        
        if response.candidates and response.candidates[0].content.parts:
            parts = response.candidates[0].content.parts
            for part in parts:
                if part.inline_data:
                    audio_bytes = part.inline_data.data
                    audio_int16 = np.frombuffer(audio_bytes, dtype=np.int16)
                    audio_np = audio_int16.astype(np.float32) / 32768.0
                if part.text:
                    spoken_text = part.text
                    
            if audio_np is not None:
                return audio_np, sr, spoken_text
                
        logger.error(f"Gemini SDK returned no audio data for: {text[:20]}...")
        return None, 0, ""
        
    except Exception as e:
        logger.error(f"Gemini SDK Synthesis Exception: {e}")
        return None, 0, ""

def _get_style_prefix(style: str) -> str:
    prompts = {
        "cinematic": "Say the following in a warm, cinematic, and slightly emotional narrator tone.",
        "whisper": "Say the following in a soft, mysterious whisper.",
        "excited": "Say the following with high energy and excitement.",
        "professional": "Say the following in a clear, professional, and authoritative tone.",
        "reflective": "Say the following in a slow, thoughtful, and reflective pace."
    }
    return prompts.get(style, "Say the following naturally.")
