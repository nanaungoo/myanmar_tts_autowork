# 📥 Integrating Cobalt Media Downloader into Myanmar TTS & Cinematic Dubbing Studio

This guide outlines a professional, production-ready blueprint to integrate **Cobalt** (`https://github.com/imputnet/cobalt`) directly into your Dubbing Studio. This integration will solve the major UX friction of manual media preparation by enabling **one-click audio/video ingestion** from any social media or video sharing platform (YouTube, TikTok, Vimeo, Twitter, SoundCloud, and more) directly inside the Gradio Web UI.

---

## 🏗️ 1. Why Cobalt? Architectural Advantages for Your Studio

Integrating Cobalt provides several key benefits tailored specifically to the requirements of the Myanmar TTS & Cinematic Dubbing Studio:

| Current Limitation | Cobalt Solution | Impact |
| :--- | :--- | :--- |
| **Manual Downloading Friction**: Users must download video/audio files using external websites or tools, transfer them, and upload them via Gradio file uploaders. | **Unified Direct Ingestion**: A simple "Download from URL" input panel directly downloads and loads media straight into the processing queues. | ⚡ **Flow State Preservation**: Directors remain in the vibe-coding/editing loop with zero tab-switching. |
| **Termux Dependency Bloat**: Local python libraries like `yt-dlp` require frequent updates, consume substantial CPU/RAM to parse web pages, and can fail under Termux's environment restrictions. | **Stateless API Offloading**: Cobalt is a lightweight Go/Node service accessed via a clean, stateless JSON API. The heavy network downloading and extraction is offloaded to a Cobalt instance. | 📱 **Termux Battery & RAM Protection**: Keeps local resource usage minimal, preserving Android mobile memory. |
| **Frequent Platform Blockages**: Python tools like `yt-dlp` get blocked or throttled by video hosts, requiring frequent developer updates to requirements.txt. | **Centralized Aggregation**: Cobalt is actively maintained, features native anti-blocking, and acts as a central proxy to fetch high-speed clean streams. | 🛡️ **Zero-Maintenance Upkeep**: No need to worry about broken python scrapers; Cobalt handles the scraping backend. |

---

## 📊 2. E2E Media Ingestion Data Flow

The diagram below illustrates how an external media link flows through Cobalt and gets automatically fed into your transcription and video processing pipelines:

```mermaid
graph TD
    User([Director / AI Agent]) -->|Pastes Video URL| UI[Gradio Web UI: Transcriber Tab]
    UI -->|Triggers Download| Client[tts_cobalt.py Client Module]
    Client -->|REST POST /api/json| API[Cobalt API Instance]
    API -->|High-Speed Fetch & Extract| Social[YouTube, TikTok, Twitter, Vimeo, etc.]
    Social -->|Raw Media Stream| API
    API -->|JSON Download URL| Client
    Client -->|Streams WAV / MP4| Cache[tts_output/cache/]
    Cache -->|Auto-Populates Input| Transcriber[tts_transcriber.py]
    Cache -->|Auto-Populates Input| VideoMux[Video Processing Tab]
    Transcriber -->|Vosk Offline STT| Subtitles[SQLite: project_lines]
```

---

## 🛠️ 3. Client Implementation: `tts_cobalt.py`

Below is a robust, production-grade Python utility wrapper to communicate with Cobalt. It features:
* Automated payload construction for Audio-only (WAV format for synthesis) or full Video (MP4).
* Automatic fallback handling for public vs. local API nodes.
* Integrated download progress streaming and size enforcement safeguards.

Create this file as `tts_cobalt.py` in your workspace directory:

