# 🎞️ Video Prompter Tab — Data Handling & Processing Flow Audit
**Myanmar TTS Autowork — Audit Date: 2026-05-25**

---

## 1. Architecture Overview

The Video Prompter tab has **two distinct data layers**:

```
Layer A — prompter_srt_table (Timeline Board)
  Columns: ["Scene", "Line", "Text", "Persona", "Start", "Dur", "Voice"]
  Source: Mirrored from srt_table (Dubbing Studio timeline) on load
  Purpose: Assign Scene IDs, then feed into run_prompter_analysis()

Layer B — prompter_table (AI Results Board)
  Columns: ["Scene", "AI Video Prompt", "AI Narrative Recap", "AI Emotion Tags"]
  Source: run_prompter_analysis() → generate_scene_content() → save_scene_analysis()
  Purpose: Display and export AI-generated scene prompts and narrative recaps
```

Processing flow:
```
prompter_srt_table
  → group by Scene ID
  → slice source audio per scene (pydub)
  → generate_scene_content() [Gemini SDK or REST fallback]
  → save_scene_analysis() [SQLite UPSERT]
  → synthesize_recap() [online TTS → recap WAV]
  → prompter_table + recap_audio_out
```

---

## 2. `run_prompter_analysis()` — Status: ✅ ROBUST with 2 gaps

### Input Validation
- ✅ Early return on empty `srt_df`
- ✅ Skips lines with empty `scene_id` — only grouped lines go to analysis
- ✅ `source_file` loaded from DB `base` branch (correct)

### Scene Audio Slicing
- ✅ `pydub.AudioSegment.from_file()` slices exact scene window with `start_ms`/`end_ms`
- ✅ Temporary slice saved to `./recaps/scene_<pid>_<sid>.wav`
- ✅ `finally` block cleans up temp file after every scene (correct)
- ✅ `start_ms = max(0, start_ms)` / `end_ms = min(len(audio), end_ms)` — bounds-checked

### AI Call — `generate_scene_content()` (in `tts_translator.py`)
- ✅ SDK path: Pydantic `SceneContentResult` schema enforces `video_prompt`, `recap`, `emotion_tags` fields
- ✅ REST fallback with `responseMimeType: application/json` and markdown fence stripping
- ✅ `uploaded_file.delete()` cleanup in `finally` for both SDK audio upload AND failure paths
- ✅ Live models auto-redirected to `gemini-3.1-flash-lite` before API call
- ⚠️ **Issue M1**: `generate_scene_content()` is called without rate-limit guard (`self.limiter.check_and_wait()`). For a project with many scenes, this fires requests in rapid succession. Compare with `translate_batch_async()` which correctly awaits the limiter.

### DB Persistence
- ✅ `save_scene_analysis()` uses `INSERT … ON CONFLICT(project_id, scene_id) DO UPDATE` (UPSERT)
- ✅ Re-running analysis on same scene updates without creating duplicates
- ✅ Fallback SQL (without `emotion_tags`) handles legacy DBs

### Streaming yield Pattern
- ✅ Yields DataFrame after each scene — UI shows incremental progress
- ⚠️ **Issue L1**: The final `yield` at line 2256 always yields `recap_audio=None`. The last scene's recap audio is returned per-scene inside the loop but not tracked for the final yield. If there are multiple scenes, the `recap_audio_out` component will clear to `None` on the final status update.

### `synthesize_recap()` (line 2424)
- ✅ Language → (script, voice) mapping for Myanmar/English/Thai/Chinese
- ⚠️ **Issue M2**: `voice_type` is passed as the voice name string (`"Andrew"`, `"Nilar"`) not as a mode string. `synthesize_segment()` expects `voice_type` to be `"online"`, `"offline"`, `"cinematic"`. The actual `voice` argument receives the correct string but `voice_type` receives the voice name — this will cause `get_voice_type()` to fail silently and fall back to the default mode.
  ```python
  # Bug: voice_type=voice ("Nilar"), mode="online", voice=voice ("Nilar")
  waveform, sr, _ = await synthesize_segment(text, script, mode="online", voice_type=voice, ...)
  # Should be:
  waveform, sr, _ = await synthesize_segment(text, script, mode="online", voice_type="online", voice=voice, ...)
  ```
- ⚠️ **Issue M3**: Recap audio saved to `./recaps/recap_<ts>.wav` — **relative path**. If the app is started from a different working directory, this path will be invalid. The absolute path should be used instead.

---

## 3. `load_prompter_data()` — Status: ✅ CLEAN

