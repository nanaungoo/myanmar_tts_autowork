import os

def main():
    todo_path = "/home/nanaungoo/project/myanmar_tts_autowork/TODO.md"
    with open(todo_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Let's define the new completed Phase 24 items to add above Phase 16 or at the top of the Completed section (after Phase 23)
    target_place = "- [x] **Phase 23: Whisper STT & Advanced Transcription Segmentation Control**"
    
    new_phase24 = """- [x] **Phase 24: Intelligent Incremental Translation & Data-Handling Safeguard**
    - [x] **Intelligent Display State Alignment:** Calibrated `connect_global_workspace` and `load_for_translation` to verify base original text matches. If untranslated, it safely hides English text to render `""` (empty) in the Myanmar translation column, completely aligning the local and global loading paths.
    - [x] **Catastrophic Downstream Overwrite Shielding:** Enhanced `save_translations` to verify target text string lengths before committing database operations, skipping empty values to guarantee untranslated lines retain their English fallback references downstream.
    - [x] **Intelligent Incremental Bulk Translation:** Upgraded `bulk_translate_gemini` to dynamically inspect the Myanmar Translation grid before compiling translation requests, skipping already translated/edited rows to save Gemini API token costs and prevent overwriting manual user corrections."""

    if target_place in content:
        content = content.replace(target_place, f"{new_phase24}\n{target_place}")
        print("Added Phase 24 to TODO.md Completed list!")

    # Let's add Context Memory items at the top of the Context Memory section
    target_context_memory_start = "## 🧠 Context Memory"
    new_context_memories = """## 🧠 Context Memory
- **Translate Tab Loading Discrepancies:** Universal workspace loader (`connect_global_workspace`) and local tab loader (`load_for_translation`) must perform identical validation comparisons. If translation values match original English text, they should render as `""` in the UI to give clean visual feedback of untranslated lines while retaining original database values.
- **Downstream Overwrite Shielding:** Blank cells mapped from UI translation dataframes must be shielded in `save_translations` so they do not wipe out active source fallback text downstream in branches like `ai_first` or `dubbing`.
- **Intelligent Incremental Bulk Translation:** Bulk translation routines should dynamically verify the existing target column data and bypass non-empty, non-duplicate strings to prevent massive token waste and preserve custom manual edits on SQLite projects."""

    if target_context_memory_start in content:
        content = content.replace(target_context_memory_start, new_context_memories)
        print("Added new Translation Context Memories!")

    with open(todo_path, "w", encoding="utf-8") as f:
        f.write(content)
    print("TODO.md updated successfully!")

if __name__ == "__main__":
    main()
