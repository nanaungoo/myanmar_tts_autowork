# Project Detail Information V1: Document-Driven Architectural & Historical Synopsis

This document provides a highly detailed synthesis of the project state, architectures, protocols, workflows, and development history of the **Myanmar Text-to-Speech (TTS) & Cinematic Dubbing Studio**. It compiles and reconciles all knowledge contained in `GEMINI.md`, `architecture_walkthrough.md`, `LEARNING_JOURNAL.md`, and `TODO.md` up to the current session (May 20, 2026).

---

## 🗺️ 1. Core Architectural & System Blueprint

The Myanmar TTS & Cinematic Dubbing Studio is a production-grade, offline-first hybrid speech synthesis suite and multi-actor film dubbing application. The system is designed to run seamlessly on both standard Ubuntu/Linux workstation environments and highly resource-constrained mobile Termux environments on Android.

### 🏛️ High-Level Topology & Flow
The application decouples input processing, state tracking, automated AI translation, real-time multimodal synthesis, traditional offline rendering, and audio mastering into isolated, single-responsibility modules:

```mermaid
graph TD
    %% Source
    A[Original Media: Video/Audio/SRT] -->|FFmpeg Convert| B(tts_transcriber.py)
    B -->|Vosk Speech-to-Text| C[Original Timeline Subtitles]
    B -->|FFmpeg Audio Slices| D[Prosody Reference Clips]

    %% Storage & UI
    C -->|Subtitles & Metadata| DB[(SQLite DB: tts_db.py)]
    D -->|Audio References| DB
    UI(tts_gui.py Gradio Web UI) <-->|Persist State| DB

    %% Automated Workflow Routes
    DB -->|Fetch Subtitles| T(tts_translator.py)
    T -->|RateLimiter Verification| RL[SQLite RateLimiter]
    T -->|Gemini REST Translation| DB

    %% Processing Tracks
    UI -->|AI-First WebSocket Track| AI(tts_ai_first.py)
    UI -->|Traditional Standard Track| ORCH(tts_orchestrator.py)

    %% AI-First Track details
    AI -->|Fetch References| D
    AI -->|WebSocket Connection| WS[Gemini Live API WebSocket]
    WS -->|24kHz Raw Audio Output| AI
    AI -->|Post-Process Librosa/OLA| ALIGN[Aligned Dubbed WAVs]
    AI -->|REST Transcription Verification| VERIFY(Gemini 3.1 Flash Lite)
    VERIFY -->|As-Spoken Script| DB

    %% Traditional Standard Track details
    ORCH -->|Unicode script detection| SEG[Unicode Segmenter: tts_utils.py]
    SEG -->|Burmese Script block| MMS(tts_mms.py Meta MMS-TTS)
    SEG -->|Latin/English block| EDGE(tts_edge.py Microsoft Edge-TTS)
    SEG -->|Fallback block| ES(tts_espeak.py Espeak-NG)

    %% Master Assembly
    ALIGN & MMS & EDGE & ES -->|Adjust Speed/Pitch/Vol| Multipliers[Vocal DSP Engine]
    Multipliers -->|Cinematic Blend Overlap decay| Blend[Cinematic Blend Controller]
    Blend -->|Combine Backing Music| BGM[BGM Backing Audio Mixer]
    BGM -->|Dubbed Master Track Mixdown| OUT[Final Master Dubbed Movie]
```

### 🗂️ Module Map and Technical Responsibilities
*   **`tts_gui.py`:** A responsive, dark-themed dashboard written in Gradio. It provides a tab-based workflow layout separating **Transcriber**, **Translator**, **AI-Auto**, **Dubbing Studio**, **Standard Render**, **Voice Sandbox (Audition)**, and **System Settings**.
*   **`tts_db.py`:** The centralized SQLite persistence layer mapping project files, character casting rosters, speech variables, as-spoken dialogue scripts, and API usage stats to `~/.myanmar_tts.db` in a thread-safe manner.
*   **`tts_transcriber.py`:** Slices media inputs using localized FFmpeg commands and conducts offline speech-to-text (STT) timeline extraction using local Vosk model weights.
*   **`tts_translator.py`:** Controls context-aware subtitle translation, video narrative recap compilation, and scene analysis using Google GenAI APIs, backed by a sliding-window rate limiter.
*   **`tts_ai_first.py`:** The multimodal cinematic dubbing engine. It establishes bidirectional WebSocket pipes with the Gemini Live API (`gemini-3.1-flash-live-preview`), feeds target Burmese texts alongside original English WAV references to extract dubbed Burmese voices matching the actors' emotional prosody, and performs time-alignment.
*   **`tts_orchestrator.py`:** Standard multi-lingual routing engine. Divides sentences by Unicode ranges (Burmese range `\u1000-\u109F` vs Latin/English script) and dispatches fragments to specialized local or online engines.
*   **`tts_mms.py`:** Localized offline high-quality TTS utilizing Meta's MMS-TTS (VITS) models (`facebook/mms-tts-mya`), performing tensor calculations with lazy initialization to restrict memory consumption.
*   **`tts_edge.py`:** Web-based high-fidelity Microsoft Edge-TTS client featuring native server-side speech rate modulation (`+0%` to `+100%`) and a local caching subsystem.
*   **`tts_espeak.py`:** System integration wrapper around the highly efficient CPU-based `espeak-ng` binary as an emergency localized offline fallback.
*   **`tts_utils.py`:** Host of core utility utilities, including high-fidelity wav writer scripts, subtitle parser modules, clean srt regex filters, and DSP audio stretch algorithms.
*   **`tts_logger.py`:** Central telemetry dispatch system storing standardized developer execution details in `logs/system.log`.

