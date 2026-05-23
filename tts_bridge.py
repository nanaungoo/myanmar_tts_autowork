import os
import json
import sqlite3
import numpy as np
from typing import Optional, List, Tuple, Any
from tts_logger import logger

# Try importing official Google GenAI SDK and Pydantic
GENAI_SDK_AVAILABLE = False
try:
    from google import genai
    from google.genai import types
    from pydantic import BaseModel, Field
    GENAI_SDK_AVAILABLE = True
except ImportError:
    logger.warning("⚠️ google-genai or pydantic SDK not available. Acoustic Gemini analysis will run in DSP fallback mode.")

if GENAI_SDK_AVAILABLE:
    class VoiceAcousticProfile(BaseModel):
        detected_gender: str = Field(description="The detected gender of the speaker. Output EXACTLY 'Male' or 'Female'.")
        voice_persona: str = Field(description="A highly detailed speech persona describing the speaker's vocal characteristics (e.g. 'A slow, raspy, authoritative mature male with a low pitch').")
        recommended_cinematic_voice: str = Field(description="The recommended prebuilt voice actor to use as a base. Output EXACTLY 'Aoede', 'Kore', 'Puck', 'Charon', or 'Fenrir' based on gender and style (Aoede/Kore for female, Puck/Charon/Fenrir for male).")
        pacing_speed: float = Field(description="The estimated pacing speed ratio of the speech (usually between 0.85 and 1.15, where 1.0 is natural/medium).")

def estimate_speaker_gender_dsp(wav_path: str) -> Tuple[str, str, str]:
    """
    Termux-optimized offline DSP heuristic fallback.
    Estimates fundamental frequency (F0) using autocorrelation to classify gender and recommend base voice.
    """
    logger.info(f"🎛️ Running offline DSP heuristic pitch detection on: {os.path.basename(wav_path)}")
    try:
        import soundfile as sf
        data, samplerate = sf.read(wav_path)
        if len(data.shape) > 1:
            data = data[:, 0]  # Mono conversion
        
        # Limit signal length for speed
        max_samples = 5 * samplerate
        if len(data) > max_samples:
            data = data[:max_samples]

        # Calculate autocorrelation for F0 search range [60Hz, 350Hz]
        min_lag = int(samplerate / 350)
        max_lag = int(samplerate / 60)
        
        # Fast autocorrelation
        r = np.correlate(data, data, mode='full')
        r = r[len(data) - 1 + min_lag : len(data) - 1 + max_lag]
        
        if len(r) == 0:
            raise ValueError("Empty correlation array.")
            
        peak_lag = np.argmax(r) + min_lag
        f0 = samplerate / peak_lag
        
        logger.info(f"📊 Estimated fundamental F0 frequency: {f0:.2f} Hz")
        
        # Gender classification boundaries (Standard human voicing F0 ranges)
        if f0 > 165.0:
            return "Female", "Kore", f"A clear, normal-pitched female voice speaking at around {f0:.1f}Hz fundamental frequency."
        else:
            return "Male", "Charon", f"A deep, resonant male voice speaking at around {f0:.1f}Hz fundamental frequency."
            
    except Exception as e:
        logger.warning(f"⚠️ DSP heuristic fundamental estimation failed: {e}. Falling back to default gender parameters.")
        # Failsafe default
        return "Female", "Kore", "A pleasant, expressive voice of neutral standard pitch."

