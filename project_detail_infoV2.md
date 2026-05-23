# Project Detail Information V2: Deep-Dive Codebase Synthesis & Developer Manual

This document provides the definitive, E2E architectural mapping, codebase breakdown, and structural handbook for the **Myanmar Text-to-Speech (TTS) & Cinematic Dubbing Studio**. It synthesizes all analysis of active code files, history logs, database layouts, and project roadmaps up to the current session (May 20, 2026).

---

## 🗄️ 1. Complete Database Schema & Migration Matrix (`tts_db.py`)

The application's SQLite persistence engine is fully thread-safe and acts as the single source of truth (SSOT) for workspace state. The database is initialized at `~/.myanmar_tts.db` (or custom paths in Termux).

```mermaid
erDiagram
    projects {
        integer id PK
        text name
        text source_file
        datetime created_at
        datetime updated_at
    }
    project_lines {
        integer id PK
        integer project_id FK
        integer line_index
        real start_sec
        real duration_sec
        text text
        text voice
        integer pitch
        real volume
        text ref_audio
        integer scene_id
        text persona
        real speed
        text source_text
        text as_spoken_text
    }
    character_registry {
        integer id PK
        integer project_id FK
        text character_name
        text gender
        text voice_name
        text persona
        text line_ids
        datetime updated_at
    }
    scene_analysis {
        integer id PK
        integer project_id FK
        text scene_id
        text video_prompt
        text narrative_recap
        text recap_audio_path
        datetime updated_at
    }
    history {
        integer id PK
        text text
        text source
        datetime timestamp
        real duration
        text output_path
        text info
    }
    ai_usage_log {
        integer id PK
        text vendor
        text model
        integer tokens
        datetime timestamp
    }
    settings {
        text key PK
        text value
    }

    projects ||--o{ project_lines : "has lines"
    projects ||--o{ character_registry : "contains cast"
    projects ||--o{ scene_analysis : "contains scenes"
```

### 🧬 Table Specifications & Migrations
The database schema has undergone multiple iterative migrations, all structured defensively using `try/except` operational bypasses during initialization:
*   **`projects`**: Maps active workspace projects. Supports media source tracking via `source_file`.
*   **`project_lines`**: The timeline state table. Migrations have added `ref_audio` (prosody reference path), `scene_id` (scene grouping), `persona` (emotional tags), `source_text` (unmodified original translation), `speed` (offline DSP rate multiplier), and `as_spoken_text` (actual transcribed vocalization).
*   **`character_registry`**: Maps scanned or manually registered actors. Stores a serialized JSON string array of dialogue line indices in `line_ids`.
*   **`scene_analysis`**: Contains Video Prompter intelligence data, uniquely constraint-mapped per `(project_id, scene_id)` composite keys.
*   **`ai_usage_log`**: Session-agnostic telemetry tracking used by the RateLimiter to enforce sliding-window constraints.

---

## 📡 2. Dual-Engine Architecture & Synthesis Pipelines

The core synthesis routing is divided between a standard hybrid multi-lingual orchestrator and the state-of-the-art AI-First Multimodal engine.

### A. Traditional Multi-lingual Orchestrator (`tts_orchestrator.py`)
Divides input text into logical segments based on Unicode blocks and routes them to script-specific backend engines:
1.  **Unicode Segmentation (`tts_utils.py`)**: Identifies blocks of text (Burmese script `\u1000-\u109F`, Latin characters for English, and scripts like Thai, Vietnamese, Korean, and Chinese).
2.  **Engine Dispatching**:
    *   **Meta MMS-TTS (`tts_mya` or `tts_mms.py`)**: Local high-quality offline VITS model. Initialized lazily. Employs an OrderedDict cache (`MAX_MODELS_IN_RAM = 2`) that runs garbage collection and purges model weights when limits are reached to maintain a mobile-safe footprint (<100MB).
    *   **Microsoft Edge-TTS (`tts_edge.py`)**: Cloud-based neural voice synthesizer. Uses a global connection semaphore (`online_semaphore = asyncio.Semaphore(1)`) to avoid IP blocking, and supports a local MD5-hash cache.
    *   **Espeak-NG (`tts_espeak.py`)**: Low-resource offline fallback for Latin/English scripts.
    *   **Chinese VITS (`vits-cmn`)**: Pre-processes characters into Pinyin tones (`pypinyin`) before running tensor generation.