- ✅ Calls `db.get_project_analysis(project_id)` — reads from `scene_analysis` table
- ✅ Reconstructs 4-column DataFrame correctly
- ✅ Returns `latest_audio = r["recap_audio_path"]` — returns the LAST scene's audio (correct for recap playback)
- ✅ Returns `None` gracefully if no analysis exists yet
- ✅ Called from `connect_global_workspace()` (line 980) during multi-tab workspace load

---

## 4. `export_production_package()` — Status: ✅ SOLID with 1 gap

### Package Contents
| File | Source |
|---|---|
| `dubbed_audio.wav` | `find_dubbed_audio()` → `compile_master_audio_on_the_fly()` fallback |
| `myanmar_subtitles.srt` | `write_srt()` from `base` branch DB lines |
| `video_prompts.txt` | `get_project_analysis()` → formatted text |
| `myanmar_recap.txt` | `get_project_analysis()` → formatted text |

### `find_dubbed_audio()` (line 2278)
- ✅ Checks `ai_first_<pid>/dubbed_audio.wav` first (AI-First outputs)
- ✅ Falls back to `projects/proj_<pid>/dubbed_audio.wav` (Standard Render outputs)

### `compile_master_audio_on_the_fly()` (line 2289)
- ✅ Stitches `seg_NNNN.wav` files concatenation (linear, NOT timeline-placed)
- ⚠️ **Issue L2**: This concatenates segments sequentially, **NOT using `start_sec` timestamps**. The result will be a continuous audio track with no silence gaps between lines — this differs from the master mixdown which uses exact timing placement. For export, users may want properly-timed audio. Label this clearly in the UI.
- ✅ Fallback to `np.zeros` silence pad for missing segments

### SRT Export Path
- ✅ Loads from `base` branch (no `tab_context` arg — defaults to `base`) — ⚠️ **Issue L3**: If `dubbing` branch has edited text (different from base), the exported SRT will contain stale `base` text, not the final dubbed text. Should load from `dubbing` branch.

### ZIP Cleanup
- ✅ `os.remove()` on temp text files after zip creation
- ⚠️ `os.rmdir(export_temp_dir)` will fail silently if directory is not empty (e.g., if `srt_temp_path` removal failed). This is caught by `except: pass` but leaves a dangling directory.

---

## 5. Event Binding Audit

### `gen_scene_btn` and `gen_recap_btn` (lines 5526-5527)
```python
gen_scene_btn.click(service.run_prompter_analysis, [prompter_srt_table, recap_lang_sel], ...)
gen_recap_btn.click(service.run_prompter_analysis, [prompter_srt_table, recap_lang_sel], ...)
```
- ⚠️ **Issue C1**: Both buttons call the **same function** `run_prompter_analysis`. There is no dedicated "recap only" function. Clicking "🎙️ Generate Scene Recap" runs the full analysis again (including expensive video prompt generation). If a user just wants to re-narrate a recap in a different language, they still pay the full Gemini API cost for all scenes.

### `prompter_save_btn` (line 5503)
```python
prompter_save_btn.click(save_and_sync_prompter, prompter_srt_table, [proj_out, info_out, srt_table])
```
Where:
```python
def save_and_sync_prompter(df):
    path, msg = service.save_project(df)  # df = prompter_srt_table!
    return path, msg, df
```
- 🔴 **Issue C2 (carried from previous audit M1)**: `save_project(df)` receives `prompter_srt_table` which has columns `["Scene", "Line", "Text", "Persona", "Start", "Dur", "Voice"]` — **MISSING** `Pitch`, `Vol`, `Speed`, `RefAudio`, `As-Spoken`. `save_project()` will silently zero-out these fields in the `dubbing` DB branch on every prompter save click.

### `export_prompts_to_txt` (line 5528)
- ✅ Returns formatted string to `prompter_status` markdown — this is a display-only export, no file download
- ⚠️ **Issue L4**: Export goes to the `prompter_status` text display, not a `gr.File` download. Users cannot save the text to disk from this button. This is misleading given the label "Export to TXT / Copy to Clipboard".

### `export_prompts_to_json` (line 5529)
- Same issue as L4 — returns JSON string to `prompter_status` markdown

### `export_package_btn` (lines 5530-5539)
- ✅ Two-phase: immediate status update (queue=False) then `.then()` async package generation
- ✅ Returns `gr.update(value=zip_path, visible=True)` to `export_package_file` — correct download pattern

---

## 6. `prompter_srt_table` ↔ `srt_table` Bidirectional Sync

### Load path (on workspace connect)
- ✅ Built from `dubbing` branch lines — correct column mapping
- ✅ Includes `scene_id` from DB

### Save path (`prompter_save_btn`)
- 🔴 Calls `save_project(prompter_df)` — overwrites `dubbing` branch with incomplete data (C2)

