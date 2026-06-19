# 🎬 Dubbing Studio & Database Handling Audit
**Myanmar TTS Autowork — Audit Date: 2026-05-25**

---

## 1. Architecture Overview

The Dubbing Studio is the **primary post-production workspace** in the system. Its full signal chain is:

```
DB Load (dubbing branch)
  → srt_table DataFrame (10 cols: Line/Start/Dur/Speed/Pitch/Vol/Text/As-Spoken/Voice/Scene)
  → line_sel dropdown → on_line_selection() → DSP panel
  → apply_vocal_multipliers_ui() → pitch/speed per-line preview
  → synthesize_studio() → combined render_<ts>.wav
  → compile_master_timeline_ui() → master_mixdown_<ts>.wav
```

The studio has **two rendering paths**:
1. **Standard Render** — `synthesize_studio()` → mixed output buffer saved as a single WAV
2. **Master Compile** — `compile_master_timeline_ui()` → reads per-segment WAV files from disk, applies DSP, writes master mixdown

These two paths have fundamentally different requirements for segment persistence.

---

## 2. DB Load/Save — Status: ✅ SOLID

### `load_from_db_timeline()` (line 1115)
- ✅ Loads `dubbing` branch only — correct isolation
- ✅ Restores full in-memory state: `voice_map`, `pitch_map`, `text_map`, `volume_map`, `speed_map`, `start_map`, `duration_map`, `ref_audio_map`, `scene_map`, `voice_persona_map`, `as_spoken_map`, `source_text_cache`
- ✅ Rebuilds 10-column DataFrame correctly

### `save_project()` / `save_and_sync_dubbing()` (line 5470)
- ✅ `save_and_sync_dubbing` wraps `save_project` and also echoes the same `df` back to `prompter_srt_table` — this is intentional bidirectional sync
- ⚠️ **Issue M1**: `save_and_sync_prompter` at line 5474 also calls `save_project(df)` where `df` is the `prompter_srt_table` — but `save_project()` expects a DataFrame with columns `["Voice", "Pitch", "Text", "Vol", "Speed", "Start", "Dur", "RefAudio", "Scene", "Persona"]`. The `prompter_srt_table` only has columns `["Scene", "Line", "Text", "Persona", "Start", "Dur", "Voice"]` — **missing Pitch, Vol, Speed, RefAudio**. All calls to `save_project(prompter_df)` will silently skip pitch/vol/speed updates and write defaults back to DB.

### `sync_table_to_state()` (line 3337)
- ✅ Parses `L{n}` → 0-indexed, maps all 6 fields
- ✅ Called on every `srt_table.change` event (line 5487) with `queue=False`
- ⚠️ **Issue L1**: Does NOT persist to SQLite — only updates in-memory maps. If the user directly edits the table and closes the browser without clicking "💾 Save Project State", changes are lost.

---

## 3. Vocal Multipliers / DSP — Status: ✅ CORRECT

### `apply_vocal_multipliers_ui()` (line 2854)
- ✅ Loads pre-rendered WAV from `ai_first_<pid>/segments/seg_NNNN.wav` or `projects/proj_<pid>/seg_NNNN.wav`
- ✅ Applies `shift_pitch()` then `change_speed()` offline — correct order (pitch first, then time-stretch)
- ✅ Saves DSP preview to `projects/proj_<pid>/dsp_preview_NNNN.wav`
- ✅ Persists `pitch` and `speed` to SQLite `dubbing` branch (lines 2924-2930)
- ✅ Updates `srt_df` at index with new Pitch/Speed values for UI reflection
- ✅ `pitch_map` and `speed_map` updated in memory

**Verdict:** The DSP multiplier pipeline is robust and complete.

---

## 4. `synthesize_studio()` — Status: ⚠️ CRITICAL ISSUE

### What it does
- Async generator: synthesizes all lines concurrently (semaphore=1), mixes into a single `output_buffer`, writes `render_<ts>.wav`
- **Does NOT save per-segment WAV files** — it only writes the final combined output

### 🔴 Critical Issue: Per-Segment WAVs Not Saved (C1)
The `compile_master_timeline_ui()` function specifically looks for:
```python
tts_output/projects/proj_<pid>/seg_NNNN.wav
tts_output/ai_first_<pid>/segments/seg_NNNN.wav
```
But `synthesize_studio()` **never writes these individual segment files** — it only writes the final mixed `render_<ts>.wav`.

**Consequence:** After a Standard Render, if the user goes to the Dubbing Studio and clicks **"COMPILE DUBBED MASTER MIXDOWN"**, the compile will find NO segment files and will output silence (or skip all lines).

The **only way** to have per-segment files is:
1. Run the AI-First batch (which saves `ai_first_<pid>/segments/seg_NNNN.wav`)
2. Run `regenerate_selected_line_ui()` which saves `projects/proj_<pid>/segments/seg_NNNN.wav`