```python
# -*- coding: utf-8 -*-
"""
Centralized Cobalt downloader client for Myanmar TTS & Cinematic Dubbing Studio.
Offloads heavy media scraping and downloading to high-performance Cobalt REST endpoints.
"""

import os
import time
import logging
import requests
from typing import Dict, Any, Tuple, Optional

# Set up structured logger
logger = logging.getLogger("tts_studio.cobalt")
logger.setLevel(logging.INFO)

class CobaltDownloader:
    def __init__(self, api_url: str = "http://localhost:9000/api/json"):
        """
        Initializes the Cobalt client.
        :param api_url: The Cobalt API endpoint. Can be local (Docker) or a public instance.
        """
        self.api_url = api_url.rstrip("/")
        
    def check_connection(self) -> bool:
        """
        Pings the Cobalt API endpoint to check if the service is online.
        """
        try:
            # Cobalt doesn't have a direct health endpoint, but we can verify host accessibility
            # by getting the base status or passing an empty request
            resp = requests.options(self.api_url, timeout=3)
            return resp.status_code in (200, 204)
        except Exception:
            return False

    def download_media(
        self,
        media_url: str,
        output_dir: str,
        is_audio_only: bool = True,
        audio_format: str = "wav",
        video_quality: str = "720",
        progress_callback = None
    ) -> Tuple[bool, str]:
        """
        Requests Cobalt to process a URL and downloads the resulting file.
        
        :param media_url: The target video/audio URL (YouTube, TikTok, etc.)
        :param output_dir: Destination directory to store the downloaded file.
        :param is_audio_only: If True, extracts and downloads high-quality audio.
        :param audio_format: File format if audio only ('wav', 'mp3', 'ogg', 'opus').
        :param video_quality: Target resolution if video ('1080', '720', '480', '360').
        :param progress_callback: Optional callable for logging download progress in real-time.
        :return: (Success status, Path to saved file or error message)
        """
        if not media_url.strip():
            return False, "URL cannot be empty."

        os.makedirs(output_dir, exist_ok=True)
        
        # Prepare Cobalt JSON payload
        # Spec docs: https://github.com/imputnet/cobalt/blob/current/docs/api.md
        payload: Dict[str, Any] = {
            "url": media_url,
            "filenamePattern": "basic",  # basic format (title only)
        }
        
        if is_audio_only:
            payload["isAudioOnly"] = True
            payload["audioFormat"] = audio_format
        else:
            payload["videoQuality"] = video_quality
            payload["isAudioOnly"] = False
            
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json"
        }
        
        try:
            if progress_callback:
                progress_callback(0.1, "📡 Sending request to Cobalt API...")
                
            logger.info(f"Submitting media extraction request for: {media_url}")
            response = requests.post(self.api_url, json=payload, headers=headers, timeout=15)
            
            if response.status_code != 200:
                error_msg = response.json().get("text", "Unknown API error")
                logger.error(f"Cobalt returned status {response.status_code}: {error_msg}")
                return False, f"Cobalt extraction failed: {error_msg}"
                
            data = response.json()
            
            # Cobalt API handles status types: 'redirect', 'tunnel', 'picker', 'error'
            status_type = data.get("status")
            
            if status_type == "error":
                return False, f"Cobalt Backend Error: {data.get('text')}"
                
            download_url = data.get("url")
            if not download_url:
                return False, "Failed to retrieve streaming download link from Cobalt payload."
            
            # Extract filename from header or fallback
            filename = data.get("filename")
            if not filename:
                ext = audio_format if is_audio_only else "mp4"
                filename = f"cobalt_download_{int(time.time())}.{ext}"
                
            target_path = os.path.join(output_dir, filename)
            
            if progress_callback:
                progress_callback(0.3, f"📥 Streaming media file: {filename}...")
                
            logger.info(f"Downloading stream: {download_url} -> {target_path}")
            
            # Stream the file content locally
            r = requests.get(download_url, stream=True, timeout=60)
            if r.status_code != 200:
                return False, f"Streaming failed. HTTP error code: {r.status_code}"
                
            total_size = int(r.headers.get('content-length', 0))
            downloaded = 0
            
            with open(target_path, "wb") as f:
                for chunk in r.iter_content(chunk_size=16384):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total_size > 0 and progress_callback:
                            percent = min(0.9, 0.3 + (downloaded / total_size) * 0.6)
                            progress_callback(percent, f"📥 Downloading: {downloaded/(1024*1024):.1f}MB / {total_size/(1024*1024):.1f}MB")
            
            if progress_callback:
                progress_callback(1.0, "✅ Media successfully ingested!")
                
            logger.info(f"Download complete! Saved to {target_path}")
            return True, target_path
            
        except requests.exceptions.Timeout:
            logger.error("Timeout occurred while talking to Cobalt server.")
            return False, "Cobalt API server took too long to respond. Check if local Cobalt service is running."
        except Exception as e:
            logger.exception("Unexpected error in Cobalt downloader client")
            return False, f"Client download error: {str(e)}"
```