3.  **Failsafe Redirection**: If a user selects an online neural voice but connection fails, the system automatically redirects to the local MMS-TTS offline engine.

### B. AI-First Multimodal Dubbing Engine (`tts_ai_first.py` & `tts_gemini_live.py`)
Executes real-time emotional prosody transfer and time-alignment using official Google GenAI WebSocket loops.

```
       [Source Media Segment]  ---> Sliced WAV File (16kHz PCM)
                                            |
       [Target Burmese Text]   ---> WebSocket Prompt Payload
                                            |
                                            v
                      [Gemini Live API WebSocket Session]
                                            |
                                            v
                                Raw Audio Output (24kHz PCM)
                                            |
        ____________________________________v____________________________________
       |                                                                         |
   [Stretch Mode (OLA)]                                                    [Pure Natural Mode]
       |                                                                         |
   Time-stretches audio to match duration.                              Pads with silence or clips tail.
   Preserves emotional pitch.                                           Unaltered voice fidelity.
       |_________________________________________________________________________|
                                            |
                                            v
                            [Verbatim Transcription Loop]
                                (Gemini 3.1 Flash Lite)
                                            |
                                            v
                                 SQLite `as_spoken_text`
```

1.  **Parallel Translation**: The source English text is translated into natural, colloquial Burmese using the low-latency `gemini-3.1-flash-lite` REST interface. Length is constrained according to the segment's duration budget (using a strict Burmese syllable multiplier cap of `duration * 4`).
2.  **Bidirectional Live Session**: Establishes an asynchronous WebSocket connection (`client.aio.live.connect`) using `gemini-3.1-flash-live-preview`.
3.  **Prosody Cloned Synthesis**: Sends raw audio reference bytes (converted to 16kHz mono PCM) alongside the target translated Burmese text and emotional presets. Gemini analyzes the source pacing, intonation, and tone, then synthesizes Burmese speech matching that exact delivery.
4.  **Vocal Speed Alignment Strategies**:
    *   **OLA / Librosa Time-Stretching**: Stretches the output audio length to match the SRT duration budget within a safe cap of `1.25x`, preserving pitch and emotional characteristics.
    *   **Pure Natural AI Voice**: Bypasses stretching DSP altogether to prevent voice distortion, instead utilizing silence padding or tail cropping to lock the segment to the timeline.
5.  **As-Spoken Script Capture**: Transcribes the generated segment verbatim using `gemini-3.1-flash-lite` (via cloud upload, generate, and instant file purge). Saves the result to the SQLite `as_spoken_text` column.
6.  **Resilience Handlers**:
    *   **Segment-Level Retry**: 3-attempt loop with exponential backoff (`2s`, `4s`, `8s`) to absorb WebSocket dropouts.
    *   **Batch Checkpoint Resume**: Skips lines already rendered and stored in SQLite.
    *   **Post-Batch Recovery Pass**: Automatically executes up to 2 recovery loops to re-synthesize any failed segments.

---

## 🎛️ 3. Dubbing Studio Mastering & Signal Flow

The Dubbing Studio operates as a decoupled timeline mastering workspace:

```
[Row Segment WAVs (24kHz/48kHz)] 
       |
       v
[Librosa DSP Multipliers] ---> High-Fidelity Speed / Pitch modifications computed at native SR
       |
       v
[Native Sample Interpolation] ---> Resampled to 16kHz Master Sample Rate (prevents clipping)
       |
       v
[Cinematic Blend Controller] ---> Segments overlap and decay organically (no hard truncation)
       |
       v
[FFmpeg Backing Mixer] ---> Combined with Background Music (BGM)
       |
       v
[Final Master Dubbed Movie]
```

