#!/usr/bin/env python3
"""
Myanmar TTS CLI — command-line utility for Myanmar/Burmese speech synthesis.

Drop-in replacement for offline speech synthesis:
  input.txt → this script → output.wav

Architecture:
  - Thin wrapper that orchestrates TTS engine
  - Reads text from file, writes WAV output
  - Resolves paths relative to script location
  - Works 100% offline after first model download

Engine priority:
  1. MMS-TTS (facebook/mms-tts-mya) — pre-trained Burmese VITS model ✓
  2. Coqui XTTS v2 — zero-shot, needs reference audio (fallback)
  3. espeak-ng — robotic but always available (last resort)

Usage:
  python3 tts_my.py input.txt              # → output.wav
  python3 tts_my.py input.txt -o my.wav    # custom output
  python3 tts_my.py --demo                 # quick test
  python3 tts_my.py --engine mms           # force MMS-TTS
  python3 tts_my.py --engine coqui --ref ref.wav  # force Coqui
  python3 tts_my.py --engine espeak        # force espeak-ng

Setup:
  pip install transformers torch scipy     # for MMS-TTS (recommended)
  pip install TTS                           # for Coqui XTTS (optional)
  # espeak-ng: no pip needed, just system package
"""

import argparse
import sys
import os
import time
import struct
import subprocess
import shutil


# ── WAV writer (no external deps) ──────────────────────────────────

def write_wav(path: str, audio_data, sample_rate: int):
    """Write audio data to a WAV file (16-bit PCM, mono).

    Pure Python WAV writer — no external dependencies. Handles both
    numpy float32 arrays and raw PCM16 bytes. Reimplemented in each
    CLI file for zero-dependency operation.

    Args:
        path: Output file path.
        audio_data: numpy float32 array or raw PCM16 bytes.
        sample_rate: Sample rate in Hz.
    """
    import numpy as np

    if isinstance(audio_data, bytes):
        pcm = audio_data
        data_size = len(pcm)
    else:
        audio = np.asarray(audio_data, dtype=np.float32)
        audio = np.clip(audio, -1.0, 1.0)
        pcm = (audio * 32767).astype(np.int16).tobytes()
        data_size = len(pcm)

    num_channels = 1
    bits_per_sample = 16
    byte_rate = sample_rate * num_channels * bits_per_sample // 8
    block_align = num_channels * bits_per_sample // 8

    with open(path, "wb") as f:
        f.write(b"RIFF")
        f.write(struct.pack("<I", 36 + data_size))
        f.write(b"WAVE")
        f.write(b"fmt ")
        f.write(struct.pack("<I", 16))
        f.write(struct.pack("<H", 1))            # PCM
        f.write(struct.pack("<H", num_channels))
        f.write(struct.pack("<I", sample_rate))
        f.write(struct.pack("<I", byte_rate))
        f.write(struct.pack("<H", block_align))
        f.write(struct.pack("<H", bits_per_sample))
        f.write(b"data")
        f.write(struct.pack("<I", data_size))
        f.write(pcm)


# ── Engine: MMS-TTS (recommended) ──────────────────────────────────

def run_mms(text: str, output: str, model_name: str = "facebook/mms-tts-mya"):
    """Synthesize Myanmar speech using Meta's MMS-TTS (VITS model).

    This is the primary engine — pre-trained on Burmese speech data,
    no reference audio needed. Model downloads from HuggingFace on
    first call (~100MB), then uses local cache.

    Args:
        text: Myanmar script text to synthesize.
        output: Output WAV file path.
        model_name: HuggingFace model identifier (default: facebook/mms-tts-mya).
    """
    from transformers import VitsModel, AutoTokenizer
    import torch
    import numpy as np

    print(f"[mms] Loading {model_name}...")
    t0 = time.time()

    model = VitsModel.from_pretrained(model_name)
    tokenizer = AutoTokenizer.from_pretrained(model_name)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = model.to(device).eval()

    print(f"[mms] Model loaded in {time.time() - t0:.1f}s on {device}")

    # Synthesize
    print(f"[mms] Synthesizing {len(text)} chars...")
    t1 = time.time()

    inputs = tokenizer(text, return_tensors="pt").to(device)
    with torch.no_grad():
        waveform = model(**inputs).waveform.cpu().squeeze().numpy()

    sample_rate = model.config.sampling_rate
    duration = len(waveform) / sample_rate

    write_wav(output, waveform, sample_rate)
    print(f"[mms] Generated {duration:.1f}s audio in {time.time() - t1:.1f}s → {output}")


# ── Engine: Coqui XTTS v2 ──────────────────────────────────────────

def run_coqui(text: str, output: str, ref_audio: str, language: str = "my"):
    """Synthesize using Coqui XTTS v2 (zero-shot voice cloning).

    Requires a reference audio clip (3-10 seconds) of the target voice.
    Burmese is not in XTTS v2's official language list, but zero-shot
    cross-lingual synthesis often works with a Myanmar reference clip.

    Args:
        text: Myanmar script text to synthesize.
        output: Output WAV file path.
        ref_audio: Path to reference WAV of target voice speaking Myanmar.
        language: ISO language code (default: 'my').
    """
    from TTS.api import TTS
    import torch

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"[coqui] Loading XTTS v2 on {device}...")
    t0 = time.time()

    tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)
    print(f"[coqui] Model loaded in {time.time() - t0:.1f}s")

    print(f"[coqui] Synthesizing with voice from {ref_audio}...")
    t1 = time.time()

    tts.tts_to_file(
        text=text,
        speaker_wav=ref_audio,
        language=language,
        file_path=output,
    )

    print(f"[coqui] Done in {time.time() - t1:.1f}s → {output}")


# ── Engine: espeak-ng (fallback) ───────────────────────────────────