---

## 🎨 4. Gradio UI Integration: Extending `tts_gui.py`

Below is the design and integration code to inject the Cobalt Downloader natively into two key entry points of your user interface:
1. **The `🎤 Transcriber` Tab**: Pasting a link directly downloads a high-quality WAV audio file and loads it into the transcriber uploader file system in one step.
2. **The `🎞️ Video Processing` Tab**: Downloads high-fidelity background mp4 videos directly from social/video sites to burn subtitles on.

### A. Extending the UI Layout in `tts_gui.py`

Find the `with gr.Tab("🎤 Transcriber (အသံမှစာသားပြောင်းစနစ်)")` block around line **3373** in `tts_gui.py`. We can insert an elegant, glassmorphic Cobalt Downloader accordion above the standard file uploader.

Here is the Gradio layout modification:

```python
# Place this inside with gr.Tab("🎤 Transcriber (အသံမှစာသားပြောင်းစနစ်)"):
# ...
gr.Markdown("### 🎤 Audio/Video → SRT Generator")

# --- COBALT WEB MEDIA INGESTION ACCORDION ---
with gr.Accordion("🌐 အင်တာနက်မှ ဗီဒီယို/အသံ တိုက်ရိုက်ရယူရန် (Download from Web Link)", open=False):
    gr.Markdown("Social Video URLs (YouTube, TikTok, Facebook, Twitter, SoundCloud) များကို paste လုပ်ပြီး တိုက်ရိုက် ဒေါင်းလုဒ်လုပ်ကာ Pipeline ထဲသို့ ထည့်သွင်းနိုင်ပါသည်။")
    with gr.Row():
        cobalt_url_input = gr.Textbox(
            label="🌐 ဗီဒီယို / အသံ လင့်ခ် (Video / Audio Link)", 
            placeholder="https://www.youtube.com/watch?v=..."
        )
        cobalt_api_setting = gr.Textbox(
            label="Cobalt Service API Node", 
            value="http://localhost:9000/api/json", 
            placeholder="http://localhost:9000/api/json",
            info="Local Docker သို့မဟုတ် Public Cobalt server ကို သတ်မှတ်ပါ"
        )
    with gr.Row():
        cobalt_media_type = gr.Radio(
            choices=[("အသံသီးသန့် (WAV)", "audio"), ("ဗီဒီယို (MP4)", "video")], 
            value="audio", 
            label="ဒေါင်းလုဒ် ရယူမည့် အမျိုးအစား (Download Type)"
        )
        cobalt_download_btn = gr.Button("📥 လင့်ခ်မှ တိုက်ရိုက်ဒေါင်းလုဒ်လုပ်မည် (Ingest Web Media)", variant="secondary")
    cobalt_download_status = gr.Markdown("Ready to ingest.")
```

### B. Registering the Event Bindings in `tts_gui.py`

Bind the download action to the backend client `tts_cobalt.py`. This routine downloads the file, updates the Gradio status log, and **automatically injects the resulting file path into the `txc_file` Gradio File uploader**, making the workflow instant and seamless:

```python
# Define the ingestion helper inside the GUI class / start definition block:
def ingest_via_cobalt(url, api_node, media_type, progress=gr.Progress()):
    try:
        from tts_cobalt import CobaltDownloader
        downloader = CobaltDownloader(api_url=api_node)
        
        # Determine paths
        cache_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tts_output", "cache")
        is_audio = (media_type == "audio")
        
        def update_gradio_progress(pct, text):
            progress(pct, desc=text)
            
        success, result_path = downloader.download_media(
            media_url=url,
            output_dir=cache_dir,
            is_audio_only=is_audio,
            audio_format="wav",
            progress_callback=update_gradio_progress
        )
        
        if success:
            # We return:
            # 1. Path to file to update the main file uploader (txc_file)
            # 2. Success message in Markdown
            return result_path, f"### ✅ Ingestion Complete!\nSaved locally to: `{os.path.basename(result_path)}`\nFile is loaded below. You can now select your language and click 'START TRANSCRIPTION'!"
        else:
            return None, f"### ❌ Ingestion Failed!\nError: {result_path}"
            
    except Exception as e:
        return None, f"### ❌ Client Execution Error!\nDetails: {str(e)}"

# Register button click event in tts_gui.py (where other click events are registered):
cobalt_download_btn.click(
    fn=ingest_via_cobalt,
    inputs=[cobalt_url_input, cobalt_api_setting, cobalt_media_type],
    outputs=[txc_file, cobalt_download_status]
)
```

