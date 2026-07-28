import json

payload = {
    "contents": [{"parts": [
        {"inlineData": {"mimeType": "audio/wav", "data": "abc"}},
        {"inlineData": {"mimeType": "audio/wav", "data": "def"}},
        {"text": "[{\"id\": 0, \"text\": \"Hello\"}]"}
    ]}]
}

parts = payload["contents"][0]["parts"]
original_len = len(parts)
payload["contents"][0]["parts"] = [p for p in parts if "inlineData" not in p]
if len(payload["contents"][0]["parts"]) < original_len:
    print("Stripped audio!")
print(json.dumps(payload, indent=2))
