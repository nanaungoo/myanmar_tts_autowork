# 🗄️ Myanmar TTS Database Structure

This document details the SQLite database schema (`.myanmar_tts.db`) used for the offline Myanmar Text-to-Speech (TTS) orchestrator and dubbing studio. The database serves as the persistent storage layer, managing projects, timeline segments, AI character rosters, video prompter logs, API quota rate limits, and audio synthesis history.

---

## 🗺️ Entity Relationship Blueprint

```mermaid
erDiagram
    PROJECTS ||--o{ PROJECT_LINES : "contains"
    PROJECTS ||--o{ CHARACTER_REGISTRY : "defines"
    PROJECTS ||--o{ SCENE_ANALYSIS : "analyzes"
    
    PROJECTS {
        int id PK
        string name
        string source_file
        datetime created_at
        datetime updated_at
    }

    PROJECT_LINES {
        int id PK
        int project_id FK
        int line_index
        real start_sec
        real duration_sec
        string text
        string source_text
        string as_spoken_text
        string voice
        int pitch
        real speed
        real volume
        string ref_audio
        int scene_id
        string persona
    }

    CHARACTER_REGISTRY {
        int id PK
        int project_id FK
        string character_name
        string gender
        string voice_name
        string persona
        string line_ids
        string reference_audio
        datetime updated_at
    }

    SCENE_ANALYSIS {
        int id PK
        int project_id FK
        string scene_id
        string video_prompt
        string narrative_recap
        string recap_audio_path
        datetime updated_at
    }

    HISTORY {
        int id PK
        string text
        string source
        datetime timestamp
        real duration
        string output_path
        string info
    }

    SETTINGS {
        string key PK
        string value
    }

    AI_USAGE_LOG {
        int id PK
        string vendor
        string model
        int tokens
        datetime timestamp
    }
```

---

## 📂 Detailed Table Schemas

### 1. `projects` Table
Manages the metadata for each active dubbing and translation studio workspace.

*   **Primary Purpose:** High-level project identification and tracking.
*   **Path Reference:** Loaded globally via the Universal Workspace Controller.

| Column | Type | Constraints / Default | Description |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Unique identifier for each workspace project. |
| `name` | `TEXT` | `NOT NULL` | User-defined project name. |
| `source_file` | `TEXT` | `NULL` | Absolute path to the original subtitle SRT/TXT file. |
| `created_at` | `DATETIME` | `DEFAULT CURRENT_TIMESTAMP` | System creation timestamp. |
| `updated_at` | `DATETIME` | `DEFAULT CURRENT_TIMESTAMP` | Last saved project state modification timestamp. |

---

### 2. `project_lines` Table
Houses individual dialogue timing blocks and localization scripts. Tracks fine-grained DSP speech properties (pitch, speed, and volume), reference audios, and speaker mappings.

*   **Primary Purpose:** Precise segment-by-segment timeline configuration and rendering.
*   **Relations:** Parent `project_id` links to `projects(id)` with cascade deletion.

| Column | Type | Constraints / Default | Description |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Unique identifier for the timeline segment. |
| `project_id` | `INTEGER` | `FOREIGN KEY` (Cascade) | Relates the line to its parent project. |
| `line_index` | `INTEGER` | | Chronological order index of the line. |
| `start_sec` | `REAL` | | Start timing boundary on the timeline (seconds). |
| `duration_sec` | `REAL` | | Duration limit allocated for the dialogue (seconds). |
| `text` | `TEXT` | | Target Myanmar text used for standard/live synthesis. |
| `source_text` | `TEXT` | | Original unmodified translation script (e.g. English). |
| `as_spoken_text`| `TEXT` | | Accurate transcript of synthesized vocal text (preserves typos). |
| `voice` | `TEXT` | | Voice configuration (e.g., standard neural/cloned name). |
| `pitch` | `INTEGER` | `DEFAULT 0` | Pitch shift in semitones (local Librosa/OLA DSP). |
| `speed` | `REAL` | `DEFAULT 1.0` | Speech speed rate multiplier (maximum cap: `2.2x`). |
| `volume` | `REAL` | `DEFAULT 1.0` | Segment volume gain scalar. |
| `ref_audio` | `TEXT` | | Path to target speaker sample for offline voice similarity alignment. |
| `scene_id` | `INTEGER` | | Associated video scene sequence identifier. |
| `persona` | `TEXT` | | AI vocal style or physical role preset parameters. |

---

### 3. `character_registry` Table
Registers identified speakers and maps their global cinematic characteristics (gender, prebuilt cinematic voice, emotional persona rules, and audio similarity profiles).

*   **Primary Purpose:** Cast management and dynamic speaker voice auto-mapping.
*   **Relations:** Relates to `projects(id)` with cascade deletion.

| Column | Type | Constraints / Default | Description |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Unique character identification index. |
| `project_id` | `INTEGER` | `FOREIGN KEY` (Cascade) | Links the character to the active project. |
| `character_name`| `TEXT` | `NOT NULL` | Raw parsed speaker name from subtitle tags. |
| `gender` | `TEXT` | `DEFAULT 'Unknown'` | Character's gender (helps automatic cinematic casting). |
| `voice_name` | `TEXT` | `DEFAULT 'Kore'` | Target cinematic prebuilt voice mapping. |
| `persona` | `TEXT` | `DEFAULT ''` | Emotional, stylistic, and age instructions for AI-Mode. |
| `line_ids` | `TEXT` | `DEFAULT '[]'` | JSON-serialized array of line index integers mapped to this actor. |
| `reference_audio`| `TEXT`| `DEFAULT ''` | Path to clean vocal sample used for offline acoustic matching. |
| `updated_at` | `DATETIME` | `DEFAULT CURRENT_TIMESTAMP` | Last casting profile adjustment timestamp. |