def extract_speaker_audio_segment(db_path: str, source_path: str, project_id: int, character_name: str, output_dir: str) -> Optional[str]:
    """
    Slices a 5-10 second segment of the original source audio where the specified speaker is speaking.
    Uses time timelines registered during transcription stage.
    """
    logger.info(f"🎬 Slicing default vocal segment for character '{character_name}' from project {project_id}...")
    
    if not os.path.exists(source_path):
        logger.error(f"❌ Original source file not found at: {source_path}")
        return None
        
    os.makedirs(output_dir, exist_ok=True)
    
    # Query database for character line mappings
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Fetch the speaker's registered lines
        cursor.execute('''
            SELECT line_ids FROM character_registry 
            WHERE project_id = ? AND character_name = ?
        ''', (project_id, character_name))
        row = cursor.fetchone()
        if not row or not row[0]:
            logger.warning(f"⚠️ No character entry or line mappings found for '{character_name}' in project {project_id}.")
            conn.close()
            return None
            
        line_ids = json.loads(row[0])
        if not line_ids:
            logger.warning(f"⚠️ Speaker '{character_name}' has 0 registered lines.")
            conn.close()
            return None
            
        # Select best dialogue candidate (prioritize lines with 3s - 10s duration for optimal acoustic profile)
        placeholders = ','.join(['?'] * len(line_ids))
        query = f'''
            SELECT start_sec, duration_sec, line_index FROM project_lines
            WHERE project_id = ? AND line_index IN ({placeholders})
            ORDER BY CASE WHEN duration_sec BETWEEN 3.0 AND 10.0 THEN 0 ELSE 1 END, duration_sec DESC
        '''
        cursor.execute(query, [project_id] + line_ids)
        lines = cursor.fetchall()
        conn.close()
        
        if not lines:
            logger.warning(f"⚠️ No lines found in project_lines for index mapping.")
            return None
            
        # Choose the best line segment
        start_sec, duration_sec, line_index = lines[0]
        logger.info(f"🎯 Selected Line Index L{line_index+1} (Start: {start_sec}s, Duration: {duration_sec}s) as casting profile.")
        
        # Slice target WAV segment
        output_file = os.path.join(output_dir, f"cached_reference_{character_name.replace(' ', '_')}.wav")
        
        # Try dynamic slicing using soundfile
        try:
            import soundfile as sf
            data, samplerate = sf.read(source_path)
            
            start_sample = int(start_sec * samplerate)
            end_sample = int((start_sec + duration_sec) * samplerate)
            
            # Bound validation
            start_sample = max(0, min(start_sample, len(data)))
            end_sample = max(start_sample, min(end_sample, len(data)))
            
            # Sliced slice
            segment_data = data[start_sample:end_sample]
            sf.write(output_file, segment_data, samplerate)
            
            logger.info(f"✅ Sliced speaker segment successfully saved to: {output_file}")
            return output_file
            
        except Exception as slice_err:
            logger.error(f"❌ Soundfile direct audio slice failed: {slice_err}. Trying pydub fallback...")
            
            try:
                from pydub import AudioSegment
                audio = AudioSegment.from_file(source_path)
                
                start_ms = int(start_sec * 1000)
                end_ms = int((start_sec + duration_sec) * 1000)
                
                sliced = audio[start_ms:end_ms]
                sliced.export(output_file, format="wav")
                
                logger.info(f"✅ Sliced speaker segment successfully saved (pydub) to: {output_file}")
                return output_file
            except Exception as pydub_err:
                logger.error(f"❌ Slicing fallback also failed: {pydub_err}.")
                return None
                
    except Exception as db_err:
        logger.error(f"❌ Database mapping slicing failed: {db_err}")
        return None

def analyze_reference_audio(ref_path: str, api_key: Optional[str] = None, model_name: str = "gemini-3.1-flash-lite") -> dict:
    """
    Ingests reference voice WAV and invokes official Gemini Multimodal API to analyze and output:
    - detected_gender
    - voice_persona
    - recommended_cinematic_voice
    - pacing_speed
    Falls back to DSP heuristics if SDK is unavailable, API key is missing, or offline.
    """
    logger.info(f"🧠 Bridging reference audio to AI-Mode analysis: {os.path.basename(ref_path)}")
    
    if not os.path.exists(ref_path):
        logger.error(f"❌ Reference audio file does not exist: {ref_path}")
        return {
            "detected_gender": "Female",
            "voice_persona": "A normal pleasant female voice.",
            "recommended_cinematic_voice": "Kore",
            "pacing_speed": 1.0
        }
        
    # Check if we should fallback to DSP due to missing API key or offline status
    if not GENAI_SDK_AVAILABLE or not api_key:
        logger.info("ℹ️ SDK not available or API Key is blank. Proceeding with high-speed offline DSP classification.")
        gender, base_voice, desc = estimate_speaker_gender_dsp(ref_path)
        return {
            "detected_gender": gender,
            "voice_persona": desc,
            "recommended_cinematic_voice": base_voice,
            "pacing_speed": 1.0
        }

    # Running Online Multimodal Analysis via google-genai Client
    try:
        client = genai.Client(api_key=api_key)
        
        logger.info(f"📤 Uploading {os.path.basename(ref_path)} to Google GenAI Files API...")
        uploaded_file = client.files.upload(file=ref_path)
        logger.info(f"🚀 Upload complete. File URI: {uploaded_file.uri}")
        
        prompt = (
            "You are a professional film casting director. Listen carefully to the vocal tone, pacing, pitch, and physical age in the attached audio clip.\n"
            "Produce a structured JSON output describing the speaker's vocal characteristics so we can synthesize a matching voice.\n"
            "Recommend the best matching cinematic base voice choosing EXACTLY from: 'Aoede', 'Kore', 'Puck', 'Charon', or 'Fenrir'.\n"
            "- Aoede/Kore: Best for female speakers.\n"
            "- Puck/Charon/Fenrir: Best for male speakers.\n"
            "Estimate speech pacing relative to normal (1.0 is medium/average, 0.85 is slow, 1.15 is very fast)."
        )
        
        # Use simple fallback if model has "live" in it
        model = model_name
        if "live" in model.lower():
            model = "gemini-3.1-flash-lite"
            
        logger.info(f"🧠 Prompting Multimodal Model {model} for Voice profile...")
        response = client.models.generate_content(
            model=model,
            contents=[uploaded_file, prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=VoiceAcousticProfile,
                temperature=0.2,
            )
        )
        
        result = json.loads(response.text)
        logger.info(f"✨ Successfully parsed voice metadata: {result}")
        
        # Try deleting the file to keep quota clean
        try:
            client.files.delete(name=uploaded_file.name)
        except Exception:
            pass
            
        return result
        
    except Exception as e:
        logger.error(f"❌ Multimodal analysis failed: {e}. Falling back to offline DSP Pitch extraction...")
        # Fallback to offline DSP
        gender, base_voice, desc = estimate_speaker_gender_dsp(ref_path)
        return {
            "detected_gender": gender,
            "voice_persona": desc,
            "recommended_cinematic_voice": base_voice,
            "pacing_speed": 1.0
        }

