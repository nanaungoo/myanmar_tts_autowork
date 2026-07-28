# Implementation Plan: Offline `sherpa-onnx` ASR (NeMo/Nemotron) Integration

We propose adding a third offline transcription engine option—**`sherpa-onnx`**—to the transcription system. This integration will enable the use of highly optimized, lightweight, conformer-based ASR models, such as NVIDIA's Nemotron/NeMo and SenseVoice, running completely offline and on-device (including mobile/Termux) without PyTorch or Transformers overhead.

---

## User Review Required

> [!IMPORTANT]
> **Dependencies and Models**:
> 1. `sherpa-onnx` is already installed as a dependency for the TTS engine. However, to run speech-to-text, users must download the corresponding ASR model weights (ONNX files, tokenizer tokens, and optionally `silero_vad.onnx`).
> 2. We will implement automatic downloading helper utilities in `tts_transcriber.py` for standard recommended models so that the feature works out-of-the-box on first selection.

---

## Open Questions

> [!IMPORTANT]
> **Which default model configuration(s) should we pre-configure for automatic downloading?**
> We propose two default options for first-use auto-downloading:
> 1. **Nemotron Speech (en)**: `csukuangfj/sherpa-onnx-nemotron-speech-streaming-en-0.6b-int8` (Fast, high-fidelity English conformer model, ~600MB).
> 2. **SenseVoice (multilingual)**: `csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8` (Extremely fast multilingual model covering English, Chinese, Cantonese, Japanese, Korean, ~200MB).
> 
> *Please confirm if these default options are suitable, or if you prefer a different set of models.*

---

## Proposed Changes

We will modify four core components in the codebase to integrate the new ASR engine.

### Transcription Backend

#### [MODIFY] [tts_transcriber.py](file:///home/nanaungoo/project/myanmar_tts_autowork/tts_transcriber.py)
* Create `SherpaOnnxTranscriber` inheriting from `BaseTranscriber`.
* Implement dynamic model structure detection (recognizing Transducer, CTC, or SenseVoice models based on folder files).
* Integrate `VoiceActivityDetector` (using Silero VAD) to segment the source audio cleanly before passing chunks to the recognizer. This guarantees robust timestamps for all models.
* Add an automatic download utility for `silero_vad.onnx` and the chosen default ASR models.
* Update `TranscriberFactory` and `process_transcription_to_srt` to route to `SherpaOnnxTranscriber`.

---

### Web UI and Controller

#### [MODIFY] [gui/tabs/transcriber.py](file:///home/nanaungoo/project/myanmar_tts_autowork/gui/tabs/transcriber.py)
* Add `"sherpa-onnx"` to the `txc_engine` Radio buttons.
* Create a new `txc_sherpa_model` Dropdown to select model configurations:
  * `"sherpa-onnx-nemotron-speech-streaming-en-0.6b-int8"` (NVIDIA Nemotron - English)
  * `"sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8"` (SenseVoice - Multilingual)
* Update `update_engine_ui` to handle show/hide visibility states for the new dropdown.
* Include the new dropdown in the returned dictionary.

#### [MODIFY] [gui/service.py](file:///home/nanaungoo/project/myanmar_tts_autowork/gui/service.py)
* Update `run_transcription` parameters to receive `sherpa_model`.
* Map the chosen model selection to the `process_transcription_to_srt` call.

#### [MODIFY] [tts_gui.py](file:///home/nanaungoo/project/myanmar_tts_autowork/tts_gui.py)
* Extract `txc_sherpa_model` from the transcriber tab dictionary.
* Wire up `txc_sherpa_model` in the `txc_btn.click` binding and all UI state/localization refresh loops.

---

## Verification Plan

### Automated Tests
* Create a test script `scratch/test_sherpa_asr.py` to:
  * Download the Silero VAD and default ASR models to `models/sherpa-onnx/`.
  * Instantiate `SherpaOnnxTranscriber`.
  * Transcribe a short test audio file and verify the resulting SRT segments, timings, and text.

### Manual Verification
* Start the Gradio GUI (`python tts_gui.py`).
* Navigate to the **🎤 Transcriber** tab, select **sherpa-onnx** as the engine, select a model, upload a file, and click **START TRANSCRIPTION**.
* Verify that the transcription completes offline, generates correct timestamps, and populates the table and SRT Editor.
