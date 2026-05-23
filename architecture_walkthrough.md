# Myanmar TTS & Cinematic Dubbing Studio: Architectural Blueprint & System Design

> [!NOTE]
> This document provides a comprehensive technical walkthrough of the Myanmar TTS Professional Dubbing Studio. It details how the different modular subsystems—SQLite persistence, transcription timelines, Gemini Live AI-First Dubbing, and script-based routing—work in harmony.

---

## 🗺️ System Architecture Diagram

```mermaid
graph TD
    %% Inputs and Transcription Phase %%
    A[Original Media: Video/Audio/SRT] -->|FFmpeg Convert| B(tts_transcriber.py)
    B -->|Vosk Speech-to-Text| C[Original Timeline Subtitles]
    B -->|FFmpeg Audio Slices| D[Prosody Bridge Reference Clips]
    
    %% Storage & Orchestration Layer %%
    C -->|Store Subtitles & Meta| DB[(SQLite Database Manager: tts_db.py)]
    D -->|Associate Audio Paths| DB
    
    %% GUI Tabs Orchestrator %%
    UI(tts_gui.py Gradio Web UI) <-->|Query & Persist State| DB
    UI -->|Interactive Controls & Multi-Actor casting| ACT[Character Casting Registry]
    UI -->|Local DSP Multipliers| Sliders[Vocal Pitch & Speed Sliders]
    UI -->|Undo Snapshot Triggers| UndoStack[20-Snapshot Undo Transaction Stack]
    
    %% Automated Translation Flow %%
    DB -->|Fetch Subtitles| T(tts_translator.py)
    T -->|Check Quotas & Tokens| RL[sliding-window RateLimiter]
    T -->|Gemini API REST Translation| DB
    
    %% Synthesis Decisions Pathways %%
    UI -->|Option A: Multimodal AI-First| AI(tts_ai_first.py)
    UI -->|Option B: Traditional Hybrid| ORCH(tts_orchestrator.py)
    
    %% Pathway A: AI-First Pipeline %%
    AI -->|Fetch Reference Clips| D
    AI -->|Parallel Translate Call| TR[Gemini 3.1 Flash-Lite]
    TR -->|Burmese Instructions & Style Cues| WS[Gemini Live API WebSocket]
    AI -->|GenAI Python SDK Live connection| WS
    WS -->|Burmese Audio + Pitch/Emotion Cues| AI
    AI -->|REST Upload Verification| VERIFY(Gemini 3.1 Flash Lite)
    VERIFY -->|As-Spoken Dialogue Script| DB
    AI -->|Post-Process Local DSP| PP[Post-Synthesis Layer]
    PP -->|Librosa HQ OLA Stretch/Crop/Pad| ALIGN[Aligned Wav Clips]
    AI -->|Fail-Recovery Pass| REC[Phase 9 Recovery Manager]
    
    %% Pathway B: Standard Render Engine %%
    ORCH -->|Parse character ranges| SEG[Unicode Segmenter: tts_utils.py]
    SEG -->|Burmese Script block| MMS(tts_mms.py Meta MMS-TTS)
    MMS -->|Lazy-load PyTorch Weights| RAM[LRU Weight Caching System]
    SEG -->|Burmese Script fallback| EDGE(tts_edge.py Microsoft)
    SEG -->|Latin/English blocks| ES(tts_espeak.py Espeak-NG Failsafe)
    
    %% Timeline Assembly and Mastering %%
    ALIGN & MMS & EDGE & ES -->|Adjust Pitch & Speed DSP| Multipliers[Vocal DSP Engine]
    Multipliers -->|Decay Overlapping dialog| Blend[Cinematic Blend Mode Check]
    Blend -->|Mix background tracks| BGM[BGM Backing Audio Mixer]
    BGM -->|Synthesize final master timeline| MASTER(compile_master_timeline_ui)
    MASTER -->|Dubbed Master Track Playback| OUT[Final Dubbed Master Movie Mixdown]
    
    %% Logs & Monitoring %%
    DB & T & AI & ORCH & MASTER -->|Telemeter telemetry| LOG[tts_logger.py Central logging]
```

---

## 🗂️ 1. Core Module Directories & Roles

The system is built on a highly modular, decoupled architecture where each module holds single-responsibility for its operational scope:

