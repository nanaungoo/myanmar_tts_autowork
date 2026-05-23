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
    def __init__(self, api_url: str = "https://api.dl.woof.monster"):
        """
        Initializes the Cobalt client.
        :param api_url: The Cobalt API endpoint. Can be local (Docker) or a public instance.
        """
        self.api_url = api_url.rstrip("/")
        
    def check_connection(self) -> bool:
        """
        Pings the Cobalt API endpoint to check if the service is online.
        """
        # Try getting the root or options
        try:
            resp = requests.get(self.api_url, timeout=3)
            if resp.status_code in (200, 204, 405):  # 405 is fine since POST might be required
                return True
        except Exception:
            pass
            
        try:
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
        
        # Define strict version-specific payloads to prevent "error.api.invalid_body"
        def make_v10_payload() -> Dict[str, Any]:
            p = {
                "url": media_url,
                "filenameStyle": "basic"
            }
            if is_audio_only:
                p["downloadMode"] = "audio"
                p["audioFormat"] = audio_format
            else:
                p["downloadMode"] = "auto"
                p["videoQuality"] = video_quality
            return p

        def make_v7_payload() -> Dict[str, Any]:
            p = {
                "url": media_url,
                "filenamePattern": "basic"
            }
            if is_audio_only:
                p["isAudioOnly"] = True
                p["audioFormat"] = audio_format
            else:
                p["isAudioOnly"] = False
                p["videoQuality"] = video_quality
            return p
            
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json"
        }
        
        # Build trial combinations: list of tuples (target_url, payload_type)
        trials = []
        if self.api_url.endswith("/api/json"):
            root_url = self.api_url[:-9]
            if not root_url or root_url == "http://" or root_url == "https://":
                root_url = self.api_url
            
            # Modern root (v10) is prioritized
            trials.append((root_url, "v10"))
            # Legacy /api/json fallback
            trials.append((self.api_url, "v7"))
        else:
            # Modern root (v10) is prioritized
            trials.append((self.api_url, "v10"))
            # Legacy /api/json fallback
            trials.append((f"{self.api_url}/api/json", "v7"))
            
        response = None
        last_error_details = ""
        
        try:
            if progress_callback:
                progress_callback(0.1, "📡 Sending request to Cobalt API...")
                
            for url, payload_type in trials:
                try:
                    payload = make_v10_payload() if payload_type == "v10" else make_v7_payload()
                    logger.info(f"Submitting media extraction request ({payload_type}) to: {url}")
                    response = requests.post(url, json=payload, headers=headers, timeout=15)
                    if response.status_code == 200:
                        break
                    else:
                        try:
                            err_json = response.json()
                            err_txt = err_json.get("text", err_json.get("error", {}).get("code", ""))
                        except Exception:
                            err_txt = response.text or ""
                        last_error_details = f"Endpoint {url} ({payload_type}) returned status {response.status_code}: {err_txt}"
                except requests.exceptions.ConnectionError as ce:
                    last_error_details = f"ConnectionError to {url}: {ce}"
                    continue
                except Exception as e:
                    last_error_details = f"Error trying {url}: {str(e)}"
                    continue
            
            if not response or response.status_code != 200:
                logger.error(f"Cobalt request failed. Details: {last_error_details}")
                return False, f"Cobalt extraction failed. {last_error_details or 'Could not connect to API.'}"
                
            data = response.json()
            
            # Cobalt API handles status types: 'redirect', 'tunnel', 'picker', 'error'
            status_type = data.get("status")
            
            if status_type == "error":
                err_data = data.get("error", {})
                error_code = err_data.get("code") if isinstance(err_data, dict) else None
                if not error_code:
                    error_code = data.get("text", "Unknown Backend Error")
                return False, f"Cobalt Backend Error: {error_code}"
                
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
            
        except requests.exceptions.ConnectionError as e:
            logger.error(f"Failed to connect to Cobalt server at {self.api_url}. Is the service offline? Details: {e}")
            return False, "Cannot connect to the Cobalt service. Please verify if your local Cobalt server is running or if the API node URL is correct."
        except requests.exceptions.Timeout:
            logger.error("Timeout occurred while talking to Cobalt server.")
            return False, "Cobalt API server took too long to respond. Check if local Cobalt service is running."
        except Exception as e:
            logger.exception("Unexpected error in Cobalt downloader client")
            return False, f"Client download error: {str(e)}"
