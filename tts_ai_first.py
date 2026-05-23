"""
tts_ai_first.py — AI-First Single-Pass Multimodal Dubbing Engine (Phase 9)

Architecture:
  Original Audio Segment + Duration Budget
      ↓
  Gemini Live SDK Session (AUDIO) + Parallel Translation Call (TEXT)
      ↓
  Myanmar Audio + As-Spoken Myanmar Text (concurrently)
      ↓
  Local Post-Processing: HQ Stretch + Safe Text + Strip Names
      ↓
  Duration-Aligned Audio + Clean Myanmar Subtitle Text
"""

import os
import time
import asyncio
import base64
import numpy as np
from typing import Optional, Tuple, List, Dict, Any

from tts_logger import logger
from tts_utils import change_speed, clean_srt_text

# ── SDK Import ──────────────────────────────────────────────────────────────
try:
    from google import genai
    GENAI_SDK_AVAILABLE = True
except ImportError:
    GENAI_SDK_AVAILABLE = False
    logger.warning("⚠️ google-genai SDK not available. AI-First Mode requires it.")

# ── Available Gemini Live Voices ─────────────────────────────────────────────
GEMINI_VOICES: List[Dict[str, str]] = [
    {"name": "Kore",    "gender": "Female", "feel": "Warm, clear, professional"},
    {"name": "Aoede",   "gender": "Female", "feel": "Expressive, storytelling"},
    {"name": "Leda",    "gender": "Female", "feel": "Soft, elegant"},
    {"name": "Zephyr",  "gender": "Female", "feel": "Light, gentle, youthful"},
    {"name": "Nova",    "gender": "Female", "feel": "Bright, energetic"},
    {"name": "Vega",    "gender": "Female", "feel": "Strong, clear"},
    {"name": "Capella", "gender": "Female", "feel": "Rich, theatrical"},
    {"name": "Lyra",    "gender": "Female", "feel": "Melodic, warm"},
    {"name": "Puck",    "gender": "Male",   "feel": "Playful, energetic young male"},
    {"name": "Charon",  "gender": "Male",   "feel": "Deep, serious, authoritative"},
    {"name": "Fenrir",  "gender": "Male",   "feel": "Strong, assertive, dramatic"},
    {"name": "Orus",    "gender": "Male",   "feel": "Bold, confident"},
    {"name": "Orion",   "gender": "Male",   "feel": "Clear, neutral narrator"},
    {"name": "Orbit",   "gender": "Male",   "feel": "Warm, friendly"},
    {"name": "Dipper",  "gender": "Male",   "feel": "Calm, steady"},
    {"name": "Pegasus", "gender": "Male",   "feel": "Epic, cinematic"},
]

GEMINI_VOICE_NAMES = [v["name"] for v in GEMINI_VOICES]
MALE_VOICES   = [v["name"] for v in GEMINI_VOICES if v["gender"] == "Male"]
FEMALE_VOICES = [v["name"] for v in GEMINI_VOICES if v["gender"] == "Female"]

# ── Status Flags ─────────────────────────────────────────────────────────────
STATUS_READY     = "✅ Ready"
STATUS_STRETCHED = "⚠️ Stretched"
STATUS_CLIPPED   = "🔴 Clipped"
STATUS_FAILED    = "❌ Failed"

MAX_STRETCH_RATIO = 1.25


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 1: Prompt Builder
# ─────────────────────────────────────────────────────────────────────────────