| Module File | System Role | Primary Architectural Tech Stack |
| :--- | :--- | :--- |
| **[tts_gui.py](file:///home/nanaungoo/project/myanmar-tts/tts_gui.py)** | The main Graphical Web UI interface | Gradio, Dark Theme styling, reactive event maps |
| **[tts_db.py](file:///home/nanaungoo/project/myanmar-tts/tts_db.py)** | Central SQLite Persistence Layer | `sqlite3`, thread-safe wrappers, JSON serialization |
| **[tts_transcriber.py](file:///home/nanaungoo/project/myanmar-tts/tts_transcriber.py)** | Audio processing, slicing, and transcription | Vosk Offline, FFmpeg wrapper, raw 16kHz PCM |
| **[tts_translator.py](file:///home/nanaungoo/project/myanmar-tts/tts_translator.py)** | Context translation, rate limiters, video prompts | Google GenAI SDK, sliding-window RateLimiter |
| **[tts_ai_first.py](file:///home/nanaungoo/project/myanmar-tts/tts_ai_first.py)** | AI-First Multimodal Dubbing Engine | Google GenAI Live (WebSockets), Librosa OLA stretch |
| **[tts_orchestrator.py](file:///home/nanaungoo/project/myanmar-tts/tts_orchestrator.py)** | Standard Render engine (Hybrid Router) | Unicode segmenters, language routing algorithms |
| **[tts_edge.py](file:///home/nanaungoo/project/myanmar-tts/tts_edge.py)** | Online High-Quality Speech Synthesis | `edge-tts` (Microsoft Neural Voice Engine) |
| **[tts_mms.py](file:///home/nanaungoo/project/myanmar-tts/tts_mms.py)** | Local Offline High-Quality Voice | Meta MMS-TTS VITS model (PyTorch, Transformers) |
| **[tts_espeak.py](file:///home/nanaungoo/project/myanmar-tts/tts_espeak.py)** | Ultra-lightweight CPU Failsafe | `espeak-ng` system binary integrations |

---

## 💾 2. The Database & State Persistence Layer (`tts_db.py`)

All state tracking is consolidated in a central, local SQLite database located at `~/.myanmar_tts.db` managed by [DatabaseManager](file:///home/nanaungoo/project/myanmar-tts/tts_db.py). This layer completely eliminates memory-leak issues in highly concurrent environments (like mobile Termux or web servers):

1. **Table Schema Structures:**
   * `projects`: Stores project names, source audio file paths, active timeline settings, and creation timestamps.
   * `project_lines`: Stores individual subtitle timeline lines: 0-based indices, exact start/duration budgets, source (English) text, translated (Myanmar) text, custom vocal adjustments, and generated audio paths. It features the new `as_spoken_text` column to retain raw speech verification scripts.
   * `character_registry`: Manages character rosters, mapping character names (e.g. *Speaker A*), genders, assigned cinematic voices, persona descriptions, and integer list arrays (`line_ids`) of their speaking lines.
   * `ai_usage_logs`: Tracks daily token and request consumption (`RPM`, `TPM`, `RPD`) across vendors (Gemini, Anthropic, DeepSeek, etc.).
2. **Safe Serialization Protocol:**
   Lists and configurations (like speaker-dialogue associations) are serialized as stringified JSON. The loader implements explicit type castings (`str()`, `float()`, `int()`) with `None`/`NaN` safeguards to prevent Gradio frontend DataFrame parser serialization hangs.

---

## ⚡ 3. Dual-Engine Dubbing & Synthesis Strategy

The Studio supports two completely independent pipelines to provide both state-of-the-art cinematic dubbing and robust offline capabilities:

### Path A: AI-First Multimodal Dubbing (`tts_ai_first.py`)
This engine utilizes Google’s advanced multimodal Live capabilities to achieve high-fidelity actor emotional cloning:
1. **Parallel Segment Translation:** First, standard translation is performed on a sliced audio segment using `gemini-3.1-flash-lite` (via the official SDK client `client_t.models.generate_content`) to produce Burmese text within timing limits.
2. **Live WebSocket Session:**
   The engine opens a bidirectional WebSocket connection to the Gemini Live SDK (`gemini-3.1-flash-live-preview`).
3. **Emotional Prosody Matching:**
   It sends the **original English audio WAV bytes** along with the target Burmese text, the selected cinematic voice, and emotional presets. Gemini Live *listens* to the actor's original voice characteristics (anger, joy, whispers) and *synthesizes* identical emotional prosody in the target Burmese voice!
4. **HQ Duration Lock:**
   The returned audio is passed to a local **Overlap-Add (OLA) time-stretcher** (Librosa) that aligns the spoken Burmese audio exactly to the timeline duration budget without altering pitch.

### Path B: Standard Hybrid Rendering (`tts_orchestrator.py`)
For offline execution (such as Termux/Android environments) or multi-lingual content:
1. **Unicode Segmenter:** An orchestrator analyzes mixed script texts (e.g. sentences containing both Burmese and English) by Unicode block ranges.
2. **Language Routing:**
   * *Myanmar Unicode characters* are routed to local **MMS-TTS** (`facebook/mms-tts-mya`) or online Edge-TTS (`my-MM-NilarNeural`).
   * *Latin/English characters* are routed to online English voices or local **Espeak-NG**.
3. **Local VITS TTS (`tts_mya.py`):** Heavyweight PyTorch Transformers are loaded lazily inside function boundaries to minimize idle RAM overhead down to <100MB on low-end devices.

---

## 🎙️ 4. As-Spoken Script Capture & Conformance Engine

The **As-Spoken Script Capture & Conformance Engine** introduces a comprehensive feedback loop that transcribes the actual voice generated by the Gemini Live actor (`as_spoken_text`), displays it on the UI across the workflow tables (AI-Auto and Dubbing Studio tabs), and provides a `✍️ CONFORM SUBTITLES TO VOICE` button to synchronize target captions directly with the spoken dialogue.

### A. Architectural Execution Flow:
1. **Multimodal Synthesis**: Gemini Live (`gemini-3.1-flash-live-preview`) receives the original context and target translation, then synthesizes Burmese speech. Due to the natural fluidity of conversational models, the output audio segment might contain minor phrasing variations or local fillers.
2. **REST-Based Decoupled Transcription**: Immediately after writing the synthesized audio file (`seg_xxxx.wav`) locally, the backend uploads the file to the Google Files API and invokes `gemini-3.1-flash-lite` using a strict word-for-word Burmese transcription prompt.
3. **Quarantined Cleanup**: Immediately after transcription is completed, the file is securely deleted from the cloud files registry to minimize storage quotas and maintain security.
4. **Data Sync**: The resulting `as_spoken_text` is saved to the SQLite `project_lines` table and mapped directly back to the active UI DataFrames.

### B. UI/UX Conformance and Live Preview:
* **As-Spoken Columns**: Both the `🚀 AI-Auto` and `🎬 Dubbing Studio` timeline tables display the exact synthesized dialogue side-by-side with the written translation.
* **Live Text Preview Box**: When a line is selected in the Dubbing Studio editor, the `🎙️ As-Spoken Script (Read-Only)` text area displays the performance preview right beside the audio player.
* **One-Click Conformance**: Clicking `✍️ CONFORM SUBTITLES TO VOICE` copies all captured As-Spoken text directly into the primary target subtitle column (`Myanmar Text`/`Text`), syncing your sub file perfectly to what is actually heard in the master mix. This action is fully linked to the 20-snapshot Transaction Undo Stack for immediate rollbacks.

---

## 🎙️ 5. Audio Transcription & Timeline Slicing (`tts_transcriber.py`)

This module converts incoming voice-tracks into segmented, dubbing-ready timelines:
1. **Vosk Offline Transcriber:** A localized, lightweight speech recognizer extracts English audio segments without calling external APIs.
2. **FFmpeg Converter:** Converts any video/audio format into `16kHz Mono PCM S16LE` required by both speech recognizers and the Gemini Live API.
3. **Reference Clips Generator:** Automatically slices the raw audio track into a dedicated `segments/` directory. These sliced files act as the reference prosody source for character voice cloning.

---

## 🎨 6. Premium Responsive UI Design (`tts_gui.py`)

The interface is built using a dark, sleek glassmorphism dashboard design structured as modular tabs:
1. **Tab 1: 🎤 Transcriber:** Upload audio, configure silence thresholds, extract timelines.
2. **Tab 2: 🌍 Translator:** Automated context-aware translation, translation review board, checkpoints recovery system.
3. **Tab 3: 🚀 AI-Auto Multimodal:** Real-time multi-actor casting registries, zero-typing actor cloning, and Gemini Live batch synthesis.
4. **Tab 4: 🎛️ Dubbing Studio:** Vocal multipliers (Librosa-based pitch, tempo, volume controls per line), background music mixers, and master rendering.
5. **Tab 5:  Prosody Lab:** Refine cinematic voices, test emotions, design custom character prompts.
6. **Tab 6: ⚙️ System settings:** Manage API keys, rate limiter thresholds, model configurations.

---

## 📱 7. Termux & Android Portability

To support universal, lightweight execution on Termux:
* **LRU Caching:** Implemented strictly on PyTorch weights so voice model parameters are cleaned out of RAM as soon as tasks complete.
* **Non-Interactive Scripts:** Standardized dependencies package compilation (`requirements.txt`) and automated termux installations (`setup_termux.sh`).
* **Hardware-Acceleration Bypass:** The system automatically falls back to CPU tensor computation when CUDA is absent, guaranteeing flawless mobile performance.
