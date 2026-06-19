# 🔍 SRT Processing & Database Handling Audit
**Myanmar TTS Autowork System — Audit Date: 2026-05-25**

---

## 1. Database Layer (`tts_db.py`) — Status: ✅ SOLID

### Schema Health
| Table | Status | Notes |
|---|---|---|
| `projects` | ✅ Good | Clean FK, cascade deletes, `updated_at` tracking |
| `project_lines` | ✅ Good | All required columns present: `text`, `source_text`, `as_spoken_text`, `tab_context` |
| `character_registry` | ✅ Good | `line_ids` JSON serialized, `reference_audio` added via migration |
| `scene_analysis` | ✅ Good | `UNIQUE(project_id, scene_id)` guard prevents duplicate scenes; `emotion_tags` migrated |
| `history` | ✅ Good | Standalone synthesis log, not linked to projects |
| `ai_usage_log` | ✅ Good | Per-vendor/model token tracking, 24h rolling window query |
| `settings` | ✅ Good | Simple key-value with upsert logic |

### Migration Robustness
- All `ALTER TABLE` migrations wrapped in `try/except sqlite3.OperationalError` — **safe for both fresh installs and existing DBs**
- ⚠️ **Minor Issue:** `reference_audio` migration to `character_registry` is in `_init_db()` but the table is created *after* the migration block in code order. This works because SQLite checks the column existence at query time, but the migration attempt will throw a `OperationalError("no such table")` if the table hasn't been committed yet on very first run. In practice this is silent-caught, but the ordering is fragile.

### `save_project_state()` — Column Coverage
```python
INSERT INTO project_lines (project_id, line_index, start_sec, duration_sec, text, voice, pitch,
    volume, ref_audio, source_text, scene_id, persona, speed, as_spoken_text, tab_context)
```
✅ All 15 columns explicitly named — no gaps.

### `load_project()` — Lazy Branch Cloning
- `base → target` cloning fires on first access of any non-`base` branch
- ✅ Correctly inserts all columns including `as_spoken_text`
- ✅ Branch isolation: `tab_context` filter on all reads and writes
- ⚠️ **Concern:** `delete + re-insert` pattern in `save_project_state` means any mid-save crash (power loss, process kill) will leave the branch **empty**. No transaction rollback guard outside the `with conn:` context manager (which does auto-rollback on exception, so this is actually safe in SQLite).

### `upsert_character()` — Thread Safety
- No explicit locking — SQLite's default serialized writes protect against concurrent Gradio threads hitting this simultaneously.

---

## 2. SRT Parsing (`tts_utils.py`) — Status: ✅ ROBUST

### `parse_srt()` — Core Parser
```python
RE_TIMESTAMP = re.compile(r"(\d{2}:\d{2}:\d{2}[,\.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,\.]\d{3})")
```
- ✅ Supports both `,` and `.` as decimal separator (handles European SRT variants)
- ✅ HTML tag stripping via pre-compiled `RE_HTML`
- ✅ Speaker name stripping via `RE_SPEAKER` (`Name:` prefix pattern)
- ✅ Sound effect/bracket stripping via `RE_BRACKETS` (`[...]`, `(...)`)
- ✅ Returns `[]` on missing file — no crash
- ✅ Skips blocks with `< 3` lines (index-only or malformed blocks)

### ⚠️ Known Gaps in `parse_srt()`
| Issue | Risk Level | Description |
|---|---|---|
| No `end_sec` validation | Low | If `end_sec < start_sec`, `duration_sec` will be negative. No clamp or error. |
| Multi-line text join | Medium | `" ".join(lines[2:])` collapses multi-line dialogue into one line — intentional for TTS but destroys formatting for multi-paragraph SRTs |
| Encoding fallback | Low | Only `utf-8` — no BOM handling or `latin-1` fallback for non-standard files |

### `write_srt()` — Output
- ✅ Correct SRT format: index, timestamp, text, blank line
- Uses `seconds_to_timestamp()` which outputs `HH:MM:SS,mmm` format correctly

### `process_srt_with_rust()` / `slow_python_srt_fallback()`
- ✅ Rust path uses `shift_srt_timing(input, output, shift_ms, speed_scale)` via PyO3
- ✅ Python fallback correctly applies `start_sec * speed_scale + shift_seconds`
- ⚠️ Python fallback imports `from tts_utils import parse_srt, write_srt` **inside itself** (self-import within the same module) — works but slightly redundant

---

## 3. SRT Upload & Dubbing Studio (`tts_gui.py`) — Status: ✅ FUNCTIONAL

### `on_srt_upload()` (line 338)
- ✅ Parses SRT, initializes all in-memory maps (`voice_map`, `pitch_map`, `text_map`, etc.)
- ✅ Populates `source_text_cache` from raw parsed text (pre-translation reference)
- ✅ Returns 10-column DataFrame: `["Line", "Start", "Dur", "Speed", "Pitch", "Vol", "Text", "As-Spoken", "Voice", "Scene"]`
- ⚠️ **Missing:** `speed_map` not initialized here (only `pitch_map` and `voice_map`). Speed defaults to `1.0` implicitly, but `self.speed_map = {}` remains empty until `apply_voice_assignment` is called.