So the **full workflow must be**: AI-First batch → Dubbing Studio DSP → Compile. The Standard Render is a standalone render, NOT a feeder for the Master Compile.

> **This is a workflow ambiguity, not necessarily a bug** — but it's not documented anywhere in the UI. Users who click "RENDER" then "COMPILE" will get silence.

### 🟡 Medium Issue: `as_spoken_text` Not Persisted on Standard Render (M2)
`synthesize_studio()` stores spoken text in `self.source_text_cache[row_idx] = spoken_text` (line 3727) but **never saves it back to the SQLite `dubbing` branch**. After a Standard Render completes, the `as_spoken_text` column in the DB remains empty for all rendered lines.

Compare with AI-First which properly syncs at line 2766:
```python
db_lines[l_idx]["as_spoken_text"] = r.get("as_spoken_text", "")
self.db.save_project_state(self.current_project_id, db_lines, 'ai_first')
```

### `synthesize_studio_preview()` (line 3798)
- ✅ Correctly delegates to `synthesize_studio` with `preview_idx_str`
- ✅ Only renders the target line's waveform

---

## 5. `compile_master_timeline_ui()` — Status: ⚠️ MEDIUM ISSUES

### What it does
- Iterates `srt_df` rows, reads pre-rendered WAVs from disk
- Applies `shift_pitch()` + `change_speed()` using DataFrame Pitch/Speed values
- Assembles into timeline using `start_sec` offsets (exact timing placement)
- Optionally mixes BGM, normalizes peak, writes master output

### Issues Found
| # | Issue | Risk |
|---|---|---|
| M3 | Loads from `self.db.load_project(self.current_project_id)` with no `tab_context` argument — defaults to `'base'`. The `lines` array is used only to get `ref_audio` fallback. But the pitch/speed comes from `srt_df` UI, NOT from DB. This is actually fine for the compile path but creates a subtle drift if `base` and `dubbing` branches diverge significantly. | Low-Medium |
| M4 | No check that `srt_df` columns `"Speed"` and `"Pitch"` are correct type. If user edited the table and left non-numeric values, `float(row["Speed"])` will crash. | Medium |
| L2 | Output path `tts_output/projects/proj_<pid>/master_mixdown_<ts>.wav` — directory created with `os.makedirs` correctly. But the `proj_<pid>` sub-directory may not exist if the project was only saved to `ai_first_<pid>`. | Low |

### `cinematic_blend` mode
- ✅ When `cinematic_blend=True`: audio is placed at `start_sec` offset with natural overlap (adds to buffer) — correct for expressive dubbing
- ✅ When `cinematic_blend=False`: audio is hard-truncated to `dur_sec` with 100-sample fade-out — correct for strict broadcast

---

## 6. Scene Grouper — Status: ⚠️ NOT DB-PERSISTED

### `group_lines_as_scene()` (line 3248)
- ✅ Updates `self.scene_map` and `current_df["Scene"]` correctly for all lines in range
- 🔴 **Does NOT save to SQLite** — scene groupings are lost on browser refresh unless the user clicks "💾 Save Project State"

### UI Binding (line 5464)
```python
grouper_apply_btn.click(
    service.group_lines_as_scene,
    [srt_table, grouper_start, grouper_end, grouper_scene_id],
    [srt_table, grouper_status]
)
```
No `.then()` chaining to auto-save. This is an implicit workflow expectation that is not communicated to the user.

---

## 7. Event Binding Audit

### `srt_table.change` (line 5487)
```python
srt_table.change(service.sync_table_to_state, [srt_table], [info_out], queue=False)
```
- ✅ Correct: triggers on every edit, syncs to in-memory maps
- ⚠️ **High frequency**: triggers on ANY cell edit including typing — this could cause Gradio to flood the queue. `queue=False` mitigates but doesn't eliminate it on rapid typing.

### Dual load buttons
```python
load_db_btn.click(service.load_from_db, ...)     # line 5486 — Old path (Dubbing Studio legacy)
load_db_btn.click(service.load_from_db_timeline, ...) # line 5891 — New path (proper dubbing load)
```
**Both are bound to the same button!** `load_db_btn` has **two `.click()` handlers registered**. Gradio executes them in registration order — both will fire. `load_from_db()` returns 6 values while `load_from_db_timeline()` returns 4 values. The second handler at line 5891 outputs to `[srt_table, info_out, line_sel, studio_area]` which is correct. The first at line 5486 also outputs `prompter_table` and `recap_audio_out`.
- ⚠️ **Issue C2**: Double-fire will cause two DB reads and two DataFrame writes to `srt_table` in rapid succession. The second (correct `dubbing` branch) write will always win, but `info_out` will show the first call's message briefly. This is wasteful and potentially confusing.

### conform buttons (lines 5436-5444)
- ✅ `conform_auto_btn` takes `review_table` as input (AI-Auto conform)
- ✅ `conform_studio_btn` takes `srt_table` as input (Dubbing Studio conform)
- ✅ Both output to `[review_table, srt_table, prompter_srt_table, info_out]` — correct 3-way sync

