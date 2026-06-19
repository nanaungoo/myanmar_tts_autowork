import os
import unittest
import numpy as np
import scipy.io.wavfile as wavfile
import sqlite3
import json
import shutil
from tts_db import DatabaseManager
from tts_bridge import estimate_speaker_gender_dsp, extract_speaker_audio_segment, analyze_reference_audio

class TestVoiceBridge(unittest.TestCase):
    def setUp(self):
        self.test_db_path = ".test_bridge_persist.db"
        self.db = DatabaseManager(self.test_db_path)
        
        # Create test project
        self.project_id = self.db.create_project("Test Bridging Project", "source_test.wav")
        
        # Generate 5-second sine wave source WAV file (100Hz male-like pitch)
        self.source_wav_path = "source_test.wav"
        self.sample_rate = 8000
        t = np.linspace(0, 5, 5 * self.sample_rate, endpoint=False)
        # Sine wave of 100Hz frequency
        data = np.sin(2 * np.pi * 100 * t)
        wavfile.write(self.source_wav_path, self.sample_rate, data.astype(np.float32))
        
        # Register a character mapping to line index 0
        self.character_name = "Marcus"
        self.db.upsert_character(
            project_id=self.project_id,
            character_name=self.character_name,
            gender="Male",
            voice_name="Charon",
            persona="Authoritative deep voice",
            line_ids=[0]
        )
        
        # Create the project line corresponding to index 0
        lines_data = [
            {
                "start_sec": 1.0,
                "duration_sec": 3.0,
                "text": "Hello this is Marcus speaking authoritative deep lines.",
                "voice": "Charon",
                "pitch": 0,
                "volume": 1.0,
                "ref_audio": "",
                "scene_id": 1,
                "persona": "Authoritative deep voice",
                "speed": 1.0,
                "as_spoken_text": ""
            }
        ]
        self.db.save_project_state(self.project_id, lines_data)
        
        self.output_dir = "test_output_bridge"
        os.makedirs(self.output_dir, exist_ok=True)

    def tearDown(self):
        # Cleanup databases and temporary audio test assets
        if os.path.exists(self.test_db_path):
            os.remove(self.test_db_path)
        if os.path.exists(self.source_wav_path):
            os.remove(self.source_wav_path)
        if os.path.exists(self.output_dir):
            shutil.rmtree(self.output_dir)

    def test_audio_segment_slicing(self):
        """Verify that extract_speaker_audio_segment slices source WAV file correctly based on timelines."""
        sliced_path = extract_speaker_audio_segment(
            db_path=self.test_db_path,
            source_path=self.source_wav_path,
            project_id=self.project_id,
            character_name=self.character_name,
            output_dir=self.output_dir
        )
        
        self.assertIsNotNone(sliced_path)
        self.assertTrue(os.path.exists(sliced_path))
        self.assertTrue(sliced_path.endswith(".wav"))
        
        # Read back sliced audio and assert length is 3 seconds (3 * 8000 = 24000 samples)
        import soundfile as sf
        data, samplerate = sf.read(sliced_path)
        expected_len = 3.0 * self.sample_rate
        # Allow minor buffer tolerances
        self.assertAlmostEqual(len(data), expected_len, delta=100)

    def test_offline_dsp_pitch_detection(self):
        """Verify that offline DSP autocorrelation accurately detects the 100Hz tone as Male / Charon."""
        gender, voice, desc = estimate_speaker_gender_dsp(self.source_wav_path)
        
        self.assertEqual(gender, "Male")
        self.assertEqual(voice, "Charon")
        self.assertIn("100.0Hz", desc or "")

    def test_analyze_reference_audio_fallback(self):
        """Verify that analyze_reference_audio falls back cleanly to DSP heuristic profile when offline."""
        # Using None for api_key to force offline fallback trigger
        profile = analyze_reference_audio(self.source_wav_path, api_key=None)
        
        self.assertEqual(profile.get("detected_gender"), "Male")
        self.assertEqual(profile.get("recommended_cinematic_voice"), "Charon")
        self.assertIsNotNone(profile.get("voice_persona"))
        self.assertEqual(profile.get("pacing_speed"), 1.0)

if __name__ == "__main__":
    unittest.main()
