import asyncio
import os
import sqlite3
import json

class DummyDB:
    def get_daily_usage(self, vendor): return 0, 0
    def log_ai_usage(self, vendor, model, tokens): pass
    def get_setting(self, key): return None

config = {"vendor": "gemini", "model": "gemini-3.1-flash-lite", "rpm": 15, "tpm": 1000000, "rpd": 1500}

from tts_translator import AITranslator
import tts_translator
import requests
tts_translator.logger.setLevel(tts_translator.logging.DEBUG)

# Get the lines from the database
conn = sqlite3.connect('/home/nanaungoo/.myanmar_tts.db')
cursor = conn.cursor()
cursor.execute("SELECT line_index, text FROM project_lines WHERE project_id=112 AND tab_context='base' ORDER BY line_index LIMIT 20")
rows = cursor.fetchall()
lines = [(row[0], row[1]) for row in rows]

key = ""
vtr_env = "/home/nanaungoo/project/vtr/.env"
if os.path.exists(vtr_env):
    with open(vtr_env, "r") as f:
        for line in f:
            if "GEMINI_API_KEY=" in line and not line.strip().startswith("#"):
                key = line.split("=")[1].strip()
                break

translator = AITranslator(api_key=key, rate_config=config, db=DummyDB())

payload, headers = translator._build_request(lines, "English", "Myanmar")
print("PAYLOAD SIZE:", len(json.dumps(payload)))

r = requests.post(translator.url, json=payload, headers=headers)
print("STATUS:", r.status_code)
try:
    print("RESPONSE:", r.json())
except:
    print("RAW TEXT:", r.text[:500])