def compute_voice_similarity(file_a: str, file_b: str) -> float:
    """
    Computes voice similarity score between two audio files.
    Uses Termux-optimized acoustic DSP feature extraction (Spectral Envelope + Pitch Correlation).
    Returns similarity score in range [0.0, 1.0].
    """
    logger.info(f"🎙️ Computing voice similarity: {os.path.basename(file_a)} <-> {os.path.basename(file_b)}")
    if not os.path.exists(file_a) or not os.path.exists(file_b):
        logger.error("❌ One or both audio files do not exist.")
        return 0.0

    try:
        import soundfile as sf
        
        # Load audio file A
        data_a, sr_a = sf.read(file_a)
        if len(data_a.shape) > 1:
            data_a = data_a[:, 0]  # Mono conversion
        
        # Load audio file B
        data_b, sr_b = sf.read(file_b)
        if len(data_b.shape) > 1:
            data_b = data_b[:, 0]  # Mono conversion

        # Limit signal length for performance (max 10 seconds)
        max_samples_a = 10 * sr_a
        max_samples_b = 10 * sr_b
        if len(data_a) > max_samples_a: data_a = data_a[:max_samples_a]
        if len(data_b) > max_samples_b: data_b = data_b[:max_samples_b]

        # A. F0/Pitch Similarity via Autocorrelation
        def get_median_f0(data, sr):
            try:
                min_lag = int(sr / 350)
                max_lag = int(sr / 60)
                
                # Frame-based F0 analysis to get rolling median
                frame_len = int(sr * 0.05)
                hop_len = int(sr * 0.025)
                f0s = []
                for i in range(0, len(data) - frame_len, hop_len):
                    frame = data[i:i+frame_len]
                    r = np.correlate(frame, frame, mode='full')
                    r = r[len(frame)-1 + min_lag : len(frame)-1 + max_lag]
                    if len(r) > 0:
                        lag = np.argmax(r) + min_lag
                        f0 = sr / lag
                        if 60 <= f0 <= 350:
                            f0s.append(f0)
                return np.median(f0s) if f0s else 150.0
            except:
                return 150.0

        f0_a = get_median_f0(data_a, sr_a)
        f0_b = get_median_f0(data_b, sr_b)
        
        # Normalized Pitch Similarity score
        pitch_diff = abs(f0_a - f0_b)
        pitch_similarity = 1.0 - min(1.0, pitch_diff / max(f0_a, f0_b, 1.0))

        # B. Spectral Envelope (Timbre) Cosine Similarity
        def get_spectral_envelope(data, sr, n_fft=1024):
            frame_len = min(len(data), n_fft)
            if frame_len < 256:
                return np.zeros(n_fft // 2 + 1)
            
            window = np.hanning(frame_len)
            framed = data[:frame_len] * window
            spectrum = np.abs(np.fft.rfft(framed, n=n_fft))
            
            # Smooth using simple window rolling average to form spectral envelope
            kernel_size = 15
            kernel = np.ones(kernel_size) / kernel_size
            envelope = np.convolve(spectrum, kernel, mode='same')
            
            norm = np.linalg.norm(envelope)
            return envelope / (norm if norm > 0 else 1.0)

        env_a = get_spectral_envelope(data_a, sr_a)
        env_b = get_spectral_envelope(data_b, sr_b)

        # Timbre Cosine Similarity
        timbre_similarity = float(np.dot(env_a, env_b))

        # Combined Match Score (70% timbre profile, 30% fundamental pitch profile)
        combined_score = 0.7 * timbre_similarity + 0.3 * pitch_similarity
        logger.info(f"📊 Acoustic Comparison: Pitch_Sim={pitch_similarity:.2f}, Timbre_Sim={timbre_similarity:.2f} -> Combined={combined_score:.4f}")
        return max(0.0, min(1.0, combined_score))
        
    except Exception as e:
        logger.error(f"❌ DSP acoustic voice similarity calculation failed: {e}")
        return 0.0

def cluster_speaker_lines_offline(db_path: str, source_path: str, project_id: int) -> dict:
    """
    Termux-optimized offline speaker clustering.
    Slices each timeline segment, computes pairwise acoustic similarity signatures,
    and clusters dialogue timelines into unique voice groups (Voice_Group_1, Voice_Group_2, etc.).
    Returns mapping of line_index -> voice_group_id.
    """
    logger.info(f"🎙️ Running Offline Acoustic Speaker Clustering for project {project_id}...")
    line_to_group = {}
    
    try:
        import sqlite3
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT line_index, start_sec, duration_sec FROM project_lines WHERE project_id = ?", (project_id,))
        rows = cursor.fetchall()
        conn.close()
        
        if not rows:
            return {}
            
        import soundfile as sf
        import shutil
        
        # Temp dir
        temp_dir = os.path.join("./logs", f"cluster_{project_id}")
        os.makedirs(temp_dir, exist_ok=True)
        
        # 1. Slice audio segments for all dialogue timelines
        slices = []
        for line_index, start_sec, duration_sec in rows:
            start_sec = float(start_sec or 0.0)
            duration_sec = float(duration_sec or 0.0)
            if duration_sec < 0.5:
                continue
                
            line_wav = os.path.join(temp_dir, f"slice_L{line_index+1}.wav")
            try:
                data_wav, sr_wav = sf.read(source_path)
                start_sample = int(start_sec * sr_wav)
                end_sample = int((start_sec + duration_sec) * sr_wav)
                start_sample = max(0, min(start_sample, len(data_wav)))
                end_sample = max(start_sample, min(end_sample, len(data_wav)))
                
                segment_data = data_wav[start_sample:end_sample]
                sf.write(line_wav, segment_data, sr_wav)
                slices.append({"line_index": line_index, "wav_path": line_wav})
            except Exception as e:
                logger.error(f"Failed to slice line {line_index+1}: {e}")
                
        # 2. Leader-Follower Clustering based on compute_voice_similarity
        groups = [] # List of dicts: {"group_id": "Group_1", "representative_wav": "...", "member_indexes": [...]}
        group_counter = 1
        
        for item in slices:
            wav_path = item["wav_path"]
            line_idx = item["line_index"]
            
            # Compare with existing group representatives
            best_group = None
            best_score = -1.0
            
            for g in groups:
                score = compute_voice_similarity(wav_path, g["representative_wav"])
                if score > best_score:
                    best_score = score
                    best_group = g
                    
            # Threshold matching (0.65 similarity confidence)
            if best_group and best_score >= 0.65:
                best_group["member_indexes"].append(line_idx)
                line_to_group[line_idx] = best_group["group_id"]
            else:
                # Create a new group
                new_group_id = f"Voice_Group_{group_counter}"
                groups.append({
                    "group_id": new_group_id,
                    "representative_wav": wav_path,
                    "member_indexes": [line_idx]
                })
                line_to_group[line_idx] = new_group_id
                group_counter += 1
                
        # 3. Clean up sliced files
        try:
            shutil.rmtree(temp_dir)
        except Exception:
            pass
            
    except Exception as err:
        logger.error(f"❌ Offline speaker clustering failed: {err}")
        
    return line_to_group