---

## 8. `regenerate_selected_line_ui()` — Status: ✅ ROBUST

### Key behaviors verified:
- ✅ Loads from `dubbing` branch (line 3470)
- ✅ Saves new `as_spoken_text`, `speed`, `ref_audio`, `voice` back to `dubbing` branch (line 3549)
- ✅ Saves per-segment WAV to `projects/proj_<pid>/segments/seg_NNNN.wav` — compatible with `compile_master_timeline`
- ✅ Rebuilds all three DataFrames (review_df, srt_df, prompter_srt_df) after save

---

## 9. Summary of Issues

### 🔴 Critical
| # | Location | Issue |
|---|---|---|
| C1 | `synthesize_studio()` | Does NOT save per-segment WAV files. After Standard Render, `compile_master_timeline_ui()` will find no audio and output silence. |
| C2 | `load_db_btn` event bindings | Double-bound to both `load_from_db()` AND `load_from_db_timeline()`. Both fire on click, causing two DB reads and two UI updates. |

### 🟡 Medium
| # | Location | Issue |
|---|---|---|
| M1 | `save_and_sync_prompter` (line 5474) | Passes `prompter_srt_table` (missing Pitch/Vol/Speed/RefAudio cols) to `save_project()` — those fields will silently default to stale/zero values in DB on every prompter save. |
| M2 | `synthesize_studio()` (line 3727) | `as_spoken_text` stored in `source_text_cache` but never persisted to SQLite `dubbing` branch after render completes. |
| M3 | `group_lines_as_scene()` | Scene groupings update in-memory and UI but are NOT auto-saved to SQLite. User must manually click Save. |

### 🟢 Low
| # | Location | Issue |
|---|---|---|
| L1 | `sync_table_to_state()` | Table edits not auto-persisted to DB — in-memory only until manual Save. |
| L2 | `compile_master_timeline_ui()` | `proj_<pid>` output directory may not exist if only AI-First renders have been made. `os.makedirs` is called correctly — not a real crash risk. |
| L3 | `compile_master_timeline_ui()` | Loads `base` branch for `ref_audio` fallback — could use stale base text if `dubbing` branch has edited text. |

---

## 10. Recommended Fixes

### Fix C1 — Save per-segment WAVs in `synthesize_studio()`
Add segment WAV saving after the `waveform` is processed, before adding to the output buffer:

```python
# After: waveform = await asyncio.to_thread(change_speed, ...)
# Add this block:
if not is_preview and self.current_project_id:
    seg_dir = os.path.join(self.output_dir, "projects", f"proj_{self.current_project_id}")
    os.makedirs(seg_dir, exist_ok=True)
    seg_path = os.path.join(seg_dir, f"seg_{original_idx:04d}.wav")
    write_wav(seg_path, waveform, final_sr)
```

### Fix C2 — Remove duplicate load_db_btn binding
Remove the legacy binding at line 5486:
```python
# REMOVE this line:
load_db_btn.click(service.load_from_db, [db_proj_list, srt_table], [...], queue=False)
# KEEP only the correct binding at line 5891:
load_db_btn.click(service.load_from_db_timeline, [db_proj_list], [...], queue=False)
```

### Fix M2 — Persist as_spoken_text after Standard Render
After the main render loop in `synthesize_studio()`, before `yield wav_p, "Done"`:
```python
if not is_preview and self.current_project_id:
    try:
        db_data = self.db.load_project(self.current_project_id, 'dubbing')
        db_lines = db_data.get("lines", [])
        for i, l in enumerate(db_lines):
            if i in self.source_text_cache:
                l["as_spoken_text"] = self.source_text_cache[i]
        self.db.save_project_state(self.current_project_id, db_lines, 'dubbing')
    except Exception as e:
        logger.error(f"Failed to persist as_spoken_text after render: {e}")
```

### Fix M1 — Fix save_and_sync_prompter
```python
def save_and_sync_prompter(prompter_df):
    # Save using the current srt_table, not the prompter table
    # (We can't directly access srt_table here, so just call save without df)
    path, msg = service.save_project()
    return path, msg, prompter_df
```

---

## 11. Overall Assessment

The Dubbing Studio's **DB load/save infrastructure is solid** — branch isolation, all in-memory maps populated correctly on load, vocal multipliers persisted to SQLite immediately. The weak points are:

1. **The Standard Render pipeline is disconnected from the Master Compile** — users expecting a render-then-compile workflow will get silence. This needs either fixing (`save per-segment WAVs`) or clear UI messaging ("Use AI-First for segmented audio").

2. **Double `load_db_btn` binding** is a latent bug that fires two sequential DB operations on every project load.

3. **`as_spoken_text`** is only fully persisted through the AI-First and Regenerate paths, not Standard Render.
