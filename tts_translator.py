import requests
import json
import logging
import time
import os
import asyncio
import re
import hashlib
import base64
from typing import Optional, Tuple, List, Dict, Any

import pandas as pd

logger = logging.getLogger(__name__)

# Try importing official Google GenAI SDK and Pydantic for Phase 7
try:
    from google import genai
    from google.genai import types
    from pydantic import BaseModel, Field
    GENAI_SDK_AVAILABLE = True
except ImportError:
    GENAI_SDK_AVAILABLE = False

if GENAI_SDK_AVAILABLE:
    class SpeakerProfile(BaseModel):
        name: str = Field(description="A unique ID like 'Speaker A', 'Speaker B', etc.")
        gender: str = Field(description="Male, Female, or Unknown.")
        age_group: str = Field(description="Child, Young Adult, Adult, or Senior.")
        persona: str = Field(description="A descriptive voice persona for TTS synthesis (e.g., 'Authoritative middle-aged man with a deep, gravelly voice').")
        traits: List[str] = Field(description="2-3 keywords like 'angry', 'whispering', 'excited'.")

    class SpeakerDiscoveryResult(BaseModel):
        profiles: List[SpeakerProfile]

    class LineSpeakerMapping(BaseModel):
        line_id: str = Field(description="The line ID, e.g., 'L1', 'L2', etc.")
        speaker_name: str = Field(description="The name of the speaker who said this line, e.g., 'Speaker A'.")

    class SpeakerMappingResult(BaseModel):
        profiles: List[SpeakerProfile]
        mapping: List[LineSpeakerMapping] = Field(description="A list of mappings from each Line ID to the speaker name.")

    class SceneContentResult(BaseModel):
        video_prompt: str = Field(description="A high-quality cinematic prompt for an AI video generator (like Sora or Runway Gen-3). It should describe the visual action, lighting, camera movement, and mood of this specific scene based on the dialogue.")
        recap: str = Field(description="A dramatic narrative recap (storytelling style) of what happens in this scene, written in the target language (e.g., Myanmar). This should sound like a professional movie recap or audiobook narration.")
        emotion_tags: List[str] = Field(description="A list of 3-5 emotional keywords describing the emotional progression and mood of the scene (e.g. ['tense', 'suspenseful', 'relieved']).")


# --- VTR Professional Logic: Text Processing ---

def fix_myanmar_punctuation(text: str) -> str:
    if not text: return ""
    fixed = text.replace(',', "၊").replace('.', "။").replace("၊ ", "၊").replace("။ ", "။")
    while "၊၊" in fixed: fixed = fixed.replace("၊၊", "၊")
    while "။။" in fixed: fixed = fixed.replace("။။", "။")
    return fixed.strip()

def apply_line_breaks(text: str, max_len: int = 40) -> str:
    if not text or len(text) <= max_len or "\n" in text:
        return text
    words = re.split(r'(\s+|၊|။)', text)
    result = []
    current_line = ""
    for word in words:
        if not word: continue
        if len(current_line) + len(word) > max_len and current_line:
            result.append(current_line.strip())
            current_line = word
        else:
            current_line += word
    if current_line:
        result.append(current_line.strip())
    return "\n".join(result)