---

### 4. `scene_analysis` Table
Holds generative descriptions, storyboard prompts, and spoken narrations compiled for individual scene structures.

*   **Primary Purpose:** Feeds automated video prompters and narration tools.
*   **Relations:** Relates to `projects(id)` with cascade deletion.
*   **Constraints:** Enforces `UNIQUE(project_id, scene_id)` to prevent redundant scene splits.

| Column | Type | Constraints / Default | Description |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Scene prompter row index. |
| `project_id` | `INTEGER` | `FOREIGN KEY` (Cascade) | Links prompter details to the parent project. |
| `scene_id` | `TEXT` | | Alphanumeric representation of the scene group. |
| `video_prompt` | `TEXT` | | Detail-rich prompt generated for visual synthesis. |
| `narrative_recap`| `TEXT` | | Short Burmese summary detailing storyline changes. |
| `recap_audio_path`| `TEXT`| | File path of generated spoken narration for this scene. |
| `updated_at` | `DATETIME` | `DEFAULT CURRENT_TIMESTAMP` | Last compilation timestamp. |

---

### 5. `ai_usage_log` Table
Maintains cross-session log files of token volumes spent on API processing.

*   **Primary Purpose:** Tracks token usage and protects against daily API limit overruns.

| Column | Type | Constraints / Default | Description |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Usage entry index. |
| `vendor` | `TEXT` | | AI Model Vendor (e.g., `Google`, `OpenAI`, `DeepSeek`). |
| `model` | `TEXT` | | Exact model identifier used (e.g., `gemini-1.5-flash`). |
| `tokens` | `INTEGER` | | Combined token count (input + output) processed. |
| `timestamp` | `DATETIME` | `DEFAULT CURRENT_TIMESTAMP` | Request timestamp. |

---

### 6. `history` Table
Stores records of simple, one-shot offline or online voice synthesis events triggered outside of timeline tracks.

*   **Primary Purpose:** Audit log and direct retrieval of previously synthesized WAV clips.

| Column | Type | Constraints / Default | Description |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Audit log row index. |
| `text` | `TEXT` | | Synthesized input text. |
| `source` | `TEXT` | | Request pipeline identifier (e.g. `manual`, `quick_tts`). |
| `timestamp` | `DATETIME` | `DEFAULT CURRENT_TIMESTAMP` | Synthesis timestamp. |
| `duration` | `REAL` | | Output audio duration (seconds). |
| `output_path` | `TEXT` | | Wave file binary storage path on local disk. |
| `info` | `TEXT` | | Text parameters details (e.g. engine strategies, language, speed). |

---

### 7. `settings` Table
A light dictionary key-value schema containing system preferences and environment configurations.

*   **Primary Purpose:** Maintains configurations across server reboots (e.g. active translation nodes, interface localization language).

| Column | Type | Constraints / Default | Description |
| :--- | :--- | :--- | :--- |
| `key` | `TEXT` | `PRIMARY KEY` | Setting property name (e.g. `ui_language`). |
| `value` | `TEXT` | | Key setting payload stored as plain text. |

---

## 🏗️ SQLite Schema Generation DDL

```sql
-- Create Projects Table
CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    source_file TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Create Project Lines Table
CREATE TABLE IF NOT EXISTS project_lines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER,
    line_index INTEGER,
    start_sec REAL,
    duration_sec REAL,
    text TEXT,
    source_text TEXT,
    as_spoken_text TEXT,
    voice TEXT,
    pitch INTEGER,
    volume REAL,
    ref_audio TEXT,
    scene_id INTEGER,
    persona TEXT,
    speed REAL DEFAULT 1.0,
    FOREIGN KEY (project_id) REFERENCES projects (id) ON DELETE CASCADE
);

-- Create Character Registry Table
CREATE TABLE IF NOT EXISTS character_registry (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    character_name TEXT NOT NULL,
    gender TEXT DEFAULT 'Unknown',
    voice_name TEXT DEFAULT 'Kore',
    persona TEXT DEFAULT '',
    line_ids TEXT DEFAULT '[]',
    reference_audio TEXT DEFAULT '',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects (id) ON DELETE CASCADE
);

-- Create Scene Analysis Table
CREATE TABLE IF NOT EXISTS scene_analysis (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER,
    scene_id TEXT,
    video_prompt TEXT,
    narrative_recap TEXT,
    recap_audio_path TEXT,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects (id) ON DELETE CASCADE,
    UNIQUE(project_id, scene_id)
);

-- Create AI Usage Log Table
CREATE TABLE IF NOT EXISTS ai_usage_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vendor TEXT,
    model TEXT,
    tokens INTEGER,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Create Synthesis History Table
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT,
    source TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    duration REAL,
    output_path TEXT,
    info TEXT
);

-- Create System Settings Table
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
);
```