def build_ai_first_prompt(
    duration_sec: float,
    target_lang: str = "Myanmar",
    persona: str = "",
    character_name: str = ""
) -> str:
    """
    Duration-constrained translation + synthesis system prompt.
    Myanmar speech averages ~4 syllables/sec — we compute a hard syllable cap.
    """
    max_syllables = int(duration_sec * 4)
    timing = (
        f"CRITICAL TIMING CONSTRAINT: The original speaker spoke for exactly "
        f"{duration_sec:.2f} seconds. "
        f"Your {target_lang} output must be spoken naturally in {duration_sec:.2f} seconds. "
        f"Use at most {max_syllables} syllables. "
        f"Use the shortest natural expression. "
        f"Do NOT add extra commentary or filler words. One sentence only."
    )
    persona_part   = f"Adopt this voice persona: {persona}. " if persona else ""
    character_part = f"You are voicing the character '{character_name}'. " if character_name else ""

    return (
        f"You are a professional {target_lang} dubbing artist and translator. "
        f"Listen to the provided audio carefully. "
        f"Translate ONLY the spoken words into natural, colloquial {target_lang}. "
        f"{timing} {persona_part}{character_part}"
        f"Synthesize the translated {target_lang} speech."
    )


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 2: Local Post-Processing
# ─────────────────────────────────────────────────────────────────────────────

def post_process_line(
    audio_np: np.ndarray,
    sample_rate: int,
    spoken_text: str,
    target_duration_sec: float,
    max_stretch: float = MAX_STRETCH_RATIO,
    disable_stretch: bool = False,
    pure_natural: bool = False
) -> Tuple[np.ndarray, str, float, str]:
    """
    Local alignment layer after AI synthesis:
    1. HQ Stretch (Librosa/OLA) to lock audio to the exact SRT slot.
    2. Safe Text + Strip Names on the returned subtitle text.
    Returns: (aligned_audio_np, clean_text, stretch_ratio, status_flag)
    """
    if pure_natural:
        clean_text = clean_srt_text(spoken_text) if spoken_text else ""
        return audio_np, clean_text, 1.0, STATUS_READY

    if disable_stretch:
        # Keep original natural AI voice speed by padding or cropping instead of time-stretching
        target_len = int(target_duration_sec * sample_rate) if sample_rate > 0 else len(audio_np)
        actual_len = len(audio_np)
        if actual_len > target_len:
            aligned = audio_np[:target_len]
        else:
            aligned = np.pad(audio_np, (0, target_len - actual_len), mode="constant") if target_len > actual_len else audio_np
        
        clean_text = clean_srt_text(spoken_text) if spoken_text else ""
        return aligned, clean_text, 1.0, STATUS_READY

    actual_dur = len(audio_np) / sample_rate if sample_rate > 0 else target_duration_sec
    if actual_dur <= 0 or target_duration_sec <= 0:
        return audio_np, clean_srt_text(spoken_text), 1.0, STATUS_READY

    ratio = actual_dur / target_duration_sec  # >1 = too long, speed up

    if abs(ratio - 1.0) < 0.02:
        status = STATUS_READY
    elif ratio <= max_stretch:
        status = STATUS_STRETCHED
    else:
        status = STATUS_CLIPPED

    capped = max(1.0 / max_stretch, min(max_stretch, ratio))
    aligned = change_speed(audio_np, speed=capped, use_librosa=True) if abs(capped - 1.0) >= 0.02 else audio_np
    clean_text = clean_srt_text(spoken_text) if spoken_text else ""
    return aligned, clean_text, capped, status


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 3: Internal Helpers
# ─────────────────────────────────────────────────────────────────────────────

