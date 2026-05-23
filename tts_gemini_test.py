
import os
import json
import base64
import requests
import logging
from tts_utils import write_wav

# Setup Logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

def test_gemini_multimodal_tts():
    """
    Prototype for testing Gemini 3.1 Flash TTS (Cinematic Myanmar Synthesis).
    Uses the AUDIO response modality to generate expressive speech.
    """
    
    # 1. Configuration
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        logger.error("❌ GEMINI_API_KEY not found in environment variables.")
        return

    model_id = "gemini-3.1-flash-tts-preview"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent?key={api_key}"
    
    # 2. Test Content (Myanmar Unicode)
    # Testing expressive narration capability
    myanmar_text = "မြန်မာနိုင်ငံရဲ့ သဘာဝအလှတရားတွေဟာ တကယ့်ကို ရင်သပ်ရှုမောစရာ ကောင်းလှပါတယ်။ ရှေးဟောင်းစေတီပုထိုးတွေနဲ့ သာယာလှပတဲ့ တောင်တန်းတွေက ကျွန်တော်တို့ရဲ့ ဂုဏ်ယူစရာတွေပေါ့။"
    
    # 3. Payload with AUDIO Modality and Style Control
    # Using 'Kore' as the base voice, but adding descriptive style prompts
    payload = {
        "contents": [{
            "parts": [{
                "text": (
                    "Say the following Myanmar text in a warm, cinematic, and slightly emotional narrator tone. "
                    "Speak at a natural, reflective pace, suitable for a documentary. "
                    f"Text: {myanmar_text}"
                )
            }]
        }],
        "generationConfig": {
            "response_modalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {
                        "voiceName": "Kore" # Default expressive voice
                    }
                }
            }
        }
    }

    logger.info(f"📡 Sending request to {model_id}...")
    
    try:
        response = requests.post(url, json=payload, headers={"Content-Type": "application/json"}, timeout=60)
        response.raise_for_status()
        result = response.json()
        
        # 4. Extract Audio Data
        # Response structure: candidates -> content -> parts -> inlineData -> data (base64)
        if "candidates" in result and result["candidates"]:
            part = result["candidates"][0]["content"]["parts"][0]
            if "inlineData" in part:
                audio_base64 = part["inlineData"]["data"]
                audio_bytes = base64.b64decode(audio_base64)
                
                # 5. Save Output (Gemini TTS outputs 24kHz PCM by default)
                output_file = "gemini_myanmar_test.wav"
                write_wav(output_file, audio_bytes, sample_rate=24000)
                
                logger.info(f"✅ Success! Audio saved to: {output_file}")
                logger.info(f"🔊 Sample Rate: 24,000 Hz")
                logger.info(f"📝 Text used: {myanmar_text}")
            else:
                logger.error("❌ No audio data found in the response parts.")
                logger.debug(f"Response: {json.dumps(result, indent=2)}")
        else:
            logger.error("❌ No candidates found in the response.")
            logger.debug(f"Response: {json.dumps(result, indent=2)}")
            
    except Exception as e:
        logger.error(f"❌ API Request failed: {e}")
        if hasattr(e, 'response') and e.response is not None:
            logger.error(f"Server Response: {e.response.text}")

if __name__ == "__main__":
    test_gemini_multimodal_tts()
