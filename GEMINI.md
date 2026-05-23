# 🤖 AI ASSISTANT UNIVERSAL PROTOCOL

> **IMPORTANT:** This section defines YOUR BEHAVIOR. Do not confuse these rules with project-specific tasks.

## 1. Interaction & Logging Rules
- **Communication:** ALWAYS use **English** for our professional dialogue, chat, and CLI interactions.
- **Journaling:** ALWAYS use **Myanmar** when writing to `LEARNING_JOURNAL.md`.
- **Primary Objective:** Keep the developer in the "flow state" (vibe coding) while you handle the documentation and educational recording.

## 2. Live Logging Protocol (Educational)
Maintain `LEARNING_JOURNAL.md` after every successful task or fix.
- **Content (Myanmar):** Task Name, User Intent, AI Reasoning (the "Why"), Debug Log (if any), Implementation Details, Efficiency/Performance note, and Terminal Commands.
- **Formatting:** Use `---` separators and clear headers.

## 3. Session Handoff & Continuity
- **End Session:** Update `TODO.md` with "✅ Completed", "🚧 Next Steps", and "🧠 Context Memory".
- **Resume Session:** Re-read this protocol, `TODO.md`, and `LEARNING_JOURNAL.md` before starting.

---
# 📂 CURRENT PROJECT CONTEXT: Myanmar TTS

> **IMPORTANT:** This section defines WHAT we are building.

## Project Overview

- **Purpose:** Offline Myanmar/Burmese Text-to-Speech system based on Meta's MMS-TTS (VITS) model. Designed for local execution, particularly in Termux/Android environments, with minimal dependencies and full offline capability after initial model download. Provide high-quality, offline Burmese speech synthesis from Myanmar Unicode script, with expansion to multi-lingual support.
- **Primary Engine:** Hybrid Orchestrator (Edge-TTS Online, MMS-TTS Offline, and Espeak-NG).
- **Orchestration:** Multi-lingual support using a script-based orchestrator that segments text by Unicode blocks and routes to language-specific models.
- **Key Features:**
    - **Professional Dubbing Studio:** Tab-based Gradio UI for SRT management.
    - **Hybrid Architecture:** Intelligent auto-switching between High-Quality Cloud and Robust Local models.
    - **Termux Optimized:** Strict RAM management (LRU Caching) and Asyncio support for mobile performance.
    - **Developer Grade:** Structured logging and full type hinting.

## Directory Structure

- `tts_gui.py`: The Professional Gradio-based Web UI (Dark Theme).
- `tts_orchestrator.py`: Core multi-lingual engine with Hybrid routing.
- `tts_edge.py`: Online Neural Voice engine (Microsoft Edge-TTS).
- `tts_mms.py`: Offline Local Voice engine (Meta MMS-TTS).
- `tts_espeak.py`: Low-resource CPU engine (Espeak-NG).
- `tts_logger.py`: Centralized structured logging module.
- `tts_utils.py`: Unicode segmentation and audio utilities.
- `requirements.txt`: Locked dependency versions (Termux-safe).
- `build_dist.sh`: Automated Termux distribution packager.
- `setup_termux.sh` / `install.sh`: Setup scripts for dependencies and models.
- `GEMINI.md`: Project documentation and guardrails.

## Building and Running

### Setup
- **Ubuntu/Linux:** 
  ```bash
  source venv/bin/activate
  pip install transformers torch scipy numpy langdetect
  ```
- **Termux:** `bash setup_termux.sh` (ensure `numpy` and `langdetect` are included).

### Running
- **Interactive CLI:** `python3 tts_interactive.py`
- **Multi-lingual Synthesis:** `python3 tts_orchestrator.py`

## Development Conventions

- **Language Support:** Use ISO 639-3 codes for model identifiers (`facebook/mms-tts-[ISO_CODE]`).
- **Orchestration:** Use `tts_orchestrator.py` for mixed-language content. Segment text by Unicode blocks rather than probabilistic detection where possible.
- **Dependencies:** 
  - `transformers`, `torch`, `scipy`, `numpy` (Core)
  - `langdetect` (Orchestration)
- **Adding Languages:** Always verify model IDs on the [Hugging Face Hub](https://huggingface.co/models) before adding to `SCRIPT_TO_LANG` in `tts_orchestrator.py`.
- **Lazy Imports:** Heavy libraries must be imported inside functions.
- **Unicode:** All I/O uses `utf-8`.