async def _run_live_audio_session(
    client: Any,
    model_name: str,
    config: dict,
    audio_data: bytes,
    target_lang: str,
    duration_sec: float,
    start_time: float
) -> Tuple[Optional[np.ndarray], int]:
    """Runs the Gemini Live session (AUDIO only) and returns assembled audio array."""
    try:
        async with client.aio.live.connect(model=model_name, config=config) as session:
            logger.info(f"⏱️ SDK connected in {time.time()-start_time:.2f}s")
            await session.send_client_content(
                turns=[{"role": "user", "parts": [
                    {"inline_data": {"mime_type": "audio/pcm;rate=16000", "data": audio_data}},
                    {"text": f"Dub this audio into {target_lang}. Budget: {duration_sec:.2f}s."}
                ]}],
                turn_complete=True
            )
            chunks: List[bytes] = []
            first = None
            async for resp in session.receive():
                if resp.server_content:
                    mt = resp.server_content.model_turn
                    if mt:
                        for part in mt.parts:
                            if part.inline_data:
                                if first is None:
                                    first = time.time() - start_time
                                    logger.info(f"⏱️ First audio chunk in {first:.2f}s")
                                chunks.append(part.inline_data.data)
                    if resp.server_content.turn_complete:
                        logger.info(f"✅ Turn complete | chunks={len(chunks)}")
                        break
        if not chunks:
            return None, 0
        arr = np.frombuffer(b"".join(chunks), dtype=np.int16).astype(np.float32) / 32768.0
        return arr, 24000
    except Exception as e:
        import traceback
        logger.error(f"❌ Live session error: {repr(e)}\n{traceback.format_exc()}")
        return None, 0

async def transcribe_as_spoken_segment(api_key: str, audio_path: str) -> str:
    """Uses official google-genai SDK to transcribe synthesized Burmese audio exactly as spoken."""
    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        
        audio_file = await asyncio.to_thread(
            client.files.upload,
            file=audio_path
        )
        
        response = await asyncio.to_thread(
            client.models.generate_content,
            model="gemini-3.1-flash-lite",
            contents=[
                audio_file,
                "Transcribe this Burmese audio exactly as spoken. Do not translate, do not summarize, do not correct spelling or grammar, and output only the transcription."
            ]
        )
        
        await asyncio.to_thread(client.files.delete, name=audio_file.name)
        
        return response.text.strip() if response.text else ""
    except Exception as e:
        logger.error(f"❌ Failed to transcribe as-spoken audio: {e}")
        return ""


def build_ai_first_synthesis_prompt(
    translated_text: str,
    duration_sec: float,
    target_lang: str = "Myanmar",
    persona: str = "",
    character_name: str = "",
    custom_system_prompt: Optional[str] = None
) -> str:
    """
    Builds the synthesis system prompt using the exact pre-translated text,
    directing Gemini Live to focus strictly on tone/timing matching rather than text translation.
    """
    if custom_system_prompt and custom_system_prompt.strip():
        base_prompt = custom_system_prompt
        base_prompt = base_prompt.replace("{translated_text}", translated_text)
        base_prompt = base_prompt.replace("{duration_sec}", f"{duration_sec:.2f}")
        base_prompt = base_prompt.replace("{target_lang}", target_lang)
        base_prompt = base_prompt.replace("{persona}", persona)
        base_prompt = base_prompt.replace("{character_name}", character_name)
        
        if "{duration_sec}" not in custom_system_prompt:
            max_syllables = int(duration_sec * 4)
            timing = (
                f"\nCRITICAL TIMING CONSTRAINT: The original speaker spoke for exactly "
                f"{duration_sec:.2f} seconds. "
                f"Your output must be spoken naturally in {duration_sec:.2f} seconds. "
                f"Use at most {max_syllables} syllables."
            )
            base_prompt += timing
        return base_prompt

    max_syllables = int(duration_sec * 4)
    timing = (
        f"CRITICAL TIMING CONSTRAINT: The original speaker spoke for exactly "
        f"{duration_sec:.2f} seconds. "
        f"Your {target_lang} output must be spoken naturally in {duration_sec:.2f} seconds. "
        f"Use at most {max_syllables} syllables. "
        f"Use the shortest natural expression. "
        f"Do NOT add extra commentary or filler words."
    )
    persona_part   = f"Adopt this voice persona: {persona}. " if persona else ""
    character_part = f"You are voicing the character '{character_name}'. " if character_name else ""
    
    text_part = (
        f"Your task is to speak this EXACT {target_lang} text: '{translated_text}'. "
        if translated_text else
        f"Translate the spoken words in the audio to natural {target_lang} and speak them. "
    )

    return (
        f"You are a professional {target_lang} dubbing artist. "
        f"{text_part}"
        f"Listen to the provided original audio context carefully to mimic its emotion, pace, and pitch. "
        f"{timing} {persona_part}{character_part}"
        f"Synthesize the speech now."
    )


