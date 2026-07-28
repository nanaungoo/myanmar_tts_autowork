import os
import requests

api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    from dotenv import load_dotenv
    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")

if not api_key:
    print("NO API KEY")
else:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-lite:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": "Hello, how are you?"}]}],
    }
    try:
        r = requests.post(url, json=payload)
        print("STATUS:", r.status_code)
        print("RESPONSE:", r.text[:200])
    except Exception as e:
        print("ERROR:", type(e), e)