---

## 💾 2. The Persistence Layer: SQLite DB Schema & State Consistency

All project timeline variables are backed up to a central SQLite database. The structural schema maps as follows:

1.  **`projects` Table:** Holds project ID, primary folder namespace, source reference audio configurations, and timestamps.
2.  **`project_lines` Table:** Manages the sequential dubbing board timeline containing:
    *   `idx`: Line index (integer).
    *   `start`, `duration`: Exact budget time parameters.
    *   `source_text`: Cleaned English source text.
    *   `myanmar_text`: Contextually translated target Burmese script.
    *   `as_spoken_text`: The verbatim text actually spoken by the AI actor during synthesis.
    *   `voice`, `persona`: Designated speaker assignment parameters.
    *   `speed`, `pitch`, `vol`: Fine-tuned DSP modification coefficients.
    *   `audio_path`: Absolute path location of the rendered audio wav segment on disk.
3.  **`character_registry` Table:** Maps character IDs to:
    *   `name`: Speaking character identifier (e.g. `Speaker A`).
    *   `gender`, `assigned_voice`, `persona_description`: Casting setup profiles.
    *   `line_ids`: Serialized integer list of dialogue row IDs assigned to this cast profile.
4.  **`ai_usage_logs` Table:** Records sliding-window counts of daily tokens and calls (`RPM`, `TPM`, `RPD`) across active API endpoints for rate monitoring.

---

## 🚀 3. Dual-Engine Synthesis & Dubbing Workflows

The platform organizes its synthesis pathways into two distinct strategies:

### Track A: AI-First Multimodal Dubbing Engine (`tts_ai_first.py`)
This pathway leverages Gemini's native audio-modality websocket loop to execute high-fidelity prosody cloning:
1.  **Decoupled Parallel Translation:** The source English segment is contextually translated into Burmese using a low-latency model (`gemini-3.1-flash-lite`) using strict Pydantic schemas that enforce length constraints matching the timing bounds.
2.  **Bidirectional Live WebSockets:** Opens an asynchronous live session (`client.aio.live.connect`) using `gemini-3.1-flash-live-preview`.
3.  **Emotional Prosody Transfer:** The engine sends the original English reference WAV bytes alongside target Burmese dialogue sentences, designated prebuilt voice strings (`Aoede`, `Kore`, `Puck`, `Charon`, `Fenrir`), and emotional instructions. The Gemini Live model listens to the vocal qualities of the original audio and generates Burmese speech matching the reference emotions (anger, fear, laughter, whispers).
4.  **Alignment Strategies:**
    *   *Natural Pitch-Preserving Time-Stretch:* Synthesized audio is time-stretched using Librosa's phase-vocoder or local Overlap-Add (OLA) scaling to match the timeline duration without mutating the voice pitch.
    *   *Pure Natural AI Voice (No Crop/Pad/Stretch):* Completely bypasses local digital signal processing (DSP) to deliver raw, unaltered audio from the WebSocket socket, using silence-padding or tail-cropping as necessary.
5.  **As-Spoken Capture Loop:** Immediately after segment wav creation, the audio is uploaded to the Google Files API, transcribed verbatim by `gemini-3.1-flash-lite`, stored as `as_spoken_text`, and deleted from cloud storage.

### Track B: Standard Hybrid Rendering Engine (`tts_orchestrator.py`)
Designed for offline execution on low-spec units or standard TTS:
1.  **Unicode Parsing:** Inspects incoming characters on the fly.
2.  **Orchestrator Routing:**
    *   *Myanmar text* is routed either to Microsoft Edge-TTS (`my-MM-NilarNeural`) or local offline MMS-TTS VITS models.
    *   *Latin/English script* goes to online Edge English voices or offline CPU `espeak-ng`.
3.  **Local VITS Caching:** Utilizes localized PyTorch Transformer models, loading model weights lazily into RAM only when Burmese segments occur and utilizing an LRU caching system to purge weights when memory limits are reached.

---

## 🎛️ 4. Dubbing Studio Tuning & Mastering Pipelines