async def _get_translation_text(
    api_key: str,
    audio_path: str,
    duration_sec: float,
    target_lang: str,
    model_name: str
) -> str:
    """Parallel call to get the translated subtitle text using standard 3.1-flash-lite REST endpoint."""
    try:
        # Map Live model names to their REST generateContent equivalents
        rest_model = model_name
        if "live-preview" in model_name:
            rest_model = "gemini-3.1-flash-lite"

        client_t = genai.Client(api_key=api_key)
        
        with open(audio_path, "rb") as f:
            wav_bytes = f.read()
            
        encoded = base64.b64encode(wav_bytes).decode("utf-8")
        prompt   = (
            f"Listen to this audio. Translate it into natural {target_lang}. "
            f"Keep the translation concise — budget is {duration_sec:.2f} seconds of speech. "
            f"Reply with ONLY the {target_lang} translation, nothing else."
        )
        resp = await asyncio.to_thread(
            client_t.models.generate_content,
            model=rest_model,
            contents=[
                {"inline_data": {"mime_type": "audio/wav", "data": encoded}},
                prompt
            ]
        )
        return resp.text.strip() if resp.text else ""
    except Exception as e:
        logger.warning(f"⚠️ Translation text call failed: {e}")
        return ""


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 4: Core Segment Synthesizer
# ─────────────────────────────────────────────────────────────────────────────

async def synthesize_ai_first_segment(
    audio_segment_path: str,
    duration_sec: float,
    target_lang: str = "Myanmar",
    api_key: str = "",
    model_name: str = "gemini-3.1-flash-live-preview",
    voice: str = "Kore",
    persona: str = "",
    character_name: str = "",
    thinking_level: str = "minimal",
    rate_limiter: Optional[Any] = None,
    custom_system_prompt: Optional[str] = None,
    override_text: Optional[str] = None
) -> Tuple[Optional[np.ndarray], int, str]:
    """
    Single-pass AI dub for one SRT line segment using a robust sequential flow:
    1. First, standard translation is performed via gemini-3.1-flash-lite (generate_content) or bypassed via override_text.
    2. Then, the exact translated text is fed to the Live Session to synthesize audio with perfect prosody.
    Returns: (audio_np, sample_rate, as_spoken_myanmar_text)
    """
    if not GENAI_SDK_AVAILABLE:
        logger.error("❌ google-genai SDK not available.")
        return None, 0, ""
    if not os.path.exists(audio_segment_path):
        logger.error(f"❌ Segment not found: {audio_segment_path}")
        return None, 0, ""

    start_time = time.time()

    try:
        from pydub import AudioSegment as PydubSeg
        audio      = PydubSeg.from_file(audio_segment_path).set_frame_rate(16000).set_channels(1)
        audio_data = audio.raw_data
        logger.info(f"🎙️ Segment loaded ({len(audio_data)} bytes, budget={duration_sec:.2f}s, voice={voice})")
    except Exception as e:
        logger.error(f"❌ Failed to load segment: {e}")
        return None, 0, ""

    client = genai.Client(api_key=api_key, http_options={"api_version": "v1alpha"})

    # --- Apply Translation Rate Limiting ---
    if rate_limiter and not override_text:
        estimated_tokens = int(duration_sec * 100)
        ok, msg = await rate_limiter.check_and_wait(estimated_tokens=estimated_tokens, model="gemini-3.1-flash-lite")
        if not ok:
            logger.error(f"🛑 Rate Limiter Blocked AI-First Translation: {msg}")
            return None, 0, ""

    # Step 1: Pre-translate text using the audio WAV file path or use override
    if override_text:
        spoken_text = override_text
    else:
        spoken_text = await _get_translation_text(api_key, audio_segment_path, duration_sec, target_lang, model_name)
    
    # Step 2: Build the precise synthesis prompt
    system_prompt = build_ai_first_synthesis_prompt(spoken_text, duration_sec, target_lang, persona, character_name, custom_system_prompt=custom_system_prompt)

    # Normalize the cinematic voice name to be valid for Google GenAI Live SDK
    clean_voice = voice.replace("🎬", "").replace("🤖", "").strip()
    voice_map = {
        "puff": "Puck",
        "puck": "Puck",
        "charis": "Charon",
        "charon": "Charon",
        "kore": "Kore",
        "fenris": "Fenrir",
        "fenrir": "Fenrir",
        "aoide": "Aoede",
        "aoede": "Aoede"
    }
    sdk_voice = voice_map.get(clean_voice.lower(), "Kore")

    config = {
        "response_modalities": ["AUDIO"],
        "speech_config": {"voice_config": {"prebuilt_voice_config": {"voice_name": sdk_voice}}},
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "thinking_config": {
            "thinking_level": thinking_level
        },
        "realtime_input_config": {
            "automatic_activity_detection": {
                "prefix_padding_ms": 20,
                "silence_duration_ms": 800
            }
        }
    }

    # --- Apply Synthesis Rate Limiting ---
    if rate_limiter:
        estimated_tokens = len(system_prompt) * 2
        ok, msg = await rate_limiter.check_and_wait(estimated_tokens=estimated_tokens, model=model_name)
        if not ok:
            logger.error(f"🛑 Rate Limiter Blocked AI-First Live Session: {msg}")
            return None, 0, ""

    # Step 3: Stream Live Audio
    audio_np, sr = await _run_live_audio_session(client, model_name, config, audio_data, target_lang, duration_sec, start_time)
    
    logger.info(f"🏁 Segment total: {time.time()-start_time:.2f}s | text='{spoken_text[:40]}'")
    return audio_np, sr, spoken_text


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 5: Batch Orchestrator
# ─────────────────────────────────────────────────────────────────────────────

