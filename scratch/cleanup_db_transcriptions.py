import sqlite3
import os
import re

def sanitize_repetitive_text(text: str) -> str:
    if not text:
        return ""
    words = text.split()
    if len(words) <= 2:
        return text
        
    cleaned_words = []
    i = 0
    while i < len(words):
        def norm(w):
            return w.lower().strip(",.?!()\"'-")
            
        current_norm = norm(words[i])
        
        # Check single-word repetition
        repeat_count = 1
        j = i + 1
        while j < len(words) and norm(words[j]) == current_norm:
            repeat_count += 1
            j += 1
            
        if repeat_count > 2:
            cleaned_words.append(words[i])
            cleaned_words.append(words[i+1])
            i = j
        else:
            # Check two-word phrase repetition
            if i + 3 < len(words):
                phrase1 = (norm(words[i]), norm(words[i+1]))
                phrase2 = (norm(words[i+2]), norm(words[i+3]))
                if phrase1 == phrase2:
                    phrase_repeats = 1
                    k = i + 2
                    while k + 1 < len(words) and (norm(words[k]), norm(words[k+1])) == phrase1:
                        phrase_repeats += 1
                        k += 2
                    if phrase_repeats > 2:
                        cleaned_words.extend(words[i:i+4])
                        i = k
                        continue
            cleaned_words.append(words[i])
            i += 1
            
    return " ".join(cleaned_words)

def clean_database():
    db_path = os.path.expanduser('~/.myanmar_tts.db')
    if not os.path.exists(db_path):
        print(f"❌ Database not found at {db_path}")
        return
        
    print(f"🗄️ Connecting to database at {db_path}...")
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    
    cur.execute("SELECT id, name FROM projects")
    projects = cur.fetchall()
    print(f"📋 Found {len(projects)} projects in the database.")
    
    total_cleaned_lines = 0
    
    for pid, pname in projects:
        print(f"\n📁 Analyzing Project: {pname} (ID: {pid})...")
        cur.execute("SELECT id, line_index, text, source_text, tab_context FROM project_lines WHERE project_id = ? ORDER BY id", (pid,))
        lines = cur.fetchall()
        
        project_cleaned_count = 0
        for row_id, line_idx, text, source_text, tab_ctx in lines:
            cleaned_text = sanitize_repetitive_text(text) if text else ""
            cleaned_source = sanitize_repetitive_text(source_text) if source_text else ""
            
            needs_update = False
            update_vals = []
            
            if cleaned_text != text:
                needs_update = True
                print(f"   [Line {line_idx} - {tab_ctx}] Text cleaned:")
                print(f"     OLD: {text[:80]}...")
                print(f"     NEW: {cleaned_text[:80]}...")
                
            if cleaned_source != source_text:
                needs_update = True
                
            if needs_update:
                cur.execute(
                    "UPDATE project_lines SET text = ?, source_text = ? WHERE id = ?",
                    (cleaned_text, cleaned_source, row_id)
                )
                project_cleaned_count += 1
                total_cleaned_lines += 1
                
        if project_cleaned_count > 0:
            print(f"   ✅ Cleaned {project_cleaned_count} duplicate loop instances in Project {pid}.")
        else:
            print(f"   ✨ No Whisper repetition loops found in this project.")
            
    if total_cleaned_lines > 0:
        conn.commit()
        print(f"\n🎉 SUCCESS: Database clean complete! Total {total_cleaned_lines} row contexts successfully sanitized.")
    else:
        print(f"\n✨ Database is already fully clean. No actions needed.")
        
    conn.close()

if __name__ == "__main__":
    clean_database()