def run_espeak(text: str, output: str, voice: str = "my"):
    """Synthesize using espeak-ng formant TTS (last resort).

    Low quality, robotic output, but always available as a fallback.
    No ML dependencies — just the espeak-ng system package.

    Args:
        text: Text to synthesize (any script).
        output: Output WAV file path.
        voice: espeak-ng voice code (default: 'my' for Myanmar).
    """
    espeak = shutil.which("espeak-ng") or shutil.which("espeak")
    if not espeak:
        print("[espeak] Error: espeak-ng not found. Install it:")
        print("  pkg install espeak-ng   # Termux")
        print("  apt install espeak-ng   # Debian/Ubuntu")
        sys.exit(1)

    print(f"[espeak] Synthesizing with voice '{voice}'...")
    t0 = time.time()

    # espeak-ng can write WAV directly
    result = subprocess.run(
        [espeak, "-v", voice, "-w", output, text],
        capture_output=True, text=True,
    )

    if result.returncode != 0:
        print(f"[espeak] Error: {result.stderr}", file=sys.stderr)
        sys.exit(1)

    print(f"[espeak] Done in {time.time() - t0:.1f}s → {output}")
    print(f"[espeak] Note: quality is robotic. Use MMS-TTS for natural speech.")


# ── Auto-detect best engine ────────────────────────────────────────

def detect_engine(preferred: str = "auto", ref_audio: str = None) -> str:
    """Select the best available TTS engine.

    Priority order: MMS-TTS (best quality) → Coqui XTTS (needs ref) → espeak-ng.

    Args:
        preferred: 'auto' for auto-detection, or 'mms'/'coqui'/'espeak' to force.
        ref_audio: Reference audio path (required for Coqui fallback).

    Returns:
        Engine name string: 'mms', 'coqui', or 'espeak'.

    Why this order:
        MMS-TTS is specifically trained on Burmese and produces natural speech.
        Coqui can clone voices but needs reference audio and Burmese is unofficial.
        espeak-ng is robotic but always available as a safety net.
    """
    if preferred != "auto":
        return preferred

    # Try MMS-TTS first (best quality for Myanmar)
    try:
        import transformers
        import torch
        ver = getattr(transformers, "__version__", "0")
        major = int(ver.split(".")[0])
        if major >= 4:
            return "mms"
    except ImportError:
        pass

    # Try Coqui (needs reference audio)
    if ref_audio:
        try:
            import TTS
            return "coqui"
        except ImportError:
            pass

    # Fallback to espeak-ng
    if shutil.which("espeak-ng") or shutil.which("espeak"):
        return "espeak"

    print("Error: No TTS engine available.")
    print("  Install one of:")
    print("    pip install transformers torch scipy   # MMS-TTS (recommended)")
    print("    pip install TTS                         # Coqui XTTS v2")
    print("    pkg install espeak-ng                   # espeak-ng (fallback)")
    sys.exit(1)


# ── CLI ─────────────────────────────────────────────────────────────

DEMO_TEXT = """မြန်မာနိုင်ငံသည် အရှေ့တောင်အာရှတွင် တည်ရှိသော နိုင်ငံဖြစ်ပါသည်။
မြန်မာဘာသာစကားသည် တိဗက်-မြန်မာ ဘာသာစကားမိသားစုတွင် ပါဝင်ပါသည်။
ကျေးဇူးတင်ပါသည်။"""


def main():
    parser = argparse.ArgumentParser(
        description="Myanmar TTS CLI (Piper port)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Engines:
  mms     Meta MMS-TTS (facebook/mms-tts-mya) — best quality, no ref needed
  coqui   Coqui XTTS v2 — voice cloning, needs --ref audio clip
  espeak  espeak-ng — robotic but always works

Examples:
  %(prog)s input.txt                          # auto-detect engine
  %(prog)s input.txt --engine mms             # force MMS-TTS
  %(prog)s input.txt --engine coqui --ref v.wav  # Coqui with voice clone
  %(prog)s --demo                             # quick test
""",
    )
    parser.add_argument("input", nargs="?", help="Input text file")
    parser.add_argument("-o", "--output", default="output.wav", help="Output WAV (default: output.wav)")
    parser.add_argument("--engine", default="auto", choices=["auto", "mms", "coqui", "espeak"],
                        help="TTS engine (default: auto-detect)")
    parser.add_argument("--ref", help="Reference audio WAV (for Coqui voice cloning)")
    parser.add_argument("--language", default="my", help="Language code (default: my)")
    parser.add_argument("--model", default="facebook/mms-tts-mya", help="MMS model name")
    parser.add_argument("--demo", action="store_true", help="Run with sample Myanmar text")
    args = parser.parse_args()

    # ── Get text ──
    if args.demo:
        text = DEMO_TEXT
        print(f"[demo] Sample Myanmar text ({len(text)} chars)")
    elif args.input:
        with open(args.input, "r", encoding="utf-8") as f:
            text = f.read().strip()
        print(f"Read {len(text)} chars from {args.input}")
    else:
        parser.print_help()
        sys.exit(1)

    if not text:
        print("Error: empty input", file=sys.stderr)
        sys.exit(1)

    # ── Detect engine ──
    engine = detect_engine(args.engine, args.ref)
    print(f"Engine: {engine}")

    # ── Run ──
    if engine == "mms":
        run_mms(text, args.output, args.model)
    elif engine == "coqui":
        if not args.ref:
            print("Error: Coqui XTTS needs --ref (reference audio of Myanmar speech)")
            sys.exit(1)
        run_coqui(text, args.output, args.ref, args.language)
    elif engine == "espeak":
        run_espeak(text, args.output, args.language)
    else:
        print(f"Unknown engine: {engine}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