async def run_ai_first_batch(
    source_audio_path: str,
    srt_entries: List[dict],
    character_registry: Dict[int, dict],
    output_dir: str,
    api_key: str,
    model_name: str = "gemini-3.1-flash-live-preview",
    target_lang: str = "Myanmar",
    single_voice: str = "Kore",
    single_persona: str = "",
    is_single_character: bool = True,
    progress_callback: Optional[Any] = None,
    thinking_level: str = "minimal",
    rate_limiter: Optional[Any] = None,
    custom_system_prompt: Optional[str] = None,
    existing_lines: Optional[List[dict]] = None,
    disable_stretch: bool = False,
    pure_natural: bool = False
) -> Tuple[Optional[str], Optional[str], List[dict]]:
    """
    Full batch AI-First dubbing over an entire SRT file.
    Returns: (dubbed_audio_path, myanmar_srt_path, review_data)
    """
    try:
        from pydub import AudioSegment as PydubSeg
        from tts_utils import write_wav, write_srt
    except ImportError as e:
        logger.error(f"❌ Missing dependency: {e}")
        return None, None, []

    os.makedirs(output_dir, exist_ok=True)
    segments_dir = os.path.join(output_dir, "segments")
    os.makedirs(segments_dir, exist_ok=True)

    try:
        source_audio = PydubSeg.from_file(source_audio_path)
        logger.info(f"📂 Source loaded: {os.path.basename(source_audio_path)} ({len(source_audio)/1000:.1f}s)")
    except Exception as e:
        logger.error(f"❌ Failed to load source: {e}")
        return None, None, []

    total = len(srt_entries)
    review_data: List[dict] = []
    dubbed_segments: List[np.ndarray] = []
    sample_rate = 24000

    for i, entry in enumerate(srt_entries):
        line_index   = entry.get("line_index", i)
        start_sec    = entry.get("start_sec", 0.0)
        duration_sec = entry.get("duration_sec", 3.0)
        source_text  = entry.get("text", "")

        if progress_callback:
            progress_callback(i, total, f"🎙️ AI-First dubbing line {i+1}/{total}...")

        seg_path = os.path.join(segments_dir, f"seg_{i:04d}.wav")

        # Checkpoint Resume Check
        resumed_audio = None
        clean_text = ""
        stretch_ratio = 1.0
        status = STATUS_READY
        
        if existing_lines and i < len(existing_lines):
            ex_line = existing_lines[i]
            ex_ref_audio = ex_line.get("ref_audio", "")
            if ex_ref_audio and os.path.exists(ex_ref_audio):
                try:
                    import scipy.io.wavfile as wavfile
                    ex_sr, ex_audio = wavfile.read(ex_ref_audio)
                    if ex_audio.dtype == np.int16:
                        resumed_audio = ex_audio.astype(np.float32) / 32768.0
                    else:
                        resumed_audio = ex_audio.astype(np.float32)
                    sample_rate = ex_sr
                    audio_np = resumed_audio
                    clean_text = ex_line.get("text", "")
                    stretch_ratio = ex_line.get("speed", 1.0)
                    status = STATUS_READY
                    logger.info(f"⏭️ Checkpoint Resume matched: Line {i+1}/{total} loaded from cache")
                except Exception as e:
                    logger.warning(f"⚠️ Failed to resume Line {i+1}/{total} from cache: {e}")

        if resumed_audio is None:
            # Slice audio to this SRT segment ONLY if we are not resuming this line!
            seg  = source_audio[int(start_sec*1000):int((start_sec+duration_sec)*1000)]
            seg.export(seg_path, format="wav")

            # Voice assignment
            if is_single_character:
                voice, persona, char_name = single_voice, single_persona, ""
            else:
                c = character_registry.get(line_index, {})
                voice, persona, char_name = c.get("voice_name","Kore"), c.get("persona",""), c.get("character_name","")

            # Segment-level retry loop (Up to 3 attempts with exponential backoff)
            max_retries = 3
            backoff_sec = 2.0
            audio_np = None
            sr = 0
            spoken_text = ""

            for attempt in range(max_retries):
                audio_np, sr, spoken_text = await synthesize_ai_first_segment(
                    audio_segment_path=seg_path,
                    duration_sec=duration_sec,
                    target_lang=target_lang,
                    api_key=api_key,
                    model_name=model_name,
                    voice=voice,
                    persona=persona,
                    character_name=char_name,
                    thinking_level=thinking_level,
                    rate_limiter=rate_limiter,
                    custom_system_prompt=custom_system_prompt
                )
                if audio_np is not None:
                    break
                
                if attempt < max_retries - 1:
                    sleep_dur = backoff_sec * (2 ** attempt)
                    logger.warning(
                        f"⚠️ Line {i+1}/{total} synthesis failed. "
                        f"Retrying in {sleep_dur:.1f}s (Attempt {attempt+2}/{max_retries})..."
                    )
                    await asyncio.sleep(sleep_dur)

            if audio_np is None:
                audio_np   = np.zeros(int(duration_sec * sample_rate), dtype=np.float32)
                clean_text = source_text
                stretch_ratio, status = 1.0, STATUS_FAILED
            else:
                audio_np, clean_text, stretch_ratio, status = post_process_line(
                    audio_np, sr, spoken_text, duration_sec,
                    disable_stretch=disable_stretch,
                    pure_natural=pure_natural
                )
                sample_rate = sr
                # Overwrite original sliced audio with synthesized Burmese audio
                write_wav(seg_path, audio_np, sample_rate)
        else:
            # Retrieve voice mapping for returned list structure compatibility
            if is_single_character:
                voice, persona, char_name = single_voice, single_persona, ""
            else:
                c = character_registry.get(line_index, {})
                voice, persona, char_name = c.get("voice_name","Kore"), c.get("persona",""), c.get("character_name","")

        dubbed_segments.append(audio_np)
        
        as_spoken_text = ""
        if audio_np is not None and len(audio_np) > 0 and status != STATUS_FAILED:
            as_spoken_text = await transcribe_as_spoken_segment(api_key, seg_path)
            
        review_data.append({
            "line_index": line_index, "start_sec": start_sec, "duration_sec": duration_sec,
            "source_text": source_text, "myanmar_text": source_text,
            "as_spoken_text": as_spoken_text,
            "voice": voice, "character": char_name,
            "stretch_ratio": round(stretch_ratio, 3), "status": status, "audio_path": seg_path
        })
        logger.info(f"  Line {i+1}/{total}: {status} | ratio={stretch_ratio:.3f} | '{clean_text[:50]}'")

    # ── Automated Failed-Segment Recovery Passes (Phase 9 Auto-Recovery) ──
    failed_indices = [idx for idx, r in enumerate(review_data) if r["status"] == STATUS_FAILED]
    if failed_indices:
        logger.warning(f"🔄 Found {len(failed_indices)} failed segments. Starting automated recovery...")
        
        max_recovery_passes = 2
        for pass_num in range(max_recovery_passes):
            if not failed_indices:
                break
                
            logger.info(f"🔄 Recovery Pass {pass_num+1}/{max_recovery_passes} for indices: {failed_indices}")
            still_failed = []
            
            for idx in failed_indices:
                entry = srt_entries[idx]
                line_index   = entry.get("line_index", idx)
                start_sec    = entry.get("start_sec", 0.0)
                duration_sec = entry.get("duration_sec", 3.0)
                source_text  = entry.get("text", "")
                seg_path = os.path.join(segments_dir, f"seg_{idx:04d}.wav")
                
                # Voice assignment
                if is_single_character:
                    voice, persona, char_name = single_voice, single_persona, ""
                else:
                    c = character_registry.get(line_index, {})
                    voice, persona, char_name = c.get("voice_name","Kore"), c.get("persona",""), c.get("character_name","")
                
                if progress_callback:
                    progress_callback(idx, total, f"🔄 Recovering failed line {idx+1}/{total} (Pass {pass_num+1})...")
                
                # Re-synthesize
                audio_np = None
                sr = 0
                spoken_text = ""
                
                # Try synthesis
                for attempt in range(max_retries):
                    audio_np, sr, spoken_text = await synthesize_ai_first_segment(
                        audio_segment_path=seg_path,
                        duration_sec=duration_sec,
                        target_lang=target_lang,
                        api_key=api_key,
                        model_name=model_name,
                        voice=voice,
                        persona=persona,
                        character_name=char_name,
                        thinking_level=thinking_level,
                        rate_limiter=rate_limiter
                    )
                    if audio_np is not None:
                        break
                    
                    if attempt < max_retries - 1:
                        sleep_dur = backoff_sec * (2 ** attempt)
                        await asyncio.sleep(sleep_dur)
                
                if audio_np is not None:
                    # Success! Post-process and update results
                    audio_np, clean_text, stretch_ratio, status = post_process_line(
                        audio_np, sr, spoken_text, duration_sec,
                        disable_stretch=disable_stretch,
                        pure_natural=pure_natural
                    )
                    sample_rate = sr
                    
                    dubbed_segments[idx] = audio_np
                    as_spoken_text = await transcribe_as_spoken_segment(api_key, seg_path)
                    
                    review_data[idx] = {
                        "line_index": line_index, "start_sec": start_sec, "duration_sec": duration_sec,
                        "source_text": source_text, "myanmar_text": source_text,
                        "as_spoken_text": as_spoken_text,
                        "voice": voice, "character": char_name,
                        "stretch_ratio": round(stretch_ratio, 3), "status": status, "audio_path": seg_path
                    }
                    logger.info(f"  🎉 Line {idx+1}/{total} recovered successfully! Status: {status}")
                else:
                    still_failed.append(idx)
            
            failed_indices = still_failed

    if progress_callback:
        progress_callback(total, total, "🔧 Assembling final audio track...")

    dubbed_path = None
    if dubbed_segments:
        full_audio  = np.concatenate(dubbed_segments)
        dubbed_path = os.path.join(output_dir, "dubbed_audio.wav")
        write_wav(dubbed_path, full_audio, sample_rate)
        logger.info(f"✅ Dubbed audio: {dubbed_path}")

    srt_path = os.path.join(output_dir, "myanmar_subtitles.srt")
    write_srt([{"start_sec": r["start_sec"], "duration_sec": r["duration_sec"], "text": r["myanmar_text"]} for r in review_data], srt_path)
    logger.info(f"✅ Myanmar SRT: {srt_path}")

    if progress_callback:
        progress_callback(total, total, "🎬 AI-First batch complete!")

    return dubbed_path, srt_path, review_data


