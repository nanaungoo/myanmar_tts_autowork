import sqlite3
import os
import json
from datetime import datetime
from typing import Optional, List, Tuple, Any
from tts_logger import logger

class DatabaseManager:
    """
    Termux-ready SQLite database system for Myanmar TTS.
    Handles project persistence, synthesis history, and global settings.
    """
    def __init__(self, db_path=None):
        if db_path is None:
            # Default to user's home or current directory if not in Termux
            base_dir = os.environ.get("HOME", ".")
            self.db_path = os.path.join(base_dir, ".myanmar_tts.db")
        else:
            self.db_path = db_path
            
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        """Initialize tables if they don't exist."""
        logger.info(f"🗄️ Initializing database at {self.db_path}")
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Projects Table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    source_file TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Project Lines Table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS project_lines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER,
                    line_index INTEGER,
                    start_sec REAL,
                    duration_sec REAL,
                    text TEXT,
                    voice TEXT,
                    pitch INTEGER,
                    volume REAL,
                    ref_audio TEXT,
                    scene_id INTEGER,
                    persona TEXT,
                    speed REAL DEFAULT 1.0,
                    tab_context TEXT DEFAULT 'base',
                    FOREIGN KEY (project_id) REFERENCES projects (id) ON DELETE CASCADE
                )
            ''')
            
            # Migration: Add ref_audio if it doesn't exist
            try:
                cursor.execute('ALTER TABLE project_lines ADD COLUMN ref_audio TEXT')
            except sqlite3.OperationalError:
                pass

            # Migration: Add scene_id for AI Video Prompter
            try:
                cursor.execute('ALTER TABLE project_lines ADD COLUMN scene_id INTEGER')
            except sqlite3.OperationalError:
                pass
            
            try:
                cursor.execute('ALTER TABLE projects ADD COLUMN source_file TEXT')
            except sqlite3.OperationalError:
                pass

            try:
                cursor.execute('ALTER TABLE project_lines ADD COLUMN persona TEXT')
            except sqlite3.OperationalError:
                pass
            
            try:
                cursor.execute('ALTER TABLE project_lines ADD COLUMN source_text TEXT')
            except sqlite3.OperationalError:
                pass
            
            try:
                cursor.execute('ALTER TABLE project_lines ADD COLUMN speed REAL DEFAULT 1.0')
            except sqlite3.OperationalError:
                pass
            
            try:
                cursor.execute('ALTER TABLE project_lines ADD COLUMN as_spoken_text TEXT')
            except sqlite3.OperationalError:
                pass

            # Migration: Add tab_context if it doesn't exist
            try:
                cursor.execute("ALTER TABLE project_lines ADD COLUMN tab_context TEXT DEFAULT 'base'")
            except sqlite3.OperationalError:
                pass

            # Migration: Add reference_audio to character_registry
            try:
                cursor.execute('ALTER TABLE character_registry ADD COLUMN reference_audio TEXT DEFAULT ""')
            except sqlite3.OperationalError:
                pass
            
            # Migration: Add emotion_tags to scene_analysis
            try:
                cursor.execute('ALTER TABLE scene_analysis ADD COLUMN emotion_tags TEXT')
            except sqlite3.OperationalError:
                pass

            
            # History Table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    text TEXT,
                    source TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    duration REAL,
                    output_path TEXT,
                    info TEXT
                )
            ''')
            
            # Settings Table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            ''')

            # AI Usage Log (For RPD/TPM tracking across sessions)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS ai_usage_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    vendor TEXT,
                    model TEXT,
                    tokens INTEGER,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Scene Analysis Table (Prompter Data)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS scene_analysis (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    project_id INTEGER,
                    scene_id TEXT,
                    video_prompt TEXT,
                    narrative_recap TEXT,
                    recap_audio_path TEXT,
                    emotion_tags TEXT,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (project_id) REFERENCES projects (id) ON DELETE CASCADE,
                    UNIQUE(project_id, scene_id)
                )
            ''')

            # Character Registry Table (AI-First Mode — Phase 8)
            cursor.execute('''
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
                )
            ''')

            conn.commit()

    # --- AI Usage Tracking ---
    def log_ai_usage(self, vendor: str, model: str, tokens: int) -> None:
        """Logs an AI request for usage tracking."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO ai_usage_log (vendor, model, tokens, timestamp)
                    VALUES (?, ?, ?, ?)
                ''', (vendor, model, tokens, datetime.now().isoformat()))
                conn.commit()
        except Exception as e:
            logger.error(f"❌ Failed to log AI usage: {e}")

    def get_daily_usage(self, vendor: str) -> Tuple[int, int]:
        """Returns the number of requests and tokens used in the last 24 hours."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                # 24 hours ago
                cursor.execute('''
                    SELECT COUNT(*), SUM(tokens) FROM ai_usage_log 
                    WHERE vendor = ? AND timestamp > datetime('now', '-1 day')
                ''', (vendor,))
                count, tokens = cursor.fetchone()
                return count or 0, tokens or 0
        except Exception as e:
            logger.error(f"❌ Failed to get usage: {e}")
            return 0, 0

    # --- History Management ---
    def add_history(self, text: str, duration: float, output_path: str, info: str = "", source: str = "manual") -> None:
        """Add a record to the synthesis history."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO history (text, source, timestamp, duration, output_path, info)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (text, source, datetime.now().isoformat(), duration, output_path, info))
                conn.commit()
        except Exception as e:
            logger.error(f"❌ Failed to add history: {e}")

    def get_history(self, limit: int = 200) -> List[dict]:
        """Retrieve synthesis history."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT timestamp, text, duration, output_path, source, info FROM history ORDER BY timestamp DESC LIMIT ?', (limit,))
                rows = cursor.fetchall()
                return [
                    {
                        "timestamp": row[0],
                        "text": row[1],
                        "duration": row[2],
                        "output": row[3],
                        "source": row[4],
                        "info": row[5]
                    } for row in rows
                ]
        except Exception as e:
            logger.error(f"❌ Failed to get history: {e}")
            return []

    def clear_history(self) -> None:
        """Clear all records from history."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM history')
                conn.commit()
                logger.info("🗑️ History cleared.")
        except Exception as e:
            logger.error(f"❌ Failed to clear history: {e}")

    def clear_all_data(self) -> None:
        """Wipe ALL records from the database (except settings)."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                # Use a transaction to ensure all or nothing
                cursor.execute('DELETE FROM project_lines')
                cursor.execute('DELETE FROM projects')
                cursor.execute('DELETE FROM history')
                cursor.execute('DELETE FROM ai_usage_log')
                cursor.execute('DELETE FROM character_registry')
                # We typically keep 'settings' to avoid losing API keys/configs
                # unless the user explicitly wants a factory reset.
                conn.commit()
                logger.info("💥 FULL DATABASE WIPE COMPLETED (Projects, History, Usage, Characters).")
        except Exception as e:
            logger.error(f"❌ Failed to wipe database: {e}")

    # --- Project Management ---
    def create_project(self, name: str, source_file: Optional[str] = None) -> int:
        """Create a new project and return its ID."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('INSERT INTO projects (name, source_file) VALUES (?, ?)', (name, source_file))
            conn.commit()
            return cursor.lastrowid

    def save_project_state(self, project_id: int, lines_data: List[dict], tab_context: str = 'base') -> None:
        """
        Save all lines for a project and context. 
        lines_data: list of dicts matching project_lines schema
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            # Clear existing lines for this project and context
            cursor.execute('DELETE FROM project_lines WHERE project_id = ? AND tab_context = ?', (project_id, tab_context))
            
            # Insert new lines
            for i, line in enumerate(lines_data):
                cursor.execute('''
                    INSERT INTO project_lines (project_id, line_index, start_sec, duration_sec, text, voice, pitch, volume, ref_audio, source_text, scene_id, persona, speed, as_spoken_text, tab_context)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    project_id, i, line.get('start_sec'), line.get('duration_sec'), 
                    line.get('text'), line.get('voice'), line.get('pitch', 0), line.get('volume', 1.0),
                    line.get('ref_audio', ""), line.get('source_text', line.get('text', "")),
                    line.get('scene_id', ""), line.get('persona', ""), line.get('speed', 1.0),
                    line.get('as_spoken_text', ""), tab_context
                ))
            
            cursor.execute('UPDATE projects SET updated_at = CURRENT_TIMESTAMP WHERE id = ?', (project_id,))
            conn.commit()

    def save_scene_analysis(self, project_id: int, scene_id: str, prompt: str, recap: str, audio_path: str = "", emotion_tags: str = "") -> None:
        """Saves or updates AI prompter analysis for a scene."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                try:
                    cursor.execute('''
                        INSERT INTO scene_analysis (project_id, scene_id, video_prompt, narrative_recap, recap_audio_path, emotion_tags, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                        ON CONFLICT(project_id, scene_id) DO UPDATE SET
                            video_prompt=excluded.video_prompt,
                            narrative_recap=excluded.narrative_recap,
                            recap_audio_path=excluded.recap_audio_path,
                            emotion_tags=excluded.emotion_tags,
                            updated_at=CURRENT_TIMESTAMP
                    ''', (project_id, scene_id, prompt, recap, audio_path, emotion_tags))
                except sqlite3.OperationalError as op_err:
                    # Fallback if emotion_tags column doesn't exist
                    logger.warning(f"⚠️ Missing emotion_tags column in scene_analysis: {op_err}")
                    cursor.execute('''
                        INSERT INTO scene_analysis (project_id, scene_id, video_prompt, narrative_recap, recap_audio_path, updated_at)
                        VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                        ON CONFLICT(project_id, scene_id) DO UPDATE SET
                            video_prompt=excluded.video_prompt,
                            narrative_recap=excluded.narrative_recap,
                            recap_audio_path=excluded.recap_audio_path,
                            updated_at=CURRENT_TIMESTAMP
                    ''', (project_id, scene_id, prompt, recap, audio_path))
                conn.commit()
        except Exception as e:
            logger.error(f"❌ Failed to save scene analysis: {e}")

    def get_project_analysis(self, project_id: int) -> List[dict]:
        """Retrieves all scene analysis for a project."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                try:
                    cursor.execute('''
                        SELECT scene_id, video_prompt, narrative_recap, recap_audio_path, emotion_tags
                        FROM scene_analysis WHERE project_id = ? ORDER BY scene_id ASC
                    ''', (project_id,))
                    rows = cursor.fetchall()
                    return [
                        {
                            "scene_id": r[0], "video_prompt": r[1],
                            "narrative_recap": r[2], "recap_audio_path": r[3],
                            "emotion_tags": r[4] if len(r) > 4 and r[4] is not None else ""
                        } for r in rows
                    ]
                except sqlite3.OperationalError:
                    cursor.execute('''
                        SELECT scene_id, video_prompt, narrative_recap, recap_audio_path
                        FROM scene_analysis WHERE project_id = ? ORDER BY scene_id ASC
                    ''', (project_id,))
                    rows = cursor.fetchall()
                    return [
                        {
                            "scene_id": r[0], "video_prompt": r[1],
                            "narrative_recap": r[2], "recap_audio_path": r[3],
                            "emotion_tags": ""
                        } for r in rows
                    ]
        except Exception as e:
            logger.error(f"❌ Failed to get scene analysis: {e}")
            return []

    def load_project(self, project_id: int, tab_context: str = 'base') -> Optional[dict]:
        """Load project lines and metadata for a specific tab context."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT name, source_file FROM projects WHERE id = ?', (project_id,))
            name_row = cursor.fetchone()
            if not name_row: return None
            
            # Lazy branch cloning:
            # If the context is not 'base', check if any lines exist for this context.
            # If not, clone the 'base' rows to this context branch.
            if tab_context != 'base':
                cursor.execute('SELECT COUNT(*) FROM project_lines WHERE project_id = ? AND tab_context = ?', (project_id, tab_context))
                count = cursor.fetchone()[0]
                if count == 0:
                    cursor.execute('SELECT COUNT(*) FROM project_lines WHERE project_id = ? AND tab_context = \'base\'', (project_id,))
                    base_count = cursor.fetchone()[0]
                    if base_count > 0:
                        logger.info(f"🌿 Lazily cloning base project branch to context '{tab_context}' for project {project_id}")
                        cursor.execute('''
                            INSERT INTO project_lines (project_id, line_index, start_sec, duration_sec, text, voice, pitch, volume, ref_audio, source_text, scene_id, persona, speed, as_spoken_text, tab_context)
                            SELECT project_id, line_index, start_sec, duration_sec, text, voice, pitch, volume, ref_audio, source_text, scene_id, persona, speed, as_spoken_text, ?
                            FROM project_lines WHERE project_id = ? AND tab_context = 'base'
                        ''', (tab_context, project_id))
                        conn.commit()

            cursor.execute('''
                SELECT line_index, start_sec, duration_sec, text, voice, pitch, volume, ref_audio, source_text, scene_id, persona, speed, as_spoken_text
                FROM project_lines WHERE project_id = ? AND tab_context = ? ORDER BY line_index ASC
            ''', (project_id, tab_context))
            lines = cursor.fetchall()
            
            return {
                "name": name_row[0],
                "source_file": name_row[1],
                "lines": [
                    {
                        "line_index": r[0], "start_sec": r[1], "duration_sec": r[2],
                        "text": r[3], "voice": r[4], "pitch": r[5], "volume": r[6], 
                        "ref_audio": r[7], "source_text": r[8], "scene_id": r[9] if r[9] is not None else "",
                        "persona": r[10] if r[10] is not None else "",
                        "speed": r[11] if r[11] is not None else 1.0,
                        "as_spoken_text": r[12] if r[12] is not None else ""
                    } for r in lines
                ]
            }

    def list_projects(self) -> List[Tuple[int, str, str]]:
        """List all saved projects."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT id, name, updated_at FROM projects ORDER BY updated_at DESC')
            return cursor.fetchall()

    def delete_project(self, project_id: int) -> bool:
        """Delete a project and its associated lines."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                # project_lines will be deleted via ON DELETE CASCADE
                cursor.execute('DELETE FROM projects WHERE id = ?', (project_id,))
                conn.commit()
                logger.info(f"🗑️ Deleted project ID: {project_id}")
                return True
        except Exception as e:
            logger.error(f"❌ Failed to delete project: {e}")
            return False

    # --- Settings Management ---
    def set_setting(self, key: str, value: Any) -> None:
        """Store a setting."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)', (key, str(value)))
            conn.commit()

    def get_setting(self, key: str, default: Any = None) -> Any:
        """Retrieve a setting."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT value FROM settings WHERE key = ?', (key,))
            row = cursor.fetchone()
            return row[0] if row else default

    # --- Character Registry Management (Phase 8: AI-First Mode) ---

    def save_character_registry(self, project_id: int, characters: List[dict]) -> None:
        """
        Save the full character registry for a project (replaces existing).
        Each character dict: {name, gender, voice_name, persona, line_ids: [int, ...], reference_audio}
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM character_registry WHERE project_id = ?', (project_id,))
                for char in characters:
                    cursor.execute('''
                        INSERT INTO character_registry
                            (project_id, character_name, gender, voice_name, persona, line_ids, reference_audio, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                    ''', (
                        project_id,
                        char.get('character_name', 'Unknown'),
                        char.get('gender', 'Unknown'),
                        char.get('voice_name', 'Kore'),
                        char.get('persona', ''),
                        json.dumps(char.get('line_ids', [])),
                        char.get('reference_audio', '')
                    ))
                conn.commit()
                logger.info(f"💾 Saved {len(characters)} characters for project {project_id}.")
        except Exception as e:
            logger.error(f"❌ Failed to save character registry: {e}")

    def get_character_registry(self, project_id: int) -> List[dict]:
        """Load the full character registry for a project."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT id, character_name, gender, voice_name, persona, line_ids, reference_audio
                    FROM character_registry WHERE project_id = ? ORDER BY id ASC
                ''', (project_id,))
                rows = cursor.fetchall()
                return [
                    {
                        "id": r[0],
                        "character_name": r[1],
                        "gender": r[2],
                        "voice_name": r[3],
                        "persona": r[4],
                        "line_ids": json.loads(r[5]) if r[5] else [],
                        "reference_audio": r[6] if len(r) > 6 and r[6] is not None else ""
                    } for r in rows
                ]
        except Exception as e:
            logger.error(f"❌ Failed to get character registry: {e}")
            return []

    def upsert_character(self, project_id: int, character_name: str, gender: str,
                         voice_name: str, persona: str, line_ids: List[int], reference_audio: str = "") -> int:
        """Insert or update a single character in the registry. Returns the character row ID."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT id FROM character_registry
                    WHERE project_id = ? AND character_name = ?
                ''', (project_id, character_name))
                existing = cursor.fetchone()
                if existing:
                    cursor.execute('''
                        UPDATE character_registry
                        SET gender=?, voice_name=?, persona=?, line_ids=?, reference_audio=?, updated_at=CURRENT_TIMESTAMP
                        WHERE id=?
                    ''', (gender, voice_name, persona, json.dumps(line_ids), reference_audio, existing[0]))
                    conn.commit()
                    return existing[0]
                else:
                    cursor.execute('''
                        INSERT INTO character_registry
                            (project_id, character_name, gender, voice_name, persona, line_ids, reference_audio, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                    ''', (project_id, character_name, gender, voice_name, persona, json.dumps(line_ids), reference_audio))
                    conn.commit()
                    return cursor.lastrowid
        except Exception as e:
            logger.error(f"❌ Failed to upsert character: {e}")
            return -1

    def delete_character(self, character_id: int) -> bool:
        """Remove a single character from the registry."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM character_registry WHERE id = ?', (character_id,))
                conn.commit()
                return True
        except Exception as e:
            logger.error(f"❌ Failed to delete character: {e}")
            return False

    def clear_character_registry(self, project_id: int) -> None:
        """Wipe all characters for a project (before re-running AI Actor Scan)."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM character_registry WHERE project_id = ?', (project_id,))
                conn.commit()
                logger.info(f"🗑️ Cleared character registry for project {project_id}.")
        except Exception as e:
            logger.error(f"❌ Failed to clear character registry: {e}")

if __name__ == "__main__":
    # Quick Test
    db = DatabaseManager(".test.db")
    db.add_history("Hello World", 2.5, "test.wav")
    print(db.get_history())
    os.remove(".test.db")
