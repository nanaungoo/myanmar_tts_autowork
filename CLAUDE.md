# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Offline Myanmar/Burmese Text-to-Speech system with a Gradio-based Cinematic Dubbing Studio. Designed for local execution including Termux/Android environments. The primary TTS pipeline has been migrated from PyTorch to `sherpa-onnx` for mobile-optimized CPU inference.

## Commands

### Launch the app
```bash
./start              # One-command launcher: resolves venv, builds Rust engine, kills port 7860, launches Gradio
```

### Manual launch
```bash
uv venv --python 3.12 && uv pip install -r requirements.txt   # first time
source .venv/bin/activate && python3 tts_gui.py               # subsequent
```

### Termux/Android setup
```bash
bash setup_termux.sh                     # installs system deps + requirements-termux.txt (no torch)
```

### Docker
```bash
docker compose up -d                     # app on :7860 + Cobalt downloader on :9000
```

### Download models (pre-sherpa-onnx, uses PyTorch)
```bash
python3 download_models.py               # fetches MMS-TTS models from HuggingFace Hub
```

### Run individual engines
```bash
python3 tts_mms.py input.txt -o out.wav  # offline Myanmar TTS via sherpa-onnx
python3 tts_mms.py --demo                # quick test with sample text
python3 tts_onnx.py "မင်္ဂလာပါ"          # raw ONNX runtime path (FP32)
python3 tts_interactive.py               # interactive CLI synthesis
python3 tts_orchestrator.py              # multi-lingual synthesis
```

### Compile-check
```bash
python3 -m py_compile tts_gui.py gui/tabs/*.py
python3 -m compileall gui/tabs/
```

### Benchmark / verify
```bash
python3 benchmark_onnx.py
python3 verify_accuracy.py
```

## Architecture

### Engine Tier (flat files, one per backend)

Each engine file exposes a self-contained TTS backend. Heavy libraries are **lazy-imported inside functions** — never at module level.

| File | Backend | Role |
|---|---|---|
| `tts_mms.py` | sherpa-onnx (VITS) | Primary offline engine for Myanmar. `load_model()` returns `(model, tokenizer, model_name)` tuple. |
| `tts_edge.py` | Microsoft Edge-TTS | Online neural voices (Nilar/Thiha for Burmese). Async via `edge_tts`. Caches to `.edge_cache/`. |
| `tts_espeak.py` | Espeak-NG | Low-resource CPU fallback for all languages. |
| `tts_omnivoice.py` | k2-fsa/OmniVoice | Zero-shot voice cloning. `OmniVoiceEngine` class wraps Python API with CLI fallback. |
| `tts_onnx.py` | onnxruntime | Raw ONNX inference wrapper — alternative to sherpa-onnx path. Uses HuggingFace tokenizer. |
| `tts_coqui.py` | Coqui TTS | Additional engine (XTTS, etc.). |
| `tts_cobalt.py` | Cobalt API | Bridge to the Cobalt media downloader service (docker sidecar). |
| `tts_gemini.py`, `tts_gemini_live.py` | Google Gemini | AI-powered TTS via Gemini REST and Live APIs. |

### Orchestration Layer

`tts_orchestrator.py` — **Hybrid multi-lingual router**:
- Segments input text by Unicode block ranges (not probabilistic detection).
- Maps scripts to model IDs via `SCRIPT_TO_LANG` dict (myanmar → `facebook/mms-tts-mya`, latin → `facebook/mms-tts-eng`, chinese → `BricksDisplay/vits-cmn`, etc.).
- LRU model cache: max 2 models in RAM (`MAX_MODELS_IN_RAM = 2`), evicts oldest on overflow with `gc.collect()`.
- `get_engine(script)` — loads/caches/returns engine for a script.
- `synthesize_segment()` — runs synthesis for one text segment.

### GUI Package (`gui/`)

The UI was decoupled from a monolith `tts_gui.py` into a modular package:

