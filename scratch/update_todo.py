import os

def main():
    todo_path = "/home/nanaungoo/project/myanmar_tts_autowork/TODO.md"
    with open(todo_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Let's locate Phase 23 under Completed and mark the checkbox fully complete if not already
    target_completed_whisper = "- [x] **Phase 23: Whisper STT & Advanced Transcription Segmentation Control**"
    if "- [ ] **Phase 23: Whisper STT & Advanced Transcription Segmentation Control**" in content:
        content = content.replace("- [ ] **Phase 23: Whisper STT & Advanced Transcription Segmentation Control**", target_completed_whisper)
        print("Updated Phase 23 to completed!")

    # Let's add details of what we solved in Phase 23 if not present
    old_phase23_subtasks = """- [x] **Phase 23: Whisper STT & Advanced Transcription Segmentation Control**
    - [x] **Configurable Silence Gap & Word Count Limits:** Upgraded `tts_transcriber.py` to support dynamic user-defined `gap_threshold` and `max_words` parameter bindings.
    - [x] **Hugging Face Whisper STT Engine:** Integrated dynamic Whisper STT pipeline using the Hugging Face `transformers` backend with support for Tiny/Base/Small/Medium model configurations.
    - [x] **Gradio Control Interface:** Deployed premium sliders (`Silence Gap Threshold (seconds)` and `Max Words per Segment`) in the Transcriber tab to prevent unnatural timeline fragmentation and allow seamless one-person paragraph grouping.
    - [x] **Dynamic Engine-Based Whisper Options:** Built reactive Gradio components to display or hide the Whisper model configuration dropdown seamlessly based on the selected transcription engine."""

    new_phase23_subtasks = """- [x] **Phase 23: Whisper STT & Advanced Transcription Segmentation Control**
    - [x] **Configurable Silence Gap & Word Count Limits:** Upgraded `tts_transcriber.py` to support dynamic user-defined `gap_threshold` and `max_words` parameter bindings.
    - [x] **Hugging Face Whisper STT Engine:** Integrated dynamic Whisper STT pipeline using the Hugging Face `transformers` backend with support for Tiny/Base/Small/Medium model configurations.
    - [x] **Gradio Control Interface:** Deployed premium sliders (`Silence Gap Threshold (seconds)` and `Max Words per Segment`) in the Transcriber tab to prevent unnatural timeline fragmentation and allow seamless one-person paragraph grouping.
    - [x] **Dynamic Engine-Based Whisper Options:** Built reactive Gradio components to display or hide the Whisper model configuration dropdown seamlessly based on the selected transcription engine.
    - [x] **Gradio 4+ File Object Resolution:** Programmatically resolved complex Gradio file wrappers/lists to absolute string paths, preventing STT transcription pipeline path crashes on drag-drop uploads.
    - [x] **E2E Downstream Context Propagation:** Programmatically updated transcription editor `save_transcription_edits` to cascade and non-destructively propagate spelling corrections downstream to translation, ai_first, standard, and dubbing contexts instantly."""

    if old_phase23_subtasks in content:
        content = content.replace(old_phase23_subtasks, new_phase23_subtasks)
        print("Updated Phase 23 subtasks!")

    # Let's add Context Memory items at the top of Context Memory section (line 364 or similar)
    target_context_memory_start = "## 🧠 Context Memory"
    new_context_memories = """## 🧠 Context Memory
- **Gradio 4+ File Path Resolution:** Dragged-and-dropped files or file components in Gradio 4+ return structured dictionary wrappers or File objects rather than plain path strings. Path-sensitive algorithms (like STT or media downmixing) must query `.name` or dict keys safely to resolve valid target strings.
- **Downstream Transcription Context Propagation:** Edits saved to the base transcription timeline must non-destructively cascade down to all active downstream branches (`translation`, `ai_first`, `standard`, and `dubbing`) to correct source-text keys and synchronize untranslated blocks immediately without losing downstream work."""

    if target_context_memory_start in content:
        content = content.replace(target_context_memory_start, new_context_memories)
        print("Added new Context Memories!")

    with open(todo_path, "w", encoding="utf-8") as f:
        f.write(content)
    print("TODO.md updated successfully!")

if __name__ == "__main__":
    main()
