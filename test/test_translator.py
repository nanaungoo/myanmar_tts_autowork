import asyncio
import os
import sqlite3
import json

class DummyDB:
    def get_daily_usage(self, vendor): return 0, 0
    def log_ai_usage(self, vendor, model, tokens): pass
    def get_setting(self, key): return None

# Mock config
config = {"vendor": "gemini", "model": "gemini-3.1-flash-lite", "rpm": 15, "tpm": 1000000, "rpd": 1500}

from tts_translator import AITranslator
import tts_translator
tts_translator.logger.setLevel(tts_translator.logging.DEBUG)

async def main():
    db = DummyDB()
    # Inject API key from .env
    key = ""
    vtr_env = "/home/nanaungoo/project/vtr/.env"
    if os.path.exists(vtr_env):
        with open(vtr_env, "r") as f:
            for line in f:
                if "GEMINI_API_KEY=" in line and not line.strip().startswith("#"):
                    key = line.split("=")[1].strip()
                    break
    
    translator = AITranslator(api_key=key, rate_config=config, db=db)
    
    # Test lines
    lines = [(0, "Hello"), (1, "World")]
    
    res, status = await translator.translate_batch_async(lines)
    print("RES:", res)
    print("STATUS:", status)

asyncio.run(main())