```
gui/
├── __init__.py          # minimal (just docstring)
├── theme.py             # CSS constant (dark glassmorphic theme)
├── service.py           # TTSService class — business logic bridge, owns DB, history, engine instances, voice maps
└── tabs/                # one file per Gradio tab
    ├── __init__.py
    ├── quick_tts.py     # build_quick_tts_tab()
    ├── system.py        # build_system_tab()
    ├── transcriber.py   # build_transcriber_tab()
    ├── translator.py    # build_translator_tab()
    ├── dubbing_studio.py
    ├── srt_processing.py
    ├── standard_render.py
    ├── ai_auto.py
    ├── multi_lingual.py
    ├── prosody_lab.py
    ├── audio_processing.py
    ├── voice_cloning.py
    ├── voice_persona.py
    ├── video_processing.py
    └── video_prompter.py
```

Each tab module exposes a `build_*_tab()` function that returns a **dictionary of component references** keyed by component name. `tts_gui.py` calls these builders and wires the returned components to event handlers. Some tabs receive shared dependencies (like `db_upd`, `ALL_VOICES`, `PERSONA_PRESETS`) as function parameters.

`gui/service.py` — `TTSService` class holds:
- Database connection, history manager, ONNX engine reference
- Per-SRT-entry state maps: `voice_map`, `pitch_map`, `speed_map`, `volume_map`, `text_map`, `start_map`, `duration_map`, `ref_audio_map`, `scene_map`, `voice_persona_map`

### Utilities Layer

- `tts_utils.py` — Audio I/O (`write_wav`, `read_input_file`), Unicode text segmentation (`segment_text`), SRT parsing (`parse_srt`), audio effects (`change_speed`, `shift_pitch`, `mix_audio`), format conversion (`convert_to_mp3`), connectivity check (`is_online`), `History` class wrapping `DatabaseManager`.
- `tts_logger.py` — Sets up `logging.getLogger("MyanmarTTS")` at DEBUG level, dual output to `logs/system.log` (UTF-8) + console. Other modules import `logger` from here.
- `tts_db.py` — `DatabaseManager` class: SQLite at `~/.myanmar_tts.db`. Tables: `projects`, `project_lines`, `history`, `settings`. Handles project persistence and synthesis history.
- `tts_transcriber.py`, `tts_translator.py` — Speech-to-text and SRT translation services.

### Data Flow

```
User input (text/SRT/audio)
  → tts_gui.py (Gradio event handlers)
    → gui/service.py (TTSService — state management)
      → tts_orchestrator.py (script routing + model cache)
        → tts_mms.py / tts_edge.py / tts_espeak.py (engine synthesis)
      → tts_utils.py (WAV output, SRT processing)
    → tts_db.py (SQLite persistence)
  → Gradio audio/SRT output
```

## Key Conventions

### Lazy imports
Heavy libraries (`torch`, `sherpa_onnx`, `omnivoice`, `edge_tts`, `onnxruntime`) must be imported **inside the functions that use them**, never at module top-level. This keeps startup fast and allows the app to function even when optional engines are unavailable.

### Offline mode
The app sets `TRANSFORMERS_OFFLINE=1` and `HF_HUB_OFFLINE=1` at startup. Models are expected to be pre-downloaded to `models/` or HuggingFace cache.

### Unicode-based text routing
`tts_utils.segment_text()` segments text by Unicode block ranges. `tts_orchestrator.py` maps scripts to models. Prefer this over `langdetect` for routing decisions — it's faster and more deterministic.

### Gradio component wiring pattern
Tab modules return `dict[str, gr.Component]`. The main `tts_gui.py` file destructures these dicts to wire event handlers. New tabs must follow the same `build_*_tab() -> dict` pattern.

### Myanmar journaling (from GEMINI.md)
After every successful task, log to `Documentation/LEARNING_JOURNAL.md` **in Myanmar language**. The `learning-journal-logger` agent handles this. At session end, update `Documentation/TODO.md` with completed items and next steps.

### Environment
- Python >= 3.12 (enforced in `pyproject.toml`)
- Package management: `uv` (preferred), `pip` fallback
- API keys via `.env` file (GEMINI_API_KEY, etc.)
- Rust audio engine (`rust_audio_engine/`) optionally built via `maturin` as `my_rust_audio_engine`

### Termux constraints
The `requirements-termux.txt` file excludes `torch` and `transformers`. Mobile builds use `sherpa-onnx` exclusively. The `setup_termux.sh` script installs system packages (`clang`, `make`, `cmake`, `rust`, `binutils`) via `pkg` before pip.