### Analysis input (`run_prompter_analysis`)
- ✅ Takes `prompter_srt_table` as input — reads `Scene`, `Text`, `Start`, `Dur`, `Persona`
- ✅ `Persona` passed correctly to `generate_scene_content()` line context string

---

## 7. Summary of Issues

### 🔴 Critical
| # | Location | Issue |
|---|---|---|
| C1 | `gen_recap_btn` event binding | "Generate Scene Recap" button calls full `run_prompter_analysis()` — repeats expensive video prompt API calls instead of just re-narrating recap |
| C2 | `save_and_sync_prompter()` | Passes column-incomplete `prompter_srt_table` to `save_project()` — silently zeros Pitch/Vol/Speed/RefAudio/As-Spoken in `dubbing` DB branch |

### 🟡 Medium
| # | Location | Issue |
|---|---|---|
| M1 | `run_prompter_analysis()` | No rate-limit guard on `generate_scene_content()` — N scenes fire N rapid API requests with no RPM throttle |
| M2 | `synthesize_recap()` | `voice_type=voice` (string like `"Nilar"`) instead of `voice_type="online"` — synthesis mode resolution fails |
| M3 | `synthesize_recap()` | Recap WAV saved to relative path `./recaps/` — breaks if CWD changes |

### 🟢 Low
| # | Location | Issue |
|---|---|---|
| L1 | `run_prompter_analysis()` final yield | `recap_audio=None` on final status update clears the recap audio playback widget |
| L2 | `compile_master_audio_on_the_fly()` | Concatenates segments linearly, not timeline-placed — audio timing differs from proper master mixdown |
| L3 | `export_production_package()` SRT export | Exports from `base` branch — may contain stale text if `dubbing` branch was edited |
| L4 | `export_prompts_to_txt/json` | Exports to `prompter_status` Markdown display, not a downloadable file |

---

## 8. Recommended Fixes

### Fix C2 — prompter_save_btn: Save scene assignments without corrupting dubbing data
```python
def save_and_sync_prompter(prompter_df):
    """Save only scene_id assignments back to dubbing branch, preserving all other fields."""
    if not service.current_project_id or prompter_df is None:
        return gr.update(visible=False), "❌ No project loaded.", prompter_df
    try:
        db_data = service.db.load_project(service.current_project_id, 'dubbing')
        if db_data:
            db_lines = db_data.get("lines", [])
            for i, row in prompter_df.iterrows():
                if i < len(db_lines):
                    db_lines[i]["scene_id"] = str(row.get("Scene", ""))
                    db_lines[i]["text"] = str(row.get("Text", db_lines[i]["text"]))
                    db_lines[i]["persona"] = str(row.get("Persona", db_lines[i].get("persona", "")))
                    service.scene_map[i] = str(row.get("Scene", ""))
            service.db.save_project_state(service.current_project_id, db_lines, 'dubbing')
        return gr.update(visible=False), "✅ Scene assignments saved to dubbing branch.", prompter_df
    except Exception as e:
        return gr.update(visible=False), f"❌ Save failed: {e}", prompter_df
```

### Fix M2 — synthesize_recap(): Fix voice_type argument
```python
# Change:
waveform, sr, _ = await synthesize_segment(text, script, mode="online", voice_type=voice, ...)
# To:
waveform, sr, _ = await synthesize_segment(text, script, mode="online", voice_type="online", voice=voice, ...)
```

### Fix M3 — synthesize_recap(): Use absolute recap path
```python
recap_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "recaps")
os.makedirs(recap_dir, exist_ok=True)
path = os.path.join(recap_dir, f"recap_{int(time.time())}.wav")
```

### Fix M1 — Add rate-limit guard in run_prompter_analysis
```python
# Before generate_scene_content call, add:
ok, wait_msg = await analyzer.limiter.check_and_wait(estimated_tokens=500)
if not ok:
    results.append([sid, f"Rate limit: {wait_msg}", "", ""])
    continue
content, status = await analyzer.generate_scene_content(...)
```

---

## 9. Overall Assessment

The Video Prompter's AI pipeline (`generate_scene_content`, `save_scene_analysis`, `load_prompter_data`) is **architecturally clean** with correct DB UPSERT logic, proper scene audio slicing, and good cleanup hygiene. The `export_production_package()` function is well-structured for production delivery.

The critical weaknesses are:
1. **`prompter_save_btn` is destructive** — passing the 7-column prompter table to a function expecting a 10-column dubbing table silently zeros important audio metadata in the DB.
2. **`synthesize_recap()` has a wrong argument** — `voice_type` receives a voice name string instead of a synthesis mode string.
3. **Both "Generate" buttons do identical work** — C1 needs a dedicated lightweight recap-only path.