def fix_scrolling_subtitles(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or len(df) <= 1:
        return df
    rows = df.to_dict('records')
    prev_lines = []
    for i in range(len(rows)):
        curr_text = str(rows[i]["Text"])
        curr_lines = [l.strip() for l in curr_text.split("\n") if l.strip()]
        if prev_lines and curr_lines:
            max_overlap = 0
            max_possible = min(len(prev_lines), len(curr_lines))
            for k in range(1, max_possible + 1):
                if prev_lines[-k:] == curr_lines[:k]:
                    max_overlap = k
            if max_overlap > 0:
                new_lines = curr_lines[max_overlap:]
                rows[i]["Text"] = "\n".join(new_lines)
        prev_lines = curr_lines
    return pd.DataFrame(rows)

# --- VTR Professional Logic: Translation Engine ---

# --- VTR Professional Logic: Rate Limiting System ---

class RateLimiter:
    """Manages AI Quotas: RPM, TPM, and RPD with sliding windows and DB persistence."""
    def __init__(self, vendor="gemini", rpm=15, tpm=1000000, rpd=1500, db=None):
        self.vendor = vendor
        self.rpm = rpm
        self.tpm = tpm
        self.rpd = rpd
        self.db = db
        self.request_times = [] 
        self.minute_requests = [] 
        self.minute_tokens = [] 
        self.lock = asyncio.Lock()
        
        # Load last 24h usage from DB if available
        if self.db:
            count, _ = self.db.get_daily_usage(self.vendor)
            # Add dummy timestamps to represent existing usage for RPD enforcement
            # This is a simplified way to respect the count from DB
            now = time.time()
            self.request_times = [now - 1] * count

    def _clean_windows(self):
        now = time.time()
        # Clean RPD (24h) - locally we only keep what we added in this session
        self.request_times = [t for t in self.request_times if now - t < 86400]
        # Clean RPM/TPM (1m)
        self.minute_requests = [t for t in self.minute_requests if now - t < 60]
        self.minute_tokens = [t for t in self.minute_tokens if now - t[0] < 60]

    def get_usage_stats(self) -> Dict[str, int]:
        """Returns current usage counts."""
        self._clean_windows()
        daily_count = len(self.request_times)
        min_tokens = sum(t[1] for t in self.minute_tokens)
        return {
            "daily_requests": daily_count,
            "minute_tokens": min_tokens,
            "rpm_count": len(self.minute_requests)
        }

    async def check_and_wait(self, estimated_tokens: int = 100, model: str = "unknown") -> Tuple[bool, str]:
        async with self.lock:
            while True:
                self._clean_windows()
                now = time.time()
                
                # 1. Check RPD
                if len(self.request_times) >= self.rpd:
                    logger.error(f"🛑 RPD Limit Reached ({self.rpd}).")
                    return False, "RPD Limit Reached"
                
                # 2. Check RPM
                if len(self.minute_requests) >= self.rpm:
                    wait_time = 60 - (now - self.minute_requests[0]) + 0.1
                    logger.info(f"⏳ RPM Limit ({self.rpm}) - Waiting {wait_time:.1f}s...")
                    await asyncio.sleep(max(0.1, wait_time)); continue
                
                # 3. Check TPM
                current_tpm = sum(t[1] for t in self.minute_tokens)
                if current_tpm + estimated_tokens > self.tpm:
                    wait_time = 60 - (now - self.minute_tokens[0][0]) + 0.1
                    logger.info(f"⏳ TPM Limit ({current_tpm}/{self.tpm}) - Waiting {wait_time:.1f}s...")
                    await asyncio.sleep(max(0.1, wait_time)); continue
                
                # All checks passed
                self.request_times.append(now)
                self.minute_requests.append(now)
                self.minute_tokens.append((now, estimated_tokens))
                
                # Persistent Logging
                if self.db:
                    self.db.log_ai_usage(self.vendor, model, estimated_tokens)
                
                return True, "OK"


class AITranslator:
    def __init__(self, api_key=None, vendor="gemini", model_name=None, rate_config=None, db=None, system_prompt=None):
        self.vendor = vendor.lower()
        self.api_key = api_key or os.environ.get(f"{self.vendor.upper()}_API_KEY") or os.environ.get("GEMINI_API_KEY")
        self.db = db
        self.system_prompt = system_prompt
        
        # Default config
        cfg = rate_config or {"rpm": 15, "tpm": 1000000, "rpd": 1500, "model": "gemini-3.1-flash-lite"}
        self.model_name = model_name or cfg.get("model", "gemini-3.1-flash-lite")
        self.global_cooldown = 0
        
        # Endpoint Logic
        if self.vendor == "gemini":
            # Smart Redirect: Live models don't support REST generateContent
            active_model = self.model_name
            if "live" in active_model.lower():
                logger.warning(f"⚠️ {active_model} does not support REST translation. Redirecting to gemini-3.1-flash-lite for this task.")
                active_model = "gemini-3.1-flash-lite"
                
            base_model = active_model if active_model.startswith("models/") else f"models/{active_model}"
            self.url = f"https://generativelanguage.googleapis.com/v1beta/{base_model}:generateContent?key={self.api_key}"
            
            # Initialize official google-genai Client if SDK is available and API key is present
            if GENAI_SDK_AVAILABLE and self.api_key:
                try:
                    self.client = genai.Client(api_key=self.api_key)
                    logger.info("✅ Official google-genai Client initialized successfully.")
                except Exception as e:
                    logger.error(f"❌ Failed to initialize google-genai Client: {e}")
                    self.client = None
            else:
                self.client = None
        elif self.vendor == "openai":
            self.url = "https://api.openai.com/v1/chat/completions"
        elif self.vendor == "anthropic":
            self.url = "https://api.anthropic.com/v1/messages"
        elif self.vendor == "groq":
            self.url = "https://api.groq.com/openai/v1/chat/completions"
        elif self.vendor == "deepseek":
            self.url = "https://api.deepseek.com/chat/completions"
        elif self.vendor == "xai":
            self.url = "https://api.x.ai/v1/chat/completions"
            
        # Initialize Rate Limiter
        self.limiter = RateLimiter(vendor=self.vendor, rpm=cfg.get("rpm", 15), tpm=cfg.get("tpm", 1000000), rpd=cfg.get("rpd", 1500), db=self.db)

    def _estimate_tokens(self, text: str) -> int:
        return len(text)

    async def analyze_speakers(self, audio_path: str, script_lines: Optional[List[dict]] = None) -> Tuple[Optional[dict], str]:
        """Uses Gemini's multimodal power to detect speakers and map them to script lines."""
        if self.vendor != "gemini":
            return None, "Only Gemini supports multimodal audio analysis currently."
        if not self.api_key:
            return None, "No API Key found."
        if not os.path.exists(audio_path):
            return None, "Audio file not found."

        # 🚀 Official GenAI SDK Implementation (Step 2: Files API & Pydantic response_schema)
        if GENAI_SDK_AVAILABLE and self.client:
            logger.info(f"🎙️ AI Actor Analysis (SDK): Analyzing {os.path.basename(audio_path)}...")
            uploaded_file = None
            try:
                # Upload using Files API (in a separate thread to not block)
                logger.info(f"📤 Uploading {os.path.basename(audio_path)} via Files API...")
                uploaded_file = await asyncio.to_thread(
                    self.client.files.upload, file=audio_path
                )
                logger.info(f"🚀 Upload complete. File URI: {uploaded_file.uri}")

                # Choose Prompt & Schema
                if script_lines:
                    script_text = "\n".join([f"L{l['line_index']+1} [Acoustic Voice: {l.get('voice_group', 'Unknown')}]: {l['text']}" for l in script_lines])
                    prompt = (
                        "Analyze the attached audio and identify all unique speakers.\n"
                        "I have provided the script below. Note that physical speaker groupings have already been pre-computed offline "
                        "using a high-fidelity acoustic matching engine and are attached to each line (e.g. [Acoustic Voice: Voice_Group_1]). "
                        "Use these physical acoustic groups as your absolute foundation to structure which lines are said by the same speaker.\n"
                        "Your primary task is to review the dialogue context, assign realistic character names (e.g., Marcus, Sophia) "
                        "to these acoustic groups, describe their vocal characteristics and emotional personas, and output the structured mappings.\n\n"
                        "Script with Acoustic Groupings:\n" + script_text
                    )
                    schema = SpeakerMappingResult
                else:
                    prompt = (
                        "Analyze the attached audio and identify all unique speakers. "
                        "For each speaker found, return their profile."
                    )
                    schema = SpeakerDiscoveryResult

                # Use configured model name or fall back to gemini-3.1-flash-lite
                model = self.model_name
                if "live" in model.lower():
                    model = "gemini-3.1-flash-lite"

                logger.info(f"🧠 Generating speaker analysis content using {model} with Pydantic response schema...")
                response = await asyncio.to_thread(
                    self.client.models.generate_content,
                    model=model,
                    contents=[uploaded_file, prompt],
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=schema,
                        temperature=0.2,
                    )
                )
                
                result_data = json.loads(response.text)
                
                # Convert mapping list back to dictionary for GUI compatibility
                if script_lines and isinstance(result_data, dict):
                    mapping_dict = {}
                    if "mapping" in result_data and isinstance(result_data["mapping"], list):
                        for item in result_data["mapping"]:
                            if isinstance(item, dict):
                                line_id = item.get("line_id")
                                speaker_name = item.get("speaker_name")
                                if line_id and speaker_name:
                                    mapping_dict[line_id] = speaker_name
                    result_data["mapping"] = mapping_dict
                
                logger.info(f"✅ AI Analysis Complete (SDK).")
                return result_data, "Success"

            except Exception as e:
                logger.error(f"❌ AI Actor Analysis Error (SDK): {e}")
                return None, str(e)
            finally:
                if uploaded_file:
                    try:
                        logger.info(f"🗑️ Cleaning up Files API uploaded asset: {uploaded_file.name}")
                        await asyncio.to_thread(
                            self.client.files.delete, name=uploaded_file.name
                        )
                        logger.info("✅ Cleanup successful.")
                    except Exception as clean_err:
                        logger.error(f"⚠️ Failed to clean up uploaded asset {uploaded_file.name}: {clean_err}")

        # 📡 Fallback REST Implementation (Failsafe)
        logger.info(f"🎙️ AI Actor Analysis (REST Fallback): Analyzing {os.path.basename(audio_path)}...")
        with open(audio_path, "rb") as f:
            b64_audio = base64.b64encode(f.read()).decode("utf-8")

        if script_lines:
            script_text = "\n".join([f"L{l['line_index']+1}: {l['text']}" for l in script_lines])
            prompt = (
                "Analyze the attached audio and identify all unique speakers. "
                "I have provided the script below. For every line in the script, identify which speaker said it. "
                "Also provide a 'Voice Persona' for each unique speaker (e.g., 'Authoritative middle-aged man').\n\n"
                "Script:\n" + script_text + "\n\n"
                "Return a JSON object with two fields:\n"
                "1. 'profiles': A list of unique speaker objects {name, persona, gender, traits}.\n"
                "2. 'mapping': A dictionary mapping Line IDs (e.g. 'L1', 'L2') to the speaker 'name'.\n"
                "Return ONLY a clean JSON object."
            )
        else:
            prompt = (
                "Analyze the attached audio and identify all unique speakers. "
                "For each speaker found, return a JSON object with the following fields: "
                "1. 'name': A unique ID like 'Speaker A', 'Speaker B', etc. "
                "2. 'gender': Male, Female, or Unknown. "
                "3. 'age_group': Child, Young Adult, Adult, or Senior. "
                "4. 'persona': A descriptive voice persona for TTS synthesis (e.g., 'Authoritative middle-aged man with a deep, gravelly voice'). "
                "5. 'traits': 2-3 keywords like 'angry', 'whispering', 'excited'. "
                "Return ONLY a JSON list of these speaker objects."
            )
        
        payload = {
            "contents": [{
                "parts": [
                    {"inlineData": {"mimeType": "audio/wav", "data": b64_audio}},
                    {"text": prompt}
                ]
            }],
            "generationConfig": {
                "responseMimeType": "application/json"
            }
        }

        try:
            response = await asyncio.to_thread(
                requests.post, self.url, json=payload, headers={"Content-Type": "application/json"}, timeout=120
            )
            response.raise_for_status()
            
            resp_json = response.json()
            raw_text = resp_json['candidates'][0]['content']['parts'][0]['text']
            clean_json = raw_text.replace("```json", "").replace("```", "").strip()
            result_data = json.loads(clean_json)
            
            logger.info(f"✅ AI Analysis Complete.")
            return result_data, "Success"
            
        except Exception as e:
            logger.error(f"❌ AI Actor Analysis Error: {e}")
            return None, str(e)

    async def generate_scene_content(self, scene_id: str, lines_data: List[dict], target_lang: str = "Myanmar", audio_path: Optional[str] = None) -> Tuple[Optional[dict], str]:
        """Generates cinematic video prompts and narrative recaps for a specific scene."""
        if not self.api_key: return None, "No API Key found."
        
        logger.info(f"🎞️ AI Video Prompter: Analyzing Scene {scene_id} ({len(lines_data)} lines)...")
        
        # 1. Prepare Scene Context
        script_summary = "\n".join([f"- [{l['start_sec']}s] {l['text']} ({l['persona']})" for l in lines_data])
        total_dur = sum([l['duration_sec'] for l in lines_data])
        
        # 2. SDK Implementation (Step 2: Pydantic response_schema)
        if GENAI_SDK_AVAILABLE and self.client:
            logger.info(f"🎞️ AI Video Prompter (SDK): Analyzing Scene {scene_id} using SDK...")
            prompt = (
                f"You are a professional Hollywood screenwriter, audio designer, and cinematographer. "
                f"I have a scene (Scene ID: {scene_id}) with the following dialogue and character personas:\n\n"
                f"{script_summary}\n\n"
                f"Total Scene Duration: {total_dur:.2f} seconds.\n\n"
                f"Please analyze both the dialogue script and the attached original scene audio to generate a high-quality cinematic prompt for an AI video generator, a dramatic narrative recap in {target_lang}, and an emotion_tags array of 3-5 keywords."
            )
            
            uploaded_file = None
            if audio_path and os.path.exists(audio_path):
                try:
                    logger.info(f"📤 Uploading scene audio {os.path.basename(audio_path)} via Files API...")
                    uploaded_file = await asyncio.to_thread(
                        self.client.files.upload, file=audio_path
                    )
                    logger.info(f"🚀 Upload complete. Scene Audio URI: {uploaded_file.uri}")
                except Exception as upload_err:
                    logger.error(f"⚠️ Failed to upload scene audio: {upload_err}")
                    uploaded_file = None
            
            try:
                model = self.model_name
                if "live" in model.lower():
                    model = "gemini-3.1-flash-lite"
                
                contents = []
                if uploaded_file:
                    contents.append(uploaded_file)
                contents.append(prompt)
                
                response = await asyncio.to_thread(
                    self.client.models.generate_content,
                    model=model,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=SceneContentResult,
                        temperature=0.7,
                        system_instruction=self.system_prompt if self.system_prompt else None
                    )
                )
                scene_content = json.loads(response.text)
                logger.info(f"✅ Scene {scene_id} analyzed successfully (SDK).")
                return scene_content, "Success"
            except Exception as e:
                logger.error(f"❌ Video Prompter Error (SDK): {e}")
                return None, str(e)
            finally:
                if uploaded_file:
                    try:
                        logger.info(f"🗑️ Cleaning up Files API scene audio asset: {uploaded_file.name}")
                        await asyncio.to_thread(
                            self.client.files.delete, name=uploaded_file.name
                        )
                    except Exception as clean_err:
                        logger.error(f"⚠️ Failed to clean up Files API scene audio: {clean_err}")
        
        # 3. Fallback REST Implementation (Robust Failsafe)
        logger.info(f"🎞️ AI Video Prompter (REST Fallback): Analyzing Scene {scene_id}...")
        prompt = (
            f"You are a professional Hollywood screenwriter, audio designer, and cinematographer. "
            f"I have a scene (Scene ID: {scene_id}) with the following dialogue and character personas:\n\n"
            f"{script_summary}\n\n"
            f"Total Scene Duration: {total_dur:.2f} seconds.\n\n"
            f"Please generate the following in a single JSON response:\n"
            f"1. 'video_prompt': A high-quality cinematic prompt for an AI video generator (like Sora or Runway Gen-3). "
            f"It should describe the visual action, lighting, camera movement, and mood of this specific scene based on the dialogue and scene audio.\n"
            f"2. 'recap': A dramatic narrative recap (storytelling style) of what happens in this scene, written in {target_lang}. "
            f"This should sound like a professional movie recap or audiobook narration.\n"
            f"3. 'emotion_tags': A JSON array of 3-5 emotional keywords describing the emotional progression and mood of the scene (e.g., ['tense', 'suspenseful', 'relieved']).\n\n"
            f"Return ONLY a clean JSON object."
        )
        
        parts = []
        if audio_path and os.path.exists(audio_path):
            try:
                import base64
                with open(audio_path, "rb") as f:
                    b64_audio = base64.b64encode(f.read()).decode("utf-8")
                parts.append({"inlineData": {"mimeType": "audio/wav", "data": b64_audio}})
                logger.info(f"💾 Encoded scene audio inline for REST fallback.")
            except Exception as encode_err:
                logger.error(f"Failed to encode scene audio: {encode_err}")
        parts.append({"text": prompt})
        
        payload = {
            "contents": [{"parts": parts}],
            "generationConfig": {"responseMimeType": "application/json"}
        }
        if self.system_prompt:
            payload["systemInstruction"] = {"parts": [{"text": self.system_prompt}]}
            
        try:
            logger.info(f"📡 Sending request to Gemini for Scene {scene_id}...")
            response = await asyncio.to_thread(
                requests.post, self.url, json=payload, headers={"Content-Type": "application/json"}, timeout=60
            )
            
            if response.status_code != 200:
                logger.error(f"❌ Gemini API Error ({response.status_code}): {response.text}")
                return None, f"API Error: {response.status_code}"
            
            resp_json = response.json()
            if 'candidates' not in resp_json:
                logger.error(f"❌ No candidates in response: {resp_json}")
                return None, "No candidates in response"
                
            raw_text = resp_json['candidates'][0]['content']['parts'][0]['text']
            clean_json = raw_text.strip()
            if clean_json.startswith("```"):
                lines = clean_json.split("\n")
                clean_json = "\n".join([l for l in lines if not l.startswith("```")])
            
            scene_content = json.loads(clean_json)
            logger.info(f"✅ Scene {scene_id} analyzed successfully (REST).")
            return scene_content, "Success"
            
        except json.JSONDecodeError as e:
            logger.error(f"❌ JSON Parse Error: {e}\nRaw Text: {raw_text}")
            return None, "JSON Parse Error"
        except Exception as e:
            logger.error(f"❌ Video Prompter Error: {e}")
            return None, str(e)

    async def translate_batch_async(
        self, 
        lines: List[Tuple[int, str]], 
        source_lang: str = "English", 
        target_lang: str = "Myanmar",
        audio_map: Optional[Dict[int, str]] = None
    ) -> Tuple[Optional[Dict[int, str]], str]:
        if not self.api_key: 
            return None, f"No API Key for {self.vendor}"
        
        batch_text = " ".join([t for _, t in lines])
        tokens = self._estimate_tokens(batch_text)
        
        ok, msg = await self.limiter.check_and_wait(tokens)
        if not ok: return None, msg

        await self._wait_for_global_cooldown()

        logger.info(f"📡 Sending {len(lines)} lines to {self.vendor.upper()} ({self.model_name})...")
        payload, headers = self._build_request(lines, source_lang, target_lang, audio_map)
        
        # Log payload size for multimodal diagnostics
        payload_size = len(json.dumps(payload))
        logger.info(f"📦 Payload Size: {payload_size / 1024:.1f} KB")

        max_retries = 5
        retry_count = 0
        last_error = "Unknown Error"
        while retry_count < max_retries:
            try:
                response = await self._perform_request(payload, headers)
                
                if response.status_code == 429:
                    retry_count += 1
                    last_error = "429 Quota Exceeded"
                    await self._handle_429(retry_count)
                    continue
                
                if response.status_code in (500, 503, 504):
                    retry_count += 1
                    last_error = f"HTTP {response.status_code} Server Error"
                    
                    # GRACEFUL FALLBACK: If Gemini API fails internally due to multimodal audio inlineData limits, strip it and try text-only.
                    if self.vendor == "gemini" and "contents" in payload and isinstance(payload["contents"], list):
                        try:
                            parts = payload["contents"][0].get("parts", [])
                            original_len = len(parts)
                            payload["contents"][0]["parts"] = [p for p in parts if "inlineData" not in p]
                            if len(payload["contents"][0]["parts"]) < original_len:
                                logger.warning(f"⚠️ Stripped multimodal audio from payload due to HTTP {response.status_code}. Retrying as text-only...")
                        except Exception as parse_e:
                            pass
                    
                    await asyncio.sleep(2 ** retry_count)
                    continue
                    
                response.raise_for_status()
                return self._parse_response(response.json(), lines), "Success"
                
            except Exception as e:
                retry_count += 1
                last_error = str(e)
                if retry_count >= max_retries: 
                    return None, f"Max Retries Reached: {last_error}"
                await asyncio.sleep(2 ** retry_count)
                
        return None, f"Max Retries Reached. Last issue: {last_error}"

    async def _wait_for_global_cooldown(self) -> None:
        wait_time = self.global_cooldown - time.time()
        if wait_time > 0:
            logger.info(f"⏳ Global Cooldown: Waiting {wait_time:.1f}s...")
            await asyncio.sleep(wait_time)

    def _build_request(self, lines: List[Tuple[int, str]], source_lang: str, target_lang: str, audio_map: Optional[Dict[int, str]] = None) -> Tuple[dict, dict]:
        parts = []
        
        # 1. Add context-aware audio if available (Gemini 3.1 Multimodal Logic)
        if audio_map and self.vendor == "gemini":
            attached_paths = [path for path in audio_map.values() if path and os.path.exists(path)]
            representative_paths = attached_paths[:2]  # Cap at 2 representative audio references for light reasoning overhead
            logger.info(f"🌉 Multimodal Context: Attaching {len(representative_paths)}/{len(attached_paths)} audio references for general tone mapping.")
            for audio_path in representative_paths:
                with open(audio_path, "rb") as f:
                    b64 = base64.b64encode(f.read()).decode("utf-8")
                parts.append({"inlineData": {"mimeType": "audio/wav", "data": b64}})
        
        # 2. Add text inputs
        input_data = [{"id": i, "text": t} for i, t in lines]
        parts.append({"text": json.dumps(input_data, ensure_ascii=False)})

        if self.system_prompt:
            system_prompt = self.system_prompt
        else:
            system_prompt = (
                f"Role: Professional {source_lang} to {target_lang} translator. \n"
                "STRICT RULES: \n"
                "1. MANDATORY TRANSLATION: You MUST translate the text into natural Myanmar Unicode. \n"
                "2. FORMAT: Return ONLY a raw JSON array of objects with 'id' and 'text'. \n"
                "3. PRESERVE EMOTION: If audio context is provided, analyze the tone, emotion, and pacing to choose the most appropriate Myanmar words."
            )
        
        # Ensure structural rules are appended if custom prompt is used but missing them
        if self.system_prompt and "JSON" not in self.system_prompt.upper():
             system_prompt += "\nReturn ONLY a raw JSON array of objects with 'id' and 'text'."
        
        if self.vendor == "gemini":
            headers = {"Content-Type": "application/json"}
            payload = {
                "contents": [{"parts": parts}],
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "generationConfig": {"response_mime_type": "application/json"}
            }
        elif self.vendor in ("openai", "groq", "deepseek", "xai"):
            payload = {
                "model": self.model_name,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": json.dumps(input_data, ensure_ascii=False)}
                ],
                "response_format": {"type": "json_object"}
            }
        elif self.vendor == "anthropic":
            headers = {"x-api-key": self.api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
            payload = {
                "model": self.model_name, "max_tokens": 4096, "system": system_prompt,
                "messages": [{"role": "user", "content": json.dumps(input_data, ensure_ascii=False)}]
            }
        return payload, headers

    async def _perform_request(self, payload: dict, headers: dict) -> requests.Response:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, lambda: requests.post(self.url, json=payload, headers=headers, timeout=180))

    async def _handle_429(self, retry_count: int) -> None:
        wait_secs = (2 ** retry_count) * 5
        self.global_cooldown = time.time() + wait_secs
        logger.warning(f"⚠️ {self.vendor.upper()} 429 (Quota Exceeded). Backing off {wait_secs}s...")
        await asyncio.sleep(wait_secs)

    def _parse_response(self, result: dict, lines: List[Tuple[int, str]]) -> Dict[int, str]:
        raw_content = ""
        if self.vendor == "gemini":
            raw_content = result["candidates"][0]["content"]["parts"][0]["text"]
        elif self.vendor in ("openai", "groq", "deepseek", "xai"):
            raw_content = result["choices"][0]["message"]["content"]
        elif self.vendor == "anthropic":
            raw_content = result["content"][0]["text"]

        translated_data = json.loads(raw_content)
        if isinstance(translated_data, dict):
            for v in translated_data.values():
                if isinstance(v, list): translated_data = v; break

        output_map = {}
        for item in translated_data:
            cleaned_text = fix_myanmar_punctuation(item["text"])
            cleaned_text = apply_line_breaks(cleaned_text)
            output_map[item["id"]] = cleaned_text
        return output_map