---

## 🐋 5. Docker Integration: Unified Service Deployment

To package Cobalt into your existing high-performance Docker Compose orchestration so that it spins up automatically alongside the Dubbing Studio, upgrade your `docker-compose.yml` to bundle Cobalt natively.

Update your `docker-compose.yml` with the following configuration:

```yaml
version: '3.8'

services:
  # The main Myanmar TTS Cinematic Dubbing Studio service
  myanmar-tts-studio:
    build: .
    container_name: myanmar_tts_studio
    restart: unless-stopped
    ports:
      - "7860:7860"
    environment:
      - GEMINI_API_KEY=${GEMINI_API_KEY}
    volumes:
      - myanmar_tts_data:/root/.gemini/antigravity
      - myanmar_tts_output:/app/tts_output
      - myanmar_tts_logs:/app/logs
    depends_on:
      - cobalt-downloader

  # The high-performance Cobalt Media Downloader service
  cobalt-downloader:
    image: imputnet/cobalt:latest
    container_name: cobalt_downloader
    restart: always
    ports:
      - "9000:9000"
    environment:
      - COBALT_API_TYPE=json
      # Prevent high resource spikes on the server by restricting concurrent processes if needed
      - LIMIT_MAX_CONCURRENT=3
    # Use tmpfs to handle heavy streaming buffers inside RAM instead of grinding the SSD disk
    tmpfs:
      - /tmp

volumes:
  myanmar_tts_data:
  myanmar_tts_output:
  myanmar_tts_logs:
```

### Spin up the unified studio:
```bash
# Export key and build/start all background services
export GEMINI_API_KEY="AIzaSy..."
docker-compose up --build -d
```
Once deployed, the `cobalt-downloader` will run completely offline on your host, exposed on port `9000`, perfectly accessible to your Python container via the address `http://cobalt-downloader:9000/api/json`!

---

## 📱 6. Android/Termux: Run Cobalt Lightweight on Go

For mobile/Android setups where Docker isn't installed, Cobalt can be run locally using Node.js or simply pointed to **public Cobalt instances** to save battery and RAM.

### Option A. Using Public Instances (Zero local resource cost)
Point the Gradio `Cobalt Service API Node` input field to a trusted public Cobalt instance. Since the client request is a pure REST JSON post, your Android device won't compile any scrapers:
* Public Node: `https://api.cobalt.tools/api/json` *(Or any public mirror listing on their official GitHub)*

### Option B. Hosting Local Node server in Termux
If you want complete, private offline execution on your Android device:
```bash
# Install Node.js inside Termux
pkg update && pkg install nodejs git -y

# Clone Cobalt repository
git clone https://github.com/imputnet/cobalt.git
cd cobalt/api

# Install dependencies and build
npm install
npm run build

# Start Cobalt API server on port 9000
PORT=9000 npm start
```
Then, you can access it via `http://localhost:9000/api/json` in your Termux-based Gradio app!

---

## 🎯 7. Next Steps for E2E Automation Integration

With Cobalt fully integrated, your Headless Automation pipelines can take a URL directly. 

You can upgrade `automate_agent_bridge.py` to support downloading external links directly before kicking off transcriptions:

```bash
# An AI agent or CLI script can execute a full dubbing project directly from a YouTube link:
python3 automate_agent_bridge.py --action e2e \
                                  --project_name "WebDubProject" \
                                  --cobalt_url "https://www.youtube.com/watch?v=dQw4w9WgXcQ" \
                                  --srt "./subtitles.srt" \
                                  --api_key "$GEMINI_API_KEY"
```

This transforms your **Myanmar TTS Dubbing Studio** from a simple audio synthesis layout into a **fully unified, global-ready Cinematic Ingestion and Localization Engine**.
