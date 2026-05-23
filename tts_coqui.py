#!/usr/bin/env python3
"""
Myanmar/Burmese TTS using Coqui XTTS v2 (zero-shot voice cloning).

Unlike MMS-TTS, XTTS v2 supports voice cloning from a short reference clip.
Quality can be better for specific voices, but requires a reference WAV file.

Pipeline:
  input.txt + reference.wav → this script → XTTS v2 → output.wav

Usage:
  python3 tts_coqui.py input.txt --ref reference.wav
  python3 tts_coqui.py input.txt --ref reference.wav -o my.wav
  python3 tts_coqui.py --demo

Setup (one-time):
  pip install TTS
  # Model downloads automatically on first run (~1.8GB)

Note:
  XTTS v2 officially supports 17 languages. Burmese is NOT in the official list,
  but the model can do zero-shot cross-lingual synthesis — feed it Myanmar text
  with a Myanmar reference clip and it often works. Quality varies.
  For guaranteed quality, use tts_mms.py (MMS-TTS) instead.
"""

import argparse
import sys
import time
import struct


def write_wav(path: str, audio_array, sample_rate: int):
    """Write a WAV file from a numpy array.

    Pure Python implementation — converts float32 to 16-bit PCM
    and writes standard RIFF WAV format. No external WAV library needed.

    Args:
        path: Output file path.
        audio_array: numpy float32 array with values in [-1.0, 1.0].
        sample_rate: Sample rate in Hz.
    """
    import numpy as np

    audio = np.asarray(audio_array, dtype=np.float32)
    audio = np.clip(audio, -1.0, 1.0)
    pcm = (audio * 32767).astype(np.int16)

    num_channels = 1
    bits_per_sample = 16
    byte_rate = sample_rate * num_channels * bits_per_sample // 8
    block_align = num_channels * bits_per_sample // 8
    data_size = len(pcm) * block_align

    with open(path, "wb") as f:
        f.write(b"RIFF")
        f.write(struct.pack("<I", 36 + data_size))
        f.write(b"WAVE")
        f.write(b"fmt ")
        f.write(struct.pack("<I", 16))
        f.write(struct.pack("<H", 1))
        f.write(struct.pack("<H", num_channels))
        f.write(struct.pack("<I", sample_rate))
        f.write(struct.pack("<I", byte_rate))
        f.write(struct.pack("<H", block_align))
        f.write(struct.pack("<H", bits_per_sample))
        f.write(b"data")
        f.write(struct.pack("<I", data_size))
        f.write(pcm.tobytes())


def main():
    parser = argparse.ArgumentParser(
        description="Myanmar TTS via Coqui XTTS v2 (zero-shot voice cloning)"
    )
    parser.add_argument("input", nargs="?", help="Input text file")
    parser.add_argument("-o", "--output", default="output.wav", help="Output WAV file")
    parser.add_argument("--ref", required=False, help="Reference audio WAV (3-10s of Myanmar speech)")
    parser.add_argument("--language", default="my", help="Language code (default: my)")
    parser.add_argument("--demo", action="store_true", help="Run with sample text")
    parser.add_argument("--list-languages", action="store_true")
    args = parser.parse_args()

    if args.list_languages:
        print("XTTS v2 officially supported languages:")
        for lang in ["en", "es", "fr", "de", "it", "pt", "pl", "tr", "ru",
                      "nl", "cs", "ar", "zh-cn", "ja", "hu", "ko", "hi"]:
            print(f"  {lang}")
        print("\nMyanmar (my) is NOT officially supported but may work zero-shot.")
        print("Use tts_mms.py for guaranteed Myanmar support.")
        return

    # ── Get input text ──
    if args.demo:
        text = """မြန်မာနိုင်ငံသည် အရှေ့တောင်အာရှတွင် တည်ရှိသော နိုင်ငံဖြစ်ပါသည်။
ကျေးဇူးတင်ပါသည်။"""
        print(f"[demo] Sample text ({len(text)} chars)")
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

    # ── Reference audio ──
    if not args.ref:
        print("Error: XTTS v2 requires --ref (reference audio WAV of Myanmar speech)")
        print("  Record 3-10 seconds of someone speaking Myanmar.")
        print("  Or use tts_mms.py instead (no reference audio needed).")
        sys.exit(1)

    # ── Load model ──
    from TTS.api import TTS
    import torch

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Loading XTTS v2 on {device}...")
    t0 = time.time()

    tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)

    t1 = time.time()
    print(f"Model loaded in {t1 - t0:.1f}s")

    # ── Synthesize ──
    print(f"Synthesizing {len(text)} chars with voice from {args.ref}...")
    t2 = time.time()

    tts.tts_to_file(
        text=text,
        speaker_wav=args.ref,
        language=args.language,
        file_path=args.output,
    )

    t3 = time.time()
    print(f"Synthesis took {t3 - t2:.1f}s")
    print(f"Saved to {args.output}")


if __name__ == "__main__":
    main()