The Dubbing Studio focuses on precision post-processing and final timeline compilation:
*   **Tactile Stepper Controls:** Sliders for Speed, Pitch, and Volume are augmented with micro-stepper buttons (`➕` / `➖`) for adjustments (+/- 0.1 for speed/vol, +/- 1 semitone for pitch), ensuring ease of use on touch devices.
*   **Surgical Single-Line Regeneration:** If a director alters the Burmese text, character voice, or emotional preset of a specific line in the editor, clicking "🔄 Regenerate Selected Voice Segment" invokes the Gemini Live WebSocket override loop to update only that segment wav on disk, then automatically re-transcribes the new segment and updates all UI tables.
*   **High-Fidelity Resampling Order:** All vocal multipliers (Librosa time-stretching and pitch-shifting) are computed at the segment's native high sample rate (24kHz/48kHz) *before* downsampling to the 16kHz master track rate, preventing digital clipping and artifacts.
*   **Cinematic Blend Mode:** During master timeline compiling, this feature permits adjacent speech segments to naturally overlap and decay organically rather than being forcefully truncated, preserving natural dialogue pacing.
*   **Bidirectional Subtitle Conformance:** Under the AI-Auto or Dubbing tab, clicking "✍️ CONFORM SUBTITLES TO VOICE" instantly copies all verbatim As-Spoken script outputs over the primary translated target columns. This updates the active database state and dynamically refreshes the AI-Auto review board, Dubbing Timeline, and Video Prompter SRT tables simultaneously, backed by a 20-snapshot in-memory Undo Stack.

---

## 🛡️ 5. Operational Resilience & Rate Limiting

The application incorporates architectural safeguards to prevent rate limit exhaustion and network timeouts:
*   **Central SQLite RateLimiter:** Prevents API limit exhaustion (RPM, TPM, RPD) by intercepting REST translation and WebSocket synthesis requests, suspending execution when approaching quotas.
*   **VTR-Style Exponential Backoff:** Employs a sequence of retries (`2s`, `4s`, `8s`) to absorb temporary network interruptions.
*   **Global Connection Semaphore:** Limits standard online speech queries to serial execution, avoiding parallel connection blockages.
*   **180s Network Ingestion Timeout:** Configures translation requests to allow up to 180 seconds for context-heavy REST queries containing massive reference files.

---

## 📱 6. Mobile & Termux Portability Constraints

*   **LRU Caching:** Restricts concurrent active local PyTorch models in memory (`MAX_MODELS_IN_RAM = 2`), executing `gc.collect()` and purging weights to maintain RAM usage below 100MB on mobile hardware.
*   **Automated Setup (`setup_termux.sh`):** Configures precompiled Android-ready dependencies (`python-torch`, `python-tokenizers`) via the Termux User Repository (TUR), handles `ANDROID_API_LEVEL` variable adjustments, pre-downloads the 500MB Meta MMS-TTS offline weights, and uninstalls `hf-xet` to avoid Android download crashes.
*   **CPU Auto-Bypass:** System falls back to CPU tensor computation when CUDA is absent.

---

## 📜 7. Summarized Development Milestone History

Reconstructed chronologically from the `LEARNING_JOURNAL.md` and `TODO.md` entries:
*   **Milestones 1-10:** Isolated workspace created (`venv`); MMS-TTS integrated; script segmenters developed; custom Termux TUR scripts set up to handle Android build errors; Chinese model support added using `vits-cmn` and `pypinyin`.
*   **Milestones 11-20:** dynamic INT8 quantization researched; ONNX runtime model exports implemented (saving model weights down to 55MB and achieving a 25% inference speed boost); centralized `History` class integrated; desktop shell scripts and `./start` port check-and-kill commands configured.
*   **Milestones 21-30:** Text cleaners using regex developed; safety speed limits capped at 2.2x to prevent timing compression glitches; multi-speaker dialogue detection incorporated; line preview components added.
*   **Milestones 31-40:** Hybrid online/offline engine routing finalized; asynchronous native engines written; Librosa phase vocoder stretching integrated; MD5 hash cache system created for Edge-TTS; debugging metrics outputted.
*   **Milestones 41-50:** Safe Text Mode developed to prevent Gradio character corruption; two-pass Edge-TTS native speed routing integrated; hierarchy reorganized into Synthesis Strategy and Local Engine; mobile stepper UI designed; SQLite database manager deployed.
*   **Milestones 51-60:** Exponential backoff and semaphores built; Gemini 3.1 Flash REST integration prototyped; Prosody Bridge emotion-transfer module built; Cast Mode casting registries constructed; WebSocket atomic-turn retry mechanisms implemented.
*   **Milestones 61-70:** AI-Auto review board added; scene grouper developed; prompter timeline board added; prompt configurations relocated out of global settings into contextual panels; dedicated stacked line-voice players added; all legacy Rust codes cleanly purged.
*   **Milestones 71-80 (Recent):** Verified E2E actor casting and review table synchronization; resolved WebSocket emoji string mapping errors; fully migrated the standard REST endpoint synthesis to the new official `google-genai` Python SDK; resolved registry dictionary loading bugs; integrated the As-Spoken script conformance engine with 20-snapshot transaction rollbacks.
