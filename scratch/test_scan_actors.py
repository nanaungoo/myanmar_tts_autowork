import os
import sys
import asyncio
import pandas as pd

sys.path.append(os.getcwd())

from tts_db import DatabaseManager
from tts_gui import create_ui

async def main():
    db = DatabaseManager()
    projects = db.list_projects()
    if not projects:
        print("❌ No projects in database.")
        return
    
    print("📂 Available Projects:")
    for p in projects:
        project_id = p[0]
        project_name = p[1]
        data = db.load_project(project_id)
        source_file = data.get("source_file")
        print(f"   Project ID: {project_id}, Name: {project_name}, Source File: {source_file}")
        
        # Test loading
        print(f"--- Testing Actor Scan for Project {project_id} ({project_name}) ---")
        if not source_file or not os.path.exists(source_file):
            print(f"   ⚠️ Source file does not exist locally: {source_file}")
            continue
        
        # Let's instantiate AITranslator to check API key
        from tts_translator import AITranslator
        # Mock class for loading settings
        class DummyGUI:
            def __init__(self):
                self.db = db
            def _load_api_key(self):
                return os.environ.get("GEMINI_API_KEY", "")
            def get_ai_config(self, vendor, scope):
                return {"model": "gemini-3.1-flash-lite", "rpm": 15, "tpm": 1000000}
        
        gui = DummyGUI()
        api_key = gui._load_api_key()
        if not api_key:
            print("❌ No GEMINI_API_KEY found in env or db.")
            continue
        
        # Load script lines
        script_lines = []
        for l in data.get("lines", []):
            script_lines.append({"line_index": l.get("line_index", 0), "text": l.get("text", "")})
            
        print(f"   Loaded {len(script_lines)} lines from database.")
        print(f"   First 3 lines:")
        for l in script_lines[:3]:
            print(f"     L{l['line_index']+1}: {l['text']}")
            
        # Initialize AITranslator
        translator = AITranslator(vendor="gemini", api_key=api_key, model_name="gemini-3.1-flash-lite")
        print(f"   Initialized translator with model: {translator.model_name}, SDK available: {translator.client is not None}")
        
        # Run speakers analysis
        print("   🤖 Running analyze_speakers...")
        res, msg = await translator.analyze_speakers(source_file, script_lines)
        print(f"   Result: {res}")
        print(f"   Message: {msg}")

if __name__ == "__main__":
    asyncio.run(main())