def get_usage_report(db, vendor="gemini"):
    """Returns a formatted report of AI volume usage."""
    if not db: return "DB not connected."
    count, tokens = db.get_daily_usage(vendor)
    return f"📊 **{vendor.upper()} Usage (24h):** {count} Requests | {tokens:,} Tokens"

# --- VTR Logic: Unique Checkpoints ---

def get_checkpoint_path(df):
    """Generates a unique checkpoint path based on the SRT content."""
    # Hash the first 5 lines of text to create a unique ID for this specific file
    sample_text = "".join(df["Text"].head(5).astype(str))
    file_hash = hashlib.md5(sample_text.encode()).hexdigest()[:10]
    return f".checkpoint_{file_hash}.json"

def load_checkpoint(path):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f: return json.load(f)
        except: return {}
    return {}

def save_checkpoint(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# --- VTR Logic: Orchestration ---

async def auto_translate_srt(current_df, api_key=None, batch_size=30, max_concurrent=2, rate_limit_config=None, db=None, audio_map=None):
    logger.info("📡 Translation Job Started (VTR Full-Intelligence Mode)")
    if audio_map is None:
        audio_map = {}
    
    # RPM is managed by the AITranslator's internal RateLimiter.
    # No need for manual artificial delays here.
    config = rate_limit_config or {"rpm": 15, "vendor": "gemini"}
    rpm = config.get("rpm", 15)
    
    vendor = config.get("vendor", "gemini")
    translator = AITranslator(api_key if api_key and api_key.strip() else None, vendor=vendor, rate_config=config, db=db)
    if not translator.api_key:
        logger.error(f"❌ Missing API Key for {vendor.upper()}. Translation aborted.")
        return current_df, f"❌ Please provide a {vendor.upper()} API Key or set it in .env."

    # --- Use Unique Checkpoint Path ---
    checkpoint_path = get_checkpoint_path(current_df)
    checkpoint = load_checkpoint(checkpoint_path)
    translated_map = {int(k): v for k, v in checkpoint.items()}
    
    all_lines = []
    for i, row in current_df.iterrows():
        if i in translated_map:
            current_df.at[i, "Text"] = translated_map[i]
            continue
        all_lines.append((i, str(row["Text"])))
    
    if not all_lines:
        logger.info("♻️ All lines recovered from unique checkpoint.")
        current_df = fix_scrolling_subtitles(current_df)
        return current_df, "✅ Already translated (recovered from unique checkpoint)."

    semaphore = asyncio.Semaphore(max_concurrent)
    async def process_batch(batch, i, total_batches):
        async with semaphore:
            logger.info(f"🌍 Translating Batch {i+1}/{total_batches}...")
            res, status = await translator.translate_batch_async(batch, audio_map=audio_map)
            if res:
                logger.info(f"✅ Batch {i+1} Success ({len(res)} lines).")
            else:
                logger.error(f"❌ Batch {i+1} Failed: {status}")
            return res

    batches = [all_lines[i : i + batch_size] for i in range(0, len(all_lines), batch_size)]
    logger.info(f"📦 Processing {len(batches)} batches (RPM Limit: {rpm}, Checkpoint: {checkpoint_path})")
    
    tasks = [process_batch(b, i, len(batches)) for i, b in enumerate(batches)]
    results = await asyncio.gather(*tasks)
    
    for res in results:
        if res:
            translated_map.update(res)
            save_checkpoint(checkpoint_path, translated_map)
            for i, text in res.items():
                current_df.at[i, "Text"] = text
    
    # Final Scrolling Optimization
    current_df = fix_scrolling_subtitles(current_df)
    
    if len(translated_map) >= len(current_df):
        if os.path.exists(checkpoint_path): os.remove(checkpoint_path)
        logger.info(f"🏁 Translation complete. Checkpoint {checkpoint_path} cleaned.")

    return current_df, f"✅ Done. Translated {len(translated_map)} lines."