### `save_project()` (line 513)
- ✅ Saves both a JSON snapshot (`tts_output/<name>.json`) AND SQLite state
- ✅ Persists all 15 fields including `as_spoken_text`, `source_text`, `persona`, `scene_id`
- ✅ First save creates project (`create_project`), subsequent saves update `dubbing` branch only
- ⚠️ **Issue:** First-time save writes to `base` AND `dubbing` branches but **NOT** `translation`, `ai_first`, or `standard`. Other tabs will trigger lazy cloning from `base` on first load — correct behavior but means first-time upload won't propagate to AI-Auto until user visits that tab.

### `save_translations()` (line 2001)
- ✅ Saves to `translation` branch
- ✅ Propagates (`text` field update) to `ai_first`, `standard`, `dubbing` branches **non-destructively** (preserves all other fields)
- ✅ Handles both dict-format and DataFrame-format inputs

### `connect_global_workspace()` (line 814)
- ✅ Single-query load: pulls `base`, `translation`, `ai_first`, `standard`, `dubbing` in one call
- ✅ Lazy cloning triggered per branch on demand
- ✅ Reconstructs all 5 tab DataFrames in a single method
- ⚠️ **Column schema drift:** `txc_df` uses `["Line", "Start", "Dur", "Transcription"]` while `srt_df` uses 10 columns — mismatched naming for "Transcription" vs "Text" between tabs could cause confusion in bidirectional sync handlers.

### `conform_project_subtitles_ui()` (line 3353)
- ✅ Copies `As-Spoken` text → `Myanmar Text/Text` column in DataFrame
- ✅ Updates `self.text_map` in memory
- ✅ Saves to DB (`base` context only — see issue below)
- ⚠️ **Critical Issue:** `self.db.load_project(self.current_project_id)` at line 3379 loads `base` context (no `tab_context` argument = defaults to `'base'`). Then `self.db.save_project_state(self.current_project_id, db_lines)` also saves to `'base'`. **The conform operation does NOT propagate to `dubbing`, `ai_first`, or `standard` branches.** Users conforming subtitles in the Dubbing Studio will not see the changes reflected in AI-Auto or Standard Render without re-syncing.

---

## 4. Notepad Editor — Status: ✅ FUNCTIONAL WITH MINOR GAPS

### `manual_save_to_db_project()` (line 4434)
- ✅ Validates SRT content via `parse_srt()` before saving
- ✅ Non-destructive merge: preserves existing voice/pitch/persona mappings by index
- ✅ Handles new lines (beyond existing count) with safe defaults
- ✅ Copies `source_text` only when it matches original text (pre-translation guard)
- ⚠️ **Issue:** Saves only to `base` context — same propagation gap as `conform_project_subtitles_ui`

### `validate_and_save_editor()` (line 4501)
- ✅ Write → parse → validate round-trip
- ✅ Returns downloadable SRT file + preview
- ✅ No DB write (intentional — just file output)

---

## 5. Summary of Issues Found

### 🔴 Critical
| # | Location | Issue |
|---|---|---|
| C1 | `conform_project_subtitles_ui` L3379 | Saves conformed subtitles only to `base` context, NOT propagated to `dubbing`/`ai_first`/`standard` — breaks downstream tab sync |

### 🟡 Medium
| # | Location | Issue |
|---|---|---|
| M1 | `manual_save_to_db_project` | Same `base`-only save — notepad edits don't propagate to rendering tabs |
| M2 | `on_srt_upload` | `self.speed_map` not initialized — empty dict until first `apply_voice_assignment` call |
| M3 | `save_project` (first save) | Doesn't write `translation`, `ai_first`, `standard` branches — lazy clone handles it but is opaque to user |

### 🟢 Low / Informational
| # | Location | Issue |
|---|---|---|
| L1 | `parse_srt` | No negative duration guard |
| L2 | `parse_srt` | UTF-8 only — no BOM/latin-1 fallback |
| L3 | `_init_db` | `reference_audio` migration runs before table `CREATE IF NOT EXISTS` in code order |
| L4 | `slow_python_srt_fallback` | Self-import inside same module |
| L5 | Column naming | `Transcription` (Transcriber tab) vs `Text` (all other tabs) — semantically inconsistent |

---

## 6. Recommended Fixes

### Fix C1: Propagate conform to all branches
```python
# In conform_project_subtitles_ui(), after saving to 'base':
for ctx in ['dubbing', 'ai_first', 'standard', 'translation']:
    branch_data = self.db.load_project(self.current_project_id, ctx)
    if branch_data:
        branch_lines = branch_data.get("lines", [])
        for idx in range(min(len(branch_lines), len(self.text_map))):
            branch_lines[idx]["text"] = self.text_map.get(idx, branch_lines[idx]["text"])
        self.db.save_project_state(self.current_project_id, branch_lines, ctx)
```

### Fix M1: Propagate notepad save to all branches
Same pattern as Fix C1 — apply after the `base` save in `manual_save_to_db_project`.

### Fix M2: Initialize `speed_map` in `on_srt_upload`
```python
self.speed_map = {i: 1.0 for i in range(len(entries))}
```

---

## 7. Overall Assessment

The SRT parsing core is **robust and production-ready**. The database layer is **well-structured with proper migrations, lazy cloning, and cascade deletes**. The main systemic weakness is the **propagation gap** — conform and notepad DB saves only write to `base` and don't cascade to the rendering branches (`dubbing`, `ai_first`, `standard`). This means subtitle edits made in the SRT Processing tab may not be visible in AI-Auto or Standard Render until the user manually re-loads the workspace.

The fixes are straightforward (5-10 lines each) and low-risk.
