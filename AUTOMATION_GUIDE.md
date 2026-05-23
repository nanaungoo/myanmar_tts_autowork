# 🤖 Myanmar TTS & Cinematic Dubbing Studio: Headless AI-Agent Automation Guide

This guide details the E2E architecture, configurations, and deployment strategies designed to let automated AI software agents (like **Open Claw**, **browser runners**, **CI/CD loops**, or **remote REST triggers**) control the Cinematic Dubbing Studio with **zero human intervention**.

---

## 🏗️ 1. Containerization & Orchestration (Docker)

To deploy the entire environment (including PyTorch, FFmpeg, Vosk models, MMS weights, and espeak-ng) in a single command, use Docker:

### Build & Start Services
```bash
# Set your Gemini key credential in your environment
export GEMINI_API_KEY="AIzaSy..."

# Build and start container headlessly in the background
docker-compose up --build -d
```

### Volume Mounts Single Source of Truth
*   `myanmar_tts_data`: Contains downloaded MMS model files and the `.myanmar_tts.db` database file.
*   `myanmar_tts_output`: Target directory for generated segment audio tracks and mastered timeline WAV files.
*   `myanmar_tts_logs`: Live server log telemetry.

---

## 📡 2. Public Secure Tunneling (Cloudflare Free Service)

If your automated AI agent runs in the cloud (e.g., Hugging Face Spaces, GitHub Actions) and needs to control a local Ubuntu or Termux server, you can expose the local server safely without port-forwarding:

```bash
# Make the Cloudflare launcher script executable
chmod +x cloudflare_tunnel_setup.sh

# Start the tunnel
./cloudflare_tunnel_setup.sh
```
This generates a temporary public domain (e.g., `https://xxxx.trycloudflare.com`) that handles WebSocket streams and HTTP POST requests natively.

---

## 🚀 3. Headless E2E CLI Automation Bridge (`automate_agent_bridge.py`)

AI agents can bypass the Web UI entirely by calling the programmatic CLI automation bridge. This minimizes resource overhead and eliminates UI element navigation errors.

### Complete E2E Narration Dubbing
Translates subtitles, calls Gemini Live WebSockets for prosody-cloned synthesis, performs post-processing alignment, and compiles the master timeline:
```bash
python3 automate_agent_bridge.py --action e2e \
                                  --project_name "AgentProduction" \
                                  --source_audio "./original_narrator.wav" \
                                  --srt "./timeline.srt" \
                                  --api_key "$GEMINI_API_KEY"
```

### Contextual Translation Only
```bash
python3 automate_agent_bridge.py --action translate \
                                  --project_name "AgentTranslation" \
                                  --srt "./timeline.srt"
```

### Selective Timeline Synthesis
```bash
python3 automate_agent_bridge.py --action synthesis \
                                  --project_id 1 \
                                  --source_audio "./original_narrator.wav"
```

### Timeline mastering & back track mixing
```bash
python3 automate_agent_bridge.py --action compile \
                                  --project_id 1 \
                                  --bgm "./background_instrumental.mp3" \
                                  --bgm_vol 0.15
```

---

## 🕵️ 4. Headless UI Automation (Puppeteer)

For AI agents that operate via browser control (like Open Claw's browser sub-agent or custom Puppeteer actions), use the Node driver script:

### Installation
```bash
npm install puppeteer
```

### Execute Headless Control Flow
```bash
node puppeteer_agent_driver.js --url "http://localhost:7860" --srt "./subtitles.srt"
```
The Puppeteer script handles:
1. Navigating headlessly to the workspace URL.
2. Dropping the `.srt` track into the active file uploader.
3. Clicking and switching to the AI-Auto tab.
4. Simulating button actions and saving full-page state screenshots.

---

## 📥 5. Media Downloading Integration (Cobalt Integration)

For dubbing workflows that ingest source media files from social video platforms (YouTube, Vimeo, etc.), automated agents can leverage **Cobalt** (`https://github.com/imputnet/cobalt`), a free high-performance media downloader, to fetch raw tracks before triggering dubbing pipelines.

### Docker Cobalt Setup
Start a local Cobalt instance:
```bash
docker run -d -p 9000:9000 --restart always -e COBALT_API_TYPE=json imputnet/cobalt
```

### Agent Audio Extraction Routine
An AI agent can download and extract audio from any web video in Python:
```python
import requests
import os

def download_audio_via_cobalt(video_url: str, cobalt_api_url: str = "http://localhost:9000/api/json") -> str:
    payload = {
        "url": video_url,
        "isAudioOnly": True,
        "audioFormat": "wav",
        "filenamePattern": "basic"
    }
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json"
    }
    
    response = requests.post(cobalt_api_url, json=payload, headers=headers)
    if response.status_code != 200:
        raise Exception(f"Cobalt download failed: {response.text}")
        
    data = response.json()
    download_url = data.get("url")
    if not download_url:
        raise Exception("Failed to retrieve download link from Cobalt payload.")
        
    # Download the WAV file
    output_path = "source_audio.wav"
    r = requests.get(download_url, stream=True)
    with open(output_path, "wb") as f:
        for chunk in r.iter_content(chunk_size=8192):
            f.write(chunk)
            
    return os.path.abspath(output_path)
```
After download, the agent passes `source_audio.wav` directly into `automate_agent_bridge.py` for automated E2E dubbing.
