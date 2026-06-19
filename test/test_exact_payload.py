import requests
import json
import os

key = ""
vtr_env = "/home/nanaungoo/project/vtr/.env"
with open(vtr_env, "r") as f:
    for line in f:
        if "GEMINI_API_KEY=" in line and not line.strip().startswith("#"):
            key = line.split("=")[1].strip()

url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-lite:generateContent?key={key}"

parts = [{"text": json.dumps([{"id": 0, "text": "Hello"}])}]
system_prompt = "Role: Translator."

payload = {
    "contents": [{"parts": parts}],
    "systemInstruction": {"parts": [{"text": system_prompt}]},
    "generationConfig": {"response_mime_type": "application/json"}
}

r = requests.post(url, json=payload)
print("STATUS:", r.status_code)
print("RESPONSE:", r.text[:200])
