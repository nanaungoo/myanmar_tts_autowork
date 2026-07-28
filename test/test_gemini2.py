import os
import requests

key = ""
vtr_env = "/home/nanaungoo/project/vtr/.env"
if os.path.exists(vtr_env):
    with open(vtr_env, "r") as f:
        for line in f:
            if "GEMINI_API_KEY=" in line and not line.strip().startswith("#"):
                key = line.split("=")[1].strip()
                break

if not key:
    print("NO API KEY")
else:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-lite:generateContent?key={key}"
    payload = {
        "contents": [{"parts": [{"text": "Hello, how are you?"}]}],
    }
    try:
        r = requests.post(url, json=payload, timeout=5)
        print("STATUS:", r.status_code)
        print("RESPONSE:", r.text[:200])
    except Exception as e:
        print("ERROR:", type(e), e)
