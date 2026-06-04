#!/usr/bin/env python3
"""
Myanmar/Burmese offline TTS utility.

Uses Meta's MMS-TTS (facebook/mms-tts-mya), a VITS-based model trained
on Burmese speech. Read text → write WAV.

*** NEW ONNX ARCHITECTURE ***
This script has been refactored to use `sherpa-onnx` instead of PyTorch.
This massively reduces RAM usage, storage space, and speeds up execution,
making it perfect for mobile Android/Termux environments.

Pipeline:
  input.txt → this script → sherpa-onnx (VITS) → output.wav → 🔊

Usage:
  python3 tts_mms.py input.txt              # → output.wav
  python3 tts_mms.py input.txt -o my.wav    # custom output path
  python3 tts_mms.py --demo                 # quick test with sample text

Setup:
  pip install sherpa-onnx scipy numpy
  # Models must be downloaded to models/mms-tts-mya-onnx/
"""

import argparse
import sys
import time
import os
import numpy as np
from typing import Tuple, Any
from tts_utils import write_wav

def get_onnx_paths():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    model_path = os.path.join(base_dir, "models", "mms-tts-mya-onnx", "model.onnx")
    tokens_path = os.path.join(base_dir, "models", "mms-tts-mya-onnx", "tokens.txt")
    return model_path, tokens_path

def load_model(model_name: str = "facebook/mms-tts-mya") -> Tuple[Any, Any, str]:
    """Load the MMS-TTS model using sherpa-onnx for fast offline inference.
    """
    import sherpa_onnx

    model_path, tokens_path = get_onnx_paths()
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"ONNX model missing at {model_path}. Please download it first.")

    print(f"Loading ONNX model: {model_name} via sherpa-onnx")
    t0 = time.time()
    
    vits_config = sherpa_onnx.OfflineTtsVitsModelConfig(
        model=model_path,
        lexicon="",
        tokens=tokens_path
    )
    
    model_config = sherpa_onnx.OfflineTtsModelConfig(
        vits=vits_config,
        num_threads=1,
        debug=False,
        provider="cpu"
    )
    tts_config = sherpa_onnx.OfflineTtsConfig(model=model_config)
    
    model = sherpa_onnx.OfflineTts(tts_config)
    
    t1 = time.time()
    device = "cpu"
    print(f"ONNX Model loaded in {t1 - t0:.2f}s on {device}")
    return model, None, device

def synthesize(model: Any, tokenizer: Any, device: str, text: str) -> Tuple[np.ndarray, int]:
    """Synthesize Myanmar text to a numpy waveform using sherpa-onnx.
    """
    audio = model.generate(text)
    waveform = np.array(audio.samples, dtype=np.float32)
    return waveform, audio.sample_rate

def main():
    parser = argparse.ArgumentParser(
        description="Myanmar/Burmese offline TTS (MMS-TTS / VITS - ONNX Engine)"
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
    print(f"Generated {duration:.2f}s of audio in {t1 - t0:.2f}s")

    # ── Write WAV ──
    write_wav(args.output, waveform, sample_rate)
    print(f"Saved to {args.output}")

if __name__ == "__main__":
    main()
