# 🗺️ Implementation Plan: Cross-Engine Voice Profile & Persona Bridging

This plan outlines the design and integration of a unified metadata bridge that links local **Voice Cloning (Coqui XTTS v2)** reference profiles with **AI-Mode (Gemini Cinematic Emotional Voices)**. 

By analyzing physical reference audio (`WAV`) files—either manually uploaded or **automatically extracted from the Transcribe Stage**—the system will dynamically extract high-level vocal signatures, emotional registers, and gender categories. It then maps this information to automatically cast the best prebuilt AI-Mode voice actor and formulate rich **Speech Persona** prompts.

---

## 🏗️ Architectural Overview

The integration bridges offline acoustic reference files with online generative cinematic voices by utilizing a shared schema in the SQLite database and a new analytical routing pipeline.

```mermaid
flowchart TD
    source_audio[Original Source Audio/Video] -->|Transcribe Stage Timelines| extractor[Automatic Audio Slicer / Extractor]
    extractor -->|Auto-Sourced WAV Segment| ui[Gradio UI Registry]
    manual_wav[Manual Reference WAV File] -->|Upload| ui
    
    ui -->|Triggers| analyzer[tts_bridge.py: Acoustic Analyzer]
    
    subgraph Analysis Phase [Acoustic Profile Analysis]
        analyzer -->|Option 1: Pitch Analysis| dsp[DSP Pitch / Timbre Estimation]
        analyzer -->|Option 2: Multimodal| gemini_analyze[Gemini Multimodal Ingestion]
    end
    
    dsp & gemini_analyze -->|Synthesized Profile| payload[Voice Profile Metadata]
    
    payload -->|Save| db[(SQLite DB: character_registry)]
    payload -->|Auto-Populate| ui_fields[Gradio UI Fields]
    
    ui_fields -->|Target: XTTS| xtts_engine[Local Zero-Shot Cloning]
    ui_fields -->|Target: AI-Mode| gemini_engine[Cinematic Voice + Generated Speech Persona]
```

---

## 📅 Phases & Tasks

### 📍 Phase 1: Core Bridge Engine & Slicing Utility (`tts_bridge.py`)
Create a new utility module to extract vocal samples and analyze reference audio files.

- [ ] **Task 1.1: Automatic Transcribe Stage Extraction (Sourcing)**
  * Implement `extract_speaker_audio_segment(source_path: str, line_indices: List[int]) -> str`
  * Query SQLite `project_lines` to find the exact start/end time markers for a given character from the transcription database.
  * Use python bare-metal logic (such as `scipy.io.wavfile` or a light subprocess wrapper) to slice a 5-10 second clip of that character speaking, saving it as `cached_reference_[actor_name].wav`.
- [ ] **Task 1.2: Multi-Modal Audio Profiling**
  * Implement `analyze_reference_audio(ref_path: str)` using Gemini's Files API or inline audio payloads.
  * System prompt directs Gemini to listen to the vocal characteristics and output a structured JSON containing:
    ```json
    {
      "detected_gender": "Male" | "Female" | "Unknown",
      "voice_persona": "An elderly grandfather speaking with a slow, raspy, authoritative tone",
      "recommended_cinematic_voice": "Charon 🤖",
      "pacing_speed": 0.85
    }
    ```
- [ ] **Task 1.3: DSP Heuristic Fallback**
  * In case the user has no internet connection or is running offline, implement a basic audio analysis fallback using `numpy`/`scipy` to estimate average pitch (Hz) to determine gender bounds (e.g., Male $< 165$ Hz, Female $> 165$ Hz) and suggest matching voices.

---

### 📍 Phase 2: Database Schema & Registry Sync (`tts_db.py`)
Ensure character profiles contain both raw reference WAV paths and parsed speech personas.

- [ ] **Task 2.1: Schema Audit & Expansion**
  * Ensure the SQLite `character_registry` table supports tracking both `reference_audio_path` and `ai_persona` concurrently.
  * Expose an API function `sync_character_voice_profiles(project_id, character_name)` to automatically align active mappings.

---

### 📍 Phase 3: Gradio UI & Interactive Controls (`tts_gui.py`)
Provide intuitive visual tools in the Gradio dashboard for casting automation.

- [ ] **Task 3.1: "Sync to AI-Mode" Visual Button**
  * In the **Casted Actor Registry** card and the **Voice Sandbox** panel, add a magic button:
    `✨ Sync Reference Audio to AI-Mode Persona` next to the WAV file uploader.
- [ ] **Task 3.2: Reactive Reactive Event Mapping**
  * Clicking the button spins up a spinner, executes the `analyze_reference_audio` pipeline asynchronously, and instantly auto-populates:
    1. The **Gender** dropdown (e.g. `Female`).
    2. The **Cinematic Voice Assigned** dropdown (e.g. `Aoede 🤖`).
    3. The **Speech Persona** text field with a beautiful, descriptive prompt.
  * Shows a quick floating toast success message: *"Successfully analyzed acoustic signature & mapped voice actor!"*

---

### 📍 Phase 4: Validation & Quality Control
- [ ] **Task 4.1: Automated Integration Tests**
  * Create `test_voice_bridge.py` to upload a sample wave file, assert that the returned gender and persona profile matches expected parameters, and verify database consistency.
- [ ] **Task 4.2: High-Emotion Performance Validation**
  * Run a test synthesis in AI-Mode using the generated persona to verify that Gemini expressive voices deliver superior emotion while matching the timing and texture of the original.

---

## 🚀 Synergy: How This Empowers the AI-Auto Process

Integrating this metadata bridge elevates the **AI-Auto** (`Scan Subtitles & Auto-Map Actors`) workflow into a fully unified, zero-effort pipeline:

1. **Acoustic Speaker Clustering:** The `Scan Subtitles` function identifies all unique voice actors and maps their respective line index timelines.
2. **Auto-Reference Sourcing:** The system **automatically extracts the speaker reference WAV** directly from the transcription timestamps of their highest-quality dialogue line.
3. **Cross-Engine Casting:** The bridge immediately analyzes that segment to:
   * Identify speaker **Gender** (`Male`/`Female`).
   * Select the appropriate **Prebuilt Voice Base** (`Aoede`, `Kore`, `Puck`, `Charon`, `Fenrir`).
   * Write a detailed **Speech Persona prompt** reflecting their pacing, age, and emotional state.
4. **End-to-End Hands-Free Dubbing:** Without the director having to record single files, upload WAVs, or manually describe characters, the system fully builds the casting registry. You can immediately hit compile and render authentic, emotionally-matched voice acting perfectly synced with the original actors!

---

## ⚡ Benefits & UX Highlights
1. **True Cross-Engine Synergy:** The user only needs their transcribed track; the system extracts segment WAVs to unlock perfect parameters for both local cloning (timbre) and online cinematic voicing (emotion).
2. **Reduced Cognitive Overhead:** Eliminates manual typing of complex voice personas—the AI automatically writes high-fidelity director prompts (e.g., *"Speaking in a panicked, breathless whisper"*) from the source audio file.
3. **No Setup Friction:** Operates instantly within the existing Gradio UI panels.