### 🎚️ Precision Editing Step
*   **Tactile Steppers**: Replaces fine sliders with `➕` / `➖` micro-stepper buttons for Volume, Pitch, and Speed adjustments, ensuring ease of use on mobile/Termux screens.
*   **Surgical Voice Regeneration**: Triggered via "🔄 Regenerate Selected Voice Segment". If a director modifies the translated Burmese script, assigned voice, or emotional persona of a specific line, the system slices that line's original audio, runs the WebSocket override loop, and overwrites only that segment WAV on disk, dynamically updating all tables.

---

## 🏗️ 4. E2E Bidirectional Event Loop & Reactivity (`tts_gui.py`)

All workspace tabs (Transcriber, Translator, AI-Auto, Standard Render, Dubbing Studio, Video Prompter) operate under a synchronized global state.

```mermaid
sequenceDiagram
    participant User
    participant AI-Auto Tab
    participant Dubbing Tab
    participant Prompter Tab
    participant SQLite DB

    User->>AI-Auto Tab: Click "✍️ CONFORM SUBTITLES TO VOICE"
    AI-Auto Tab->>SQLite DB: push_undo_snapshot()
    AI-Auto Tab->>SQLite DB: Save conformed text to project_lines
    SQLite DB-->>AI-Auto Tab: Commit Successful
    AI-Auto Tab->>Dubbing Tab: Reconstruct srt_df (Updates srt_table)
    AI-Auto Tab->>Prompter Tab: Reconstruct prompter_srt_df (Updates prompter_srt_table)
    AI-Auto Tab->>AI-Auto Tab: Reconstruct review_df (Updates review_table)
    Note over AI-Auto Tab, Prompter Tab: All visual timelines refreshed in-place
```

### 🧠 Workspace State & Sync Routines
*   **`connect_global_workspace`**: A single-pass database query that loads all project parameters, caches original translations in `self.source_text_cache`, maps generated segments in `self.as_spoken_map`, and populates every tab's DataFrame dynamically.
*   **`save_project` / `sync_table_to_state`**: Implements index-agnostic column membership tests (`if "ColName" in row`) to securely update database lines without position-shifting or field-subsetting crashes.
*   **Bidirectional Subtitle Conformance**: When `conform_project_subtitles_ui` is invoked, it writes As-Spoken script outputs over translated target columns, pushes the active schema state to a 20-snapshot in-memory Undo Stack, and dynamically refreshes the AI-Auto review board, Dubbing Timeline, and Video Prompter SRT tables simultaneously in a single event turn.
*   **Zero-Type Casting Inspector**: Provides real-time reactive voice casting dropdown presets, letting directors assign actors to multiple checked lines at once, instantly recalculating character line counts.

---

## 📱 5. Operational Resilience & Termux Constraints

The system is engineered for stability under hardware constraints:
*   **Rate Limits Enforcer**: An SQLite-backed quota manager that monitors request frequency (RPM/TPM/RPD) and delays outgoing REST/WebSocket payloads when approaching limits.
*   **180s Translation Timeout**: Set via `requests.post(..., timeout=180)` in `tts_translator.py` to allow ample time for translating context-heavy files with base64 audio attachments.
*   **Termux Pre-downloads**: Model downloading scripts pre-fetch MMS-TTS weights and leverage TUR (`python-torch`, `python-tokenizers`) to bypass Android compiler blockages.

---

## 🛠️ 6. Codebase Diagnostics & Unit Verification

The suite includes built-in diagnostic and validation scripts:
*   **`tts_diagnostic.py`**: E2E check checking network availability, MMS weights, Vosk directories, and Gemini API keys.
*   **`verify_accuracy.py`**: Synthesizes test sequences to check latency and signal quality.
*   **`stress_test_audio.py`**: Runs concurrent DSP pipelines to test processor load.
*   **`benchmark_onnx.py`**: Compares PyTorch and ONNX speedups.
*   **`convert_fp16.py`**: Downscales model weights for mobile efficiency.
