#!/usr/bin/env python3
"""
Myanmar/Burmese offline TTS utility.

Uses Meta's MMS-TTS (facebook/mms-tts-mya), a VITS-based model trained
on Burmese speech. Read text → write WAV.


Pipeline:
  input.txt → this script → MMS-TTS (VITS) → output.wav → 🔊

Usage:
  python3 tts_mms.py input.txt              # → output.wav
  python3 tts_mms.py input.txt -o my.wav    # custom output path
  python3 tts_mms.py --demo                 # quick test with sample text

Setup (one-time):
  pip install transformers torch scipy
  # Model downloads automatically on first run (~100MB)

Offline mode (after first run):
  The model is cached in ~/.cache/huggingface/ — works offline after that.
"""

import argparse
import sys
import time
import struct
import os
import numpy as np
from typing import Tuple, Any
from tts_utils import write_wav


def load_model(model_name: str = "facebook/mms-tts-mya") -> Tuple[Any, Any, str]:
    """Load the MMS-TTS model and tokenizer from HuggingFace.

    Downloads on first run (~100MB), then uses local cache.
    Auto-detects CUDA for GPU acceleration.

    Args:
        model_name: HuggingFace model identifier.

    Returns:
        Tuple of (model, tokenizer, device_string).

    Why eval() mode:
        Disables dropout and gradient computation for faster inference
        and deterministic output.
    """
    from transformers import VitsModel, AutoTokenizer
    import torch

    print(f"Loading model: {model_name}")
    t0 = time.time()

    model = VitsModel.from_pretrained(model_name)
    tokenizer = AutoTokenizer.from_pretrained(model_name)

    # Use GPU if available
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = model.to(device)
    model.eval()

    t1 = time.time()
    print(f"Model loaded in {t1 - t0:.1f}s on {device}")
    return model, tokenizer, device


def synthesize(model: Any, tokenizer: Any, device: str, text: str) -> Tuple[np.ndarray, int]:
    """Synthesize Myanmar text to a numpy waveform.

    Args:
        model: Loaded VitsModel instance.
        tokenizer: Loaded AutoTokenizer instance.
        device: 'cuda' or 'cpu'.
        text: Myanmar script text to synthesize.

    Returns:
        Tuple of (waveform_numpy_array, sample_rate_int).

    Why torch.no_grad():
        Disabling gradient tracking during inference reduces memory usage
        by ~50% and speeds up synthesis. We never need gradients for TTS.
    """
    import torch

    # Tokenize
    inputs = tokenizer(text, return_tensors="pt").to(device)

    # Inference (no gradient needed)
    with torch.no_grad():
        output = model(**inputs)

    # Get waveform
    waveform = output.waveform.cpu().squeeze().numpy()
    sample_rate = model.config.sampling_rate

    return waveform, sample_rate


def main():
    parser = argparse.ArgumentParser(
        description="Myanmar/Burmese offline TTS (MMS-TTS / VITS)"
    )
    parser.add_argument("input", nargs="?", help="Input text file")
    parser.add_argument("-o", "--output", default="output.wav", help="Output WAV file")
    parser.add_argument("--model", default="facebook/mms-tts-mya",
                        help="HuggingFace model name")
    parser.add_argument("--demo", action="store_true", help="Run with sample Myanmar text")
    parser.add_argument("--list-languages", action="store_true",
                        help="Show all MMS-TTS language codes")
    args = parser.parse_args()

    # ── List languages ──
    if args.list_languages:
        print("MMS-TTS language codes (ISO 639-3):")
        print("  mya = Myanmar/Burmese")
        print("  tha = Thai")
        print("  vie = Vietnamese")
        print("  ind = Indonesian")
        print("  zho = Chinese")
        print("  jpn = Japanese")
        print("  kor = Korean")
        print("  ... and 1000+ more")
        print(f"\nBrowse all: https://huggingface.co/models?search=facebook/mms-tts")
        return

    # ── Get input text ──
    if args.demo:
        text = """မြန်မာနိုင်ငံသည် အရှေ့တောင်အာရှတွင် တည်ရှိသော နိုင်ငံဖြစ်ပါသည်။
မြန်မာဘာသာစကားသည် တိဗက်-မြန်မာ ဘာသာစကားမိသားစုတွင် ပါဝင်ပါသည်။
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

    # ── Load model ──
    model, tokenizer, device = load_model(args.model)

    # ── Synthesize ──
    print(f"Synthesizing {len(text)} chars...")
    t0 = time.time()

    waveform, sample_rate = synthesize(model, tokenizer, device, text)

    t1 = time.time()
    duration = len(waveform) / sample_rate
    print(f"Generated {duration:.1f}s of audio in {t1 - t0:.1f}s")

    # ── Write WAV ──
    write_wav(args.output, waveform, sample_rate)
    print(f"Saved to {args.output}")


if __name__ == "__main__":
    main()
