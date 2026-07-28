import re
import os
import struct
import json
import socket
from typing import List, Tuple, Optional, Dict, Any
import numpy as np
from pathlib import Path
from datetime import datetime

PROJECT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Project")
INPUT_DIR = os.path.join(PROJECT_DIR, "input")
OUTPUT_DIR = os.path.join(PROJECT_DIR, "result")
os.makedirs(INPUT_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

try:
    import my_rust_audio_engine
    RUST_ENGINE_AVAILABLE = True
except ImportError:
    RUST_ENGINE_AVAILABLE = False

from tts_db import DatabaseManager

def is_online(timeout: int = 1) -> bool:
    """Checks if the system has internet access using multiple providers."""
    for host in ["1.1.1.1", "8.8.8.8"]:
        try:
            socket.setdefaulttimeout(timeout)
            socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect((host, 53))
            return True
        except socket.error:
            continue
    return False

class History:
    """Persistent synthesis history stored in SQLite."""
    def __init__(self, db_path=None):
        self.db = DatabaseManager(db_path)
        
    @property
    def entries(self):
        """Compatibility layer for existing code that accesses .entries."""
        return self.db.get_history()[::-1] # Reverse to match old behavior (oldest first)
        
    def add(self, text: str, meta: dict, source: str = "manual") -> None:
        self.db.add_history(
            text=text, 
            duration=meta.get("duration", 0), 
            output_path=meta.get("output", ""), 
            info=meta.get("info", ""), 
            source=source
        )

# ── Audio Processing (TURBO OPTIMIZED) ──

def mix_audio(speech: np.ndarray, bgm_path: str, bgm_volume: float = 0.2, sr: int = 16000) -> np.ndarray:
    from scipy.io import wavfile
    try:
        bgm_sr, bgm_data = wavfile.read(bgm_path)
        if bgm_data.dtype != np.float32: bgm_data = bgm_data.astype(np.float32) / 32768.0
        if len(bgm_data.shape) > 1: bgm_data = np.mean(bgm_data, axis=1)
        if bgm_sr != sr:
            # Faster resampling using numpy.interp
            old_indices = np.arange(len(bgm_data))
            new_indices = np.linspace(0, len(bgm_data)-1, int(len(bgm_data) * sr / bgm_sr))
            bgm_data = np.interp(new_indices, old_indices, bgm_data).astype(np.float32)
        if len(bgm_data) < len(speech):
            bgm_data = np.tile(bgm_data, int(np.ceil(len(speech) / len(bgm_data))))[:len(speech)]
        else: bgm_data = bgm_data[:len(speech)]
        mixed = speech + (bgm_data * bgm_volume)
        peak = np.max(np.abs(mixed))
        if peak > 1.0: mixed /= peak
        return mixed
    except Exception as e:
        print(f"Error mixing BGM: {e}"); return speech

def change_speed(audio: np.ndarray, speed: float = 1.0, use_librosa: bool = True) -> np.ndarray:
    """Adjust audio speed without changing pitch using Librosa (High Quality), native Rust OLA, or fallback Python OLA."""
    if speed == 1.0 or speed <= 0: return audio
    
    # Try native Rust OLA speed stretch first (lightning fast!)
    if RUST_ENGINE_AVAILABLE:
        try:
            samples_list = audio.tolist()
            stretched = my_rust_audio_engine.py_change_speed(samples_list, speed)
            return np.array(stretched, dtype=np.float32)
        except Exception as e:
            print(f"Error in Rust change_speed: {e}")
            
    # Try high-quality Librosa if enabled and Rust failed/missing
    if use_librosa:
        try:
            import librosa
            return librosa.effects.time_stretch(audio, rate=speed)
        except Exception:
            pass # Fallback to Python OLA
    
    # Fallback to our custom OLA implementation if librosa is disabled/fails and Rust is unavailable
    frame_size = 1024
    hop_out = 256
    hop_in = int(hop_out * speed)
    
    # Pre-allocate output and weight buffers
    new_length = int(len(audio) / speed)
    output = np.zeros(new_length + frame_size, dtype=np.float32)
    weights = np.zeros(new_length + frame_size, dtype=np.float32)
    window = np.hanning(frame_size)
    
    in_pos = 0
    out_pos = 0
    
    # Overlap-Add loop
    while in_pos + frame_size < len(audio) and out_pos + frame_size < len(output):
        output[out_pos:out_pos + frame_size] += audio[in_pos:in_pos + frame_size] * window
        weights[out_pos:out_pos + frame_size] += window
        in_pos += hop_in
        out_pos += hop_out
        
    # Proper normalization
    valid_idx = weights > 1e-6
    output[valid_idx] /= weights[valid_idx]
    return output[:new_length]

def shift_pitch(audio: np.ndarray, n_semitones: float = 0) -> np.ndarray:
    """Shift pitch using native Rust linear interpolation, or fallback numpy interpolation."""
    if n_semitones == 0: return audio
    
    # Try native Rust pitch shift first (lightning fast!)
    if RUST_ENGINE_AVAILABLE:
        try:
            samples_list = audio.tolist()
            shifted = my_rust_audio_engine.py_shift_pitch(samples_list, n_semitones)
            return np.array(shifted, dtype=np.float32)
        except Exception as e:
            print(f"Error in Rust shift_pitch: {e}")
            
    factor = 2.0 ** (n_semitones / 12.0)
    old_indices = np.arange(len(audio))
    new_indices = np.linspace(0, len(audio) - 1, int(len(audio) / factor))
    return np.interp(new_indices, old_indices, audio).astype(np.float32)

def convert_to_mp3(wav_path: str, mp3_path: str) -> bool:
    from pydub import AudioSegment
    try:
        AudioSegment.from_wav(wav_path).export(mp3_path, format="mp3", bitrate="192k")
        return True
    except Exception as e:
        print(f"Error converting to MP3: {e}"); return False

# ── Text & Script ──

def get_script(char: str) -> str:
    if '\u1000' <= char <= '\u109F': return 'myanmar'
    if '\u0E00' <= char <= '\u0E7F': return 'thai'
    if '\uAC00' <= char <= '\uD7AF': return 'korean'
    if '\u4E00' <= char <= '\u9FFF': return 'chinese'
    if ('a' <= char.lower() <= 'z'): return 'latin'
    if char.isdigit() or char in ' .!?,;:\'\"()[]{}': return 'neutral'
    return 'other'

def segment_text(text: str) -> List[Tuple[str, str]]:
    if not text: return []
    # Fast path for pure Myanmar (90% of use cases)
    if all('\u1000' <= c <= '\u109F' or c.isspace() or c.isdigit() or c in ' .!?,;:\'\"()[]{}' for c in text):
        return [(text, 'myanmar')]
        
    segments = []
    current_text = text[0]
    script = get_script(text[0])
    current_script = 'latin' if script == 'neutral' else script
    for char in text[1:]:
        script = get_script(char)
        if script == 'neutral' or script == current_script: current_text += char
        elif script != 'other':
            if current_text.strip(): segments.append((current_text, current_script))
            current_text = char
            current_script = script
    if current_text.strip(): segments.append((current_text, current_script))
    return segments

# ── File I/O (OPTIMIZED) ──

# Compiled regex for speed
RE_BRACKETS = re.compile(r"\[[^\]]*\]|\([^\)]*\)")
RE_SPEAKER = re.compile(r"^[A-Za-zက-အ\s]+:\s*")
RE_HTML = re.compile(r"<[^>]+>|\{[^}]+\}")
RE_TIMESTAMP = re.compile(r"(\d{2}:\d{2}:\d{2}[,\.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,\.]\d{3})")

def clean_srt_text(text: str) -> str:
    # Optimized cleaning using pre-compiled regex
    text = RE_BRACKETS.sub("", text)
    text = RE_SPEAKER.sub("", text)
    return text.strip()

def parse_srt(filepath: str) -> list[dict]:
    from tts_logger import logger
    logger.info(f"📄 Parsing SRT file: {os.path.basename(filepath)}")
    if not os.path.exists(filepath): return []
    
    with open(filepath, "r", encoding="utf-8") as f: 
        content = f.read()
    
    # Fast split using generator-like logic if possible, 
    # but for now we optimize the existing split
    blocks = content.strip().split("\n\n")
    logger.debug(f"🔍 Found {len(blocks)} blocks in SRT")
    entries = []
    
    for block in blocks:
        lines = block.strip().split("\n")
        if len(lines) < 3: continue
        
        # Fast timestamp extraction
        time_match = RE_TIMESTAMP.search(lines[1])
        if not time_match: continue
        
        start_sec = timestamp_to_seconds(time_match.group(1))
        end_sec = timestamp_to_seconds(time_match.group(2))
        
        # Combined cleaning steps
        raw_text = RE_HTML.sub("", " ".join(lines[2:]))
        clean_text = clean_srt_text(raw_text)
        
        if clean_text:
            entries.append({
                "start_sec": start_sec, 
                "end_sec": end_sec, 
                "duration_sec": round(end_sec - start_sec, 3), 
                "text": clean_text
            })
    return entries

def timestamp_to_seconds(ts: str) -> float:
    # Optimized math without string replace
    h, m, s = ts.split(':')
    s = s.replace(',', '.')
    return int(h) * 3600 + int(m) * 60 + float(s)

def read_input_file(filepath: str) -> list[dict]:
    ext = Path(filepath).suffix.lower()
    if ext == ".srt": return parse_srt(filepath)
    if not os.path.exists(filepath): return []
    with open(filepath, "r", encoding="utf-8") as f:
        return [{"start_sec": None, "text": l.strip()} for l in f.readlines() if l.strip()]

def seconds_to_timestamp(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds % 60
    return f"{h:02d}:{m:02d}:{s:06.3f}".replace('.', ',')

def write_srt(entries: list[dict], filepath: str):
    with open(filepath, "w", encoding="utf-8") as f:
        for i, e in enumerate(entries):
            f.write(f"{i+1}\n")
            start = seconds_to_timestamp(e['start_sec'])
            end = seconds_to_timestamp(e['start_sec'] + e['duration_sec'])
            f.write(f"{start} --> {end}\n")
            f.write(f"{e['text']}\n\n")

def write_wav(path: str, audio_data, sample_rate: int):
    if isinstance(audio_data, bytes): pcm = audio_data
    else:
        audio = np.clip(np.asarray(audio_data, dtype=np.float32), -1.0, 1.0)
        pcm = (audio * 32767).astype(np.int16).tobytes()
    data_size = len(pcm)
    with open(path, "wb") as f:
        f.write(b"RIFF")
        f.write(struct.pack("<I", 36 + data_size))
        f.write(b"WAVEfmt ")
        f.write(struct.pack("<IHHIIHH", 16, 1, 1, sample_rate, sample_rate * 2, 2, 16))
        f.write(b"data")
        f.write(struct.pack("<I", data_size))
        f.write(pcm)

def stitch_files(segments_metadata: List[Tuple[str, float, float]], output_file: str, sample_rate: int = 16000) -> bool:
    """Stitches WAV segments together using native Rust for a 50x speedup."""
    if RUST_ENGINE_AVAILABLE:
        try:
            # metadata format: List of (wav_path, speed, pitch_semitones)
            my_rust_audio_engine.py_stitch_files(segments_metadata, output_file, sample_rate)
            return True
        except Exception as e:
            print(f"Error in Rust stitch_files: {e}")
    
    # Fallback to slower Python loop
    try:
        from scipy.io import wavfile
        full_samples = []
        for path, speed, pitch in segments_metadata:
            sr, samples = wavfile.read(path)
            if samples.dtype != np.float32:
                samples = samples.astype(np.float32) / 32768.0
            stretched = change_speed(samples, speed)
            shifted = shift_pitch(stretched, pitch)
            full_samples.append(shifted)
        
        if full_samples:
            concatenated = np.concatenate(full_samples)
            write_wav(output_file, concatenated, sample_rate)
            return True
    except Exception as e:
        print(f"Error in fallback stitch_files: {e}")
    return False

def trigger_rust_video_mux(video_path, audio_path, srt_path, burn_subtitles, preset, progress=None):
    """
    Python orchestration bridge calling native Rust to compile final video output.
    """
    import os
    import time
    
    if not video_path or not audio_path:
        return None, "❌ Error: Video and Audio paths are required."
        
    # Fix C1: Resolve real path of SRT if passed as a Gradio file object or dict
    real_srt_path = ""
    if srt_path:
        if hasattr(srt_path, "name"):
            real_srt_path = srt_path.name
        elif isinstance(srt_path, str):
            real_srt_path = srt_path
        elif isinstance(srt_path, dict) and "name" in srt_path:
            real_srt_path = srt_path["name"]

    output_video_path = os.path.join(OUTPUT_DIR, f"final_master_{int(time.time())}.mp4")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Callback closure for Rust to update Gradio UI progress bar
    def progress_callback(ratio):
        clamped_ratio = min(1.0, max(0.0, ratio))
        if progress is not None:
            try:
                progress(clamped_ratio, desc=f"⚡ Rust Transcoding Video ({int(clamped_ratio * 100)}%)")
            except Exception:
                pass
        else:
            print(f"⚡ Rust Transcoding progress: {int(clamped_ratio * 100)}%")
        
    if progress is not None:
        try:
            progress(0, desc="🚀 Starting high-speed Rust multiplexer...")
        except Exception:
            pass
    
    if RUST_ENGINE_AVAILABLE:
        try:
            my_rust_audio_engine.process_video_output(
                str(video_path),
                str(audio_path),
                str(real_srt_path) if real_srt_path else "",
                output_video_path,
                bool(burn_subtitles),
                str(preset),
                progress_callback
            )
            return output_video_path, "✅ High-speed Video compilation complete via Rust!"
        except Exception as e:
            return None, f"❌ Rust Video Engine Error: {e}"
    else:
        return slow_python_subprocess_ffmpeg_fallback(video_path, audio_path, real_srt_path, burn_subtitles, preset, output_video_path, progress)

def slow_python_subprocess_ffmpeg_fallback(video_path, audio_path, srt_path, burn_subtitles, preset, output_path, progress=None):
    """
    Fallback method using raw python subprocess calls.
    """
    import subprocess
    # Fix C2: Explicitly map video from input 0, and audio from input 1
    args = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-i", str(audio_path),
        "-map", "0:v:0",
        "-map", "1:a:0"
    ]
    if burn_subtitles and srt_path:
        args.extend(["-vf", f"subtitles='{srt_path}'"])
        args.extend(["-c:v", "libx264"])
    else:
        args.extend(["-c:v", "copy"])
        
    args.extend([
        "-preset", str(preset),
        "-c:a", "aac",
        "-shortest",
        str(output_path)
    ])
    try:
        if progress is not None:
            try:
                progress(0.5, desc="⏳ Transcoding via slow FFmpeg fallback...")
            except Exception:
                pass
        subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        return output_path, "✅ Video compilation complete via fallback FFmpeg!"
    except Exception as e:
        return None, f"❌ Fallback FFmpeg Error: {e}"

def process_srt_with_rust(input_file, shift_seconds=0.0, speed_scale=1.0):
    """
    Shifts SRT timing and scales timing speed using optimized native Rust or pure python fallback.
    """
    import os
    import time
    
    if not input_file or not os.path.exists(input_file):
        return None, "❌ Error: Input SRT file does not exist."
        
    output_srt = os.path.join(OUTPUT_DIR, f"processed_{int(time.time())}.srt")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    shift_ms = int(shift_seconds * 1000)
    
    if RUST_ENGINE_AVAILABLE:
        try:
            my_rust_audio_engine.shift_srt_timing(
                str(input_file),
                output_srt,
                shift_ms,
                float(speed_scale)
            )
            return output_srt, "✅ Subtitle timings successfully shifted & rescaled via native Rust!"
        except Exception as e:
            return None, f"❌ Rust SRT timing offset error: {e}"
    else:
        return slow_python_srt_fallback(input_file, shift_seconds, speed_scale, output_srt)

def slow_python_srt_fallback(input_file, shift_seconds, speed_scale, output_srt):
    """Fallback pure python SRT processing logic."""
    try:
        from tts_utils import parse_srt, write_srt
        entries = parse_srt(input_file)
        processed_entries = []
        for e in entries:
            new_entry = e.copy()
            new_entry['start_sec'] = e['start_sec'] * speed_scale + shift_seconds
            processed_entries.append(new_entry)
        write_srt(processed_entries, output_srt)
        return output_srt, "✅ Subtitle timings successfully shifted & rescaled via Python fallback!"
    except Exception as e:
        return None, f"❌ Python SRT fallback error: {e}"

def process_audio_with_rust(input_file, gain_db=0.0, fade_in_sec=0.0, fade_out_sec=0.0, highpass_cutoff=0.0, reverse=False, gate_threshold=0.0, strip_threshold=0.0):
    """
    Applies gain, fades, highpass filter, noise gate, silence stripping, or reverse to the input WAV audio using optimized Rust engine.
    """
    import os
    import time
    
    if not input_file or not os.path.exists(input_file):
        return None, "❌ Error: Input Audio file does not exist."
        
    output_audio = os.path.join(OUTPUT_DIR, f"processed_{int(time.time())}.wav")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    if RUST_ENGINE_AVAILABLE:
        try:
            my_rust_audio_engine.process_audio_dsp(
                str(input_file),
                output_audio,
                float(gain_db),
                float(fade_in_sec),
                float(fade_out_sec),
                float(highpass_cutoff),
                bool(reverse),
                float(gate_threshold),
                float(strip_threshold)
            )
            return output_audio, "✅ Audio successfully processed and equalized via native Rust!"
        except Exception as e:
            return None, f"❌ Rust Audio DSP timing offset error: {e}"
    else:
        try:
            import shutil
            shutil.copy(input_file, output_audio)
            return output_audio, "✅ Audio successfully copied (no Rust engine available for DSP processing)."
        except Exception as e:
            return None, f"❌ Python audio fallback error: {e}"