async def regenerate_single_segment_ai_first(
    source_audio_path: str,
    line_index: int,
    start_sec: float,
    duration_sec: float,
    target_text: str,       # The manually corrected Myanmar script (modification script)
    voice: str,             # Voice assigned
    persona: str,           # Voice persona
    character_name: str,
    output_dir: str,
    api_key: str,
    thinking_level: str = "minimal",
    rate_limiter: Optional[Any] = None,
    custom_system_prompt: Optional[str] = None
) -> Tuple[str, str, float]:
    """
    Surgically regenerates a single line's voice segment.
    1. Slices the exact audio timing segment from the original English source file.
    2. Invokes the Live engine with override_text=target_text and custom voice/persona to force strict syllable alignment.
    3. Overwrites the segment's wave file on disk.
    Returns: (new_segment_wav_path, target_text, stretch_ratio)
    """
    from pydub import AudioSegment as PydubSeg
    from tts_utils import write_wav
    
    os.makedirs(output_dir, exist_ok=True)
    segments_dir = os.path.join(output_dir, "segments")
    os.makedirs(segments_dir, exist_ok=True)
    
    # 1. Slice English Audio Segment Chunk to capture emotion/timing
    source_audio = PydubSeg.from_file(source_audio_path)
    start_ms = int(start_sec * 1000)
    dur_ms = int(duration_sec * 1000)
    chunk = source_audio[start_ms : start_ms + dur_ms]
    
    chunk_path = os.path.join(segments_dir, f"chunk_orig_{line_index:04d}.wav")
    chunk.export(chunk_path, format="wav")
    
    # 2. Invoke synthesizer with override_text=target_text
    audio_np, sr, spoken_text = await synthesize_ai_first_segment(
        audio_segment_path=chunk_path,
        duration_sec=duration_sec,
        target_lang="Myanmar",
        api_key=api_key,
        voice=voice,
        persona=persona,
        character_name=character_name,
        thinking_level=thinking_level,
        rate_limiter=rate_limiter,
        custom_system_prompt=custom_system_prompt,
        override_text=target_text
    )
    
    # Clean up temp original chunk
    try:
        if os.path.exists(chunk_path):
            os.remove(chunk_path)
    except: pass
    
    if audio_np is None:
        raise RuntimeError("AI-First single line synthesis failed.")
        
    # 3. Post-process to ensure correct shape and length
    audio_np, clean_text, stretch_ratio, status = post_process_line(
        audio_np, sr, target_text, duration_sec,
        disable_stretch=False,
        pure_natural=False
    )
    
    # 4. Overwrite wave file on disk
    seg_path = os.path.join(segments_dir, f"seg_{line_index:04d}.wav")
    write_wav(seg_path, audio_np, sr)
    
    # Transcribe As-Spoken to maintain synchronization
    as_spoken_val = await transcribe_as_spoken_segment(api_key, seg_path)
    if not as_spoken_val or as_spoken_val.strip() == "":
        as_spoken_val = target_text
        
    return seg_path, as_spoken_val, stretch_ratio
