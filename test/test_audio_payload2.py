import asyncio
import os
import sqlite3
import json
import base64

class DummyDB:
    def get_daily_usage(self, vendor): return 0, 0
    def log_ai_usage(self, vendor, model, tokens): pass
    def get_setting(self, key): return None

config = {"vendor": "gemini", "model": "gemini-3.1-flash-lite", "rpm": 15, "tpm": 1000000, "rpd": 1500}

from tts_translator import AITranslator
import requests

conn = sqlite3.connect('/home/nanaungoo/.myanmar_tts.db')
cursor = conn.cursor()
cursor.execute("SELECT line_index, text, ref_audio FROM project_lines WHERE project_id=112 AND tab_context='base' ORDER BY line_index LIMIT 20")
rows = cursor.fetchall()
lines = [(row[0], row[1]) for row in rows]
audio_map = {row[0]: row[2] for row in rows if row[2]}

key = ""
vtr_env = "/home/nanaungoo/project/vtr/.env"
if os.path.exists(vtr_env):
    with open(vtr_env, "r") as f:
        for line in f:
            if "GEMINI_API_KEY=" in line and not line.strip().startswith("#"):
                key = line.split("=")[1].strip()
                break

translator = AITranslator(api_key=key, rate_config=config, db=DummyDB())

parts = []
attached_paths = [path for path in audio_map.values() if path and os.path.exists(path)]
representative_paths = attached_paths[:2]
for audio_path in representative_paths:
    with open(audio_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")
    parts.append({"inlineData": {"mimeType": "audio/wav", "data": b64}})

input_data = [{"id": i, "text": t} for i, t in lines]
parts.append({"text": json.dumps(input_data, ensure_ascii=False)})

system_prompt = "Role: Professional English to Myanmar translator. \nSTRICT RULES: \n1. MANDATORY TRANSLATION: You MUST translate the text into natural Myanmar Unicode. \n2. FORMAT: Return ONLY a raw JSON array of objects with 'id' and 'text'. \n3. PRESERVE EMOTION: If audio context is provided, analyze the tone, emotion, and pacing to choose the most appropriate Myanmar words."

# Test 1: with responseMimeType
payload1 = {
    "contents": [{"parts": parts}],
    "systemInstruction": {"parts": [{"text": system_prompt}]},
    "generationConfig": {"responseMimeType": "application/json"}
}
headers = {"Content-Type": "application/json"}

r1 = requests.post(translator.url, json=payload1, headers=headers)
print("TEST 1 STATUS:", r1.status_code)
if r1.status_code != 200:
    print(r1.text[:500])

# Test 2: without generationConfig entirely
payload2 = {
    "contents": [{"parts": parts}],
    "systemInstruction": {"parts": [{"text": system_prompt}]}
}
r2 = requests.post(translator.url, json=payload2, headers=headers)
print("TEST 2 STATUS:", r2.status_code)
if r2.status_code != 200:
    print(r2.text[:500])
