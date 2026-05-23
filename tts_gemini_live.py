import time
import asyncio
import websockets
import json
import base64
import os
import numpy as np
import logging
from typing import Optional, Tuple
from pydub import AudioSegment
import io

from tts_logger import logger

# Try importing official Google GenAI SDK and Pydantic for Phase 7
try:
    from google import genai
    from google.genai import types
    GENAI_SDK_AVAILABLE = True
except ImportError:
    GENAI_SDK_AVAILABLE = False

async def synthesize_gemini_live(
    text: str,
    api_key: str,
    model_name: str = "gemini-3.1-flash-live-preview",
    voice: str = "Kore",
    reference_audio_path: Optional[str] = None,
    system_prompt: Optional[str] = None,
    persona: str = ""
) -> Tuple[Optional[np.ndarray], int, str]:
    """
    Synthesize speech using Gemini Live API (WebSocket).
    Handles the Audio-to-Audio 'Prosody Bridge' flow with chunked input.
    Uses official google-genai SDK when available, falling back to raw Websockets as a failsafe.
    """
    final_prompt = system_prompt or "You are a professional Myanmar dubbing artist. Your task is to listen to the provided original audio and synthesize the provided Myanmar text while perfectly mimicking the emotional tone, pacing, pitch, and prosody of the original speaker. Output ONLY the synthesized audio in Myanmar."

    # Normalize the voice name to be valid for Google GenAI Live SDK/API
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

    if GENAI_SDK_AVAILABLE:
        logger.info(f"📡 Initializing Gemini Live (SDK)... Model: {model_name}")
        start_time = time.time()
        
        # Configure the session via dictionary (robust across library changes)
        config = {
            "response_modalities": ["AUDIO"],
            "speech_config": {
                "voice_config": {
                    "prebuilt_voice_config": {
                        "voice_name": sdk_voice
                    }
                }
            },
            "system_instruction": {
                "parts": [{"text": final_prompt}]
            }
        }
        
        try:
            client = genai.Client(api_key=api_key)
            async with client.aio.live.connect(model=model_name, config=config) as session:
                conn_time = time.time() - start_time
                logger.info(f"⏱️ SDK Live Connection established in {conn_time:.2f}s")
                
                parts = []
                if reference_audio_path and os.path.exists(reference_audio_path):
                    audio = AudioSegment.from_file(reference_audio_path).set_frame_rate(16000).set_channels(1)
                    audio_data = audio.raw_data
                    parts.append({
                        "inline_data": {
                            "mime_type": "audio/pcm;rate=16000",
                            "data": audio_data
                        }
                    })
                    logger.info(f"⏱️ Attached Reference Audio ({len(audio_data)} bytes).")

                # Prompt Text + Persona
                clean_text = " ".join(text.replace("\n", " ").split())
                if persona:
                    prompt_text = f"[Persona: {persona}] {clean_text}"
                else:
                    prompt_text = clean_text
                    
                parts.append({"text": prompt_text})
                logger.info(f"🔮 SDK Gemini Live: Synthesizing with persona guidance: {persona if persona else 'none'}")
                
                # Send unified multimodal payload
                await session.send_client_content(
                    turns=[{
                        "role": "user",
                        "parts": parts
                    }],
                    turn_complete=True
                )
                logger.info("📤 Unified payload sent via SDK. Streaming audio chunks...")
                
                audio_chunks = []
                spoken_text_parts = []
                first_chunk_time = None
                
                async for response in session.receive():
                    if response.server_content is not None:
                        model_turn = response.server_content.model_turn
                        if model_turn:
                            for part in model_turn.parts:
                                if part.inline_data:
                                    if first_chunk_time is None:
                                        first_chunk_time = time.time() - start_time
                                        logger.info(f"⏱️ First Audio Chunk received in {first_chunk_time:.2f}s")
                                    audio_chunks.append(part.inline_data.data)
                                if part.text:
                                    spoken_text_parts.append(part.text)
                                    
                        if response.server_content.turn_complete:
                            logger.info("✅ SDK Turn complete signal received.")
                            break
                            
                total_time = time.time() - start_time
                logger.info(f"🏁 SDK Total Synthesis Cycle: {total_time:.2f}s")
                
                if not audio_chunks:
                    logger.error("SDK Gemini Live returned no audio chunks.")
                    raise ValueError("No audio chunks received from SDK live session.")
                    
                full_audio_bytes = b"".join(audio_chunks)
                audio_np = np.frombuffer(full_audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
                spoken_text = "".join(spoken_text_parts).strip()
                return audio_np, 24000, spoken_text
                
        except Exception as sdk_err:
            logger.error(f"⚠️ SDK Gemini Live failed ({sdk_err}). Falling back to raw Websockets...")
            # Fall through to raw websockets

    # 📡 Fallback Raw Websockets Implementation
    ws_url = f"wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent?key={api_key}"
    logger.info(f"📡 Initializing Gemini Live (Raw WebSocket Fallback)... Model: {model_name}")
    start_time = time.time()
    
    # Configuration
    RECEIVE_TIMEOUT = 120   # 2 minutes total for synthesis

    try:
        # ping_interval=None prevents client-side timeout during long generations
        async with websockets.connect(ws_url, open_timeout=20, ping_interval=None) as ws:
            conn_time = time.time() - start_time
            logger.info(f"⏱️ WebSocket Connected in {conn_time:.2f}s")
            
            # Setup message
            setup_msg = {
                "setup": {
                    "model": f"models/{model_name}",
                    "systemInstruction": {
                        "parts": [{"text": final_prompt}]
                    },
                    "generationConfig": {
                        "responseModalities": ["AUDIO"],
                        "speechConfig": {
                            "voiceConfig": {
                                "prebuilt_voice_config": {"voiceName": sdk_voice}
                            }
                        }
                    }
                }
            }
            await ws.send(json.dumps(setup_msg))
            
            # Wait for setup complete
            raw_setup_resp = await asyncio.wait_for(ws.recv(), timeout=20)
            setup_resp = json.loads(raw_setup_resp)
            logger.info(f"📩 Setup Response Keys: {list(setup_resp.keys())}")
            
            if "setupComplete" not in setup_resp:
                logger.error(f"❌ Setup Failed: {setup_resp}")
                return None, 0, ""
                
            setup_time = time.time() - start_time
            logger.info(f"⏱️ Setup Complete in {setup_time:.2f}s")
            
            # Prepare Combined Payload (Audio + Text)
            parts = []
            if reference_audio_path and os.path.exists(reference_audio_path):
                audio = AudioSegment.from_file(reference_audio_path).set_frame_rate(16000).set_channels(1)
                audio_data = audio.raw_data
                encoded_audio = base64.b64encode(audio_data).decode('utf-8')
                parts.append({
                    "inlineData": {
                        "mimeType": "audio/pcm;rate=16000",
                        "data": encoded_audio
                    }
                })
                logger.info(f"⏱️ Attached Reference Audio ({len(audio_data)} bytes).")

            # Add Sanitized Text + Persona
            clean_text = " ".join(text.replace("\n", " ").split())
            if persona:
                prompt_text = f"[Persona: {persona}] {clean_text}"
            else:
                prompt_text = clean_text
            
            parts.append({"text": prompt_text})
            logger.info(f"🔮 Gemini Live: Synthesizing with persona guidance: {persona if persona else 'none'}")
            
            # Send Single Unified Turn
            text_msg = {
                "clientContent": {
                    "turns": [{
                        "role": "user",
                        "parts": parts
                    }],
                    "turnComplete": True
                }
            }
            await ws.send(json.dumps(text_msg))
            
            # Receive Response
            audio_chunks = []
            spoken_text_parts = []
            final_sr = 24000 
            first_chunk_time = None
            
            try:
                async with asyncio.timeout(RECEIVE_TIMEOUT):
                    async for raw_msg in ws:
                        msg = json.loads(raw_msg)
                        logger.debug(f"📩 Live Msg Keys: {list(msg.keys())}")
                        
                        if "error" in msg:
                            logger.error(f"❌ Gemini Live Server Error: {msg['error']}")
                            break
                            
                        if "serverContent" in msg:
                            content = msg["serverContent"]
                            logger.debug(f"📩 ServerContent Info: {list(content.keys())}")
                            
                            if "modelTurn" in content:
                                for part in content["modelTurn"]["parts"]:
                                    if "inlineData" in part:
                                        if first_chunk_time is None:
                                            first_chunk_time = time.time() - start_time
                                            logger.info(f"⏱️ First Audio Chunk received in {first_chunk_time:.2f}s")
                                        audio_chunks.append(base64.b64decode(part["inlineData"]["data"]))
                                    if "text" in part:
                                        spoken_text_parts.append(part["text"])
                                
                            if content.get("turnComplete"):
                                logger.info("✅ Turn complete signal received.")
                                break
                                
                            if "interruption" in content:
                                logger.warning(f"⚠️ Model Turn Interrupted: {content['interruption']}")
                                
                        if "sessionResumptionUpdate" in msg:
                            logger.info(f"🔄 Session Resumption Token received: {list(msg['sessionResumptionUpdate'].keys())}")
                                
                        if "toolCall" in msg:
                            logger.info(f"🛠️ Tool Call detected: {msg['toolCall']}")
            except asyncio.TimeoutError:
                logger.warning(f"⚠️ Synthesis total timeout after {RECEIVE_TIMEOUT}s")
            
            total_time = time.time() - start_time
            logger.info(f"🏁 Total Synthesis Cycle: {total_time:.2f}s")
            
            if not audio_chunks:
                logger.error("Gemini Live returned no audio chunks.")
                return None, 0, ""
                
            full_audio_bytes = b"".join(audio_chunks)
            audio_np = np.frombuffer(full_audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
            spoken_text = "".join(spoken_text_parts).strip()
            return audio_np, final_sr, spoken_text

    except websockets.exceptions.ConnectionClosed as e:
        logger.error(f"Gemini Live WebSocket Closed: {e.code} ({e.reason})")
        return None, 0, ""
    except Exception as e:
        logger.error(f"Gemini Live Unexpected Error: {e}")
        return None, 0, ""
