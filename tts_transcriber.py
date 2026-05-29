import os
import sys
import json
import wave
import requests
import zipfile
import logging
import subprocess
from abc import ABC, abstractmethod
from typing import List, Optional, Tuple

from tts_logger import logger

def sanitize_repetitive_text(text: str) -> str:
    """
    Sanitizes excessive repeating loops of words or phrases, which commonly occur 
    during silent or noisy gaps in Whisper/STT transcribers.
    """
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
        
        # Check single-word consecutive repetition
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
            # Check two-word phrase consecutive repetition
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

# Model Registry - Ready for multi-language scaling
VOSK_MODELS = {
    "en": "vosk-model-small-en-us-0.15",
    "cn": "vosk-model-small-cn-0.22",
    "fr": "vosk-model-small-fr-0.22"
}

# Whisper models stored alongside Vosk — one folder to copy to Termux
# Layout: models/whisper/<model-shortname>/  (e.g. models/whisper/whisper-tiny/)
WHISPER_MODELS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "whisper")

def _resolve_whisper_model_path(model_name: str) -> str:
    """
    Resolve the model path in order:
      1. Project-local  models/whisper/<shortname>/   (Termux-friendly, portable)
      2. HF hub model name as-is                      (downloads on first use if online)
    """
    # Extract short name: "openai/whisper-tiny" → "whisper-tiny"
    shortname = model_name.split("/")[-1]
    local_path = os.path.join(WHISPER_MODELS_DIR, shortname)
    if os.path.isdir(local_path) and os.path.exists(os.path.join(local_path, "config.json")):
        logger.info(f"📂 Using project-local Whisper model: {local_path}")
        return local_path
    logger.info(f"📡 Project-local model not found, using HF hub name: {model_name}")
    return model_name

class BaseTranscriber(ABC):
    """
    Engine-Agnostic Interface for Transcription.
    Ensures that any future engine (Whisper, Gemini) can plug directly into the pipeline.
    """
    @abstractmethod
    def transcribe(self, audio_path: str, language: str, gap_threshold: float = 0.8, max_words: int = 15) -> List[dict]:
        pass

class VoskTranscriber(BaseTranscriber):
    def __init__(self, models_dir: str = "models/vosk", model_name: Optional[str] = None):
        self.models_dir = models_dir
        self.selected_model_name = model_name
        os.makedirs(models_dir, exist_ok=True)
        try:
            import vosk
            self.vosk = vosk
        except ImportError:
            logger.error("Vosk is not installed. Please run 'pip install vosk'.")
            self.vosk = None

    def download_model(self, lang: str = "en") -> Optional[str]:
        model_name = self.selected_model_name or VOSK_MODELS.get(lang, VOSK_MODELS["en"])
        model_path = os.path.join(self.models_dir, model_name)
        if os.path.exists(model_path):
            return model_path

        url = f"https://alphacephei.com/vosk/models/{model_name}.zip"
        zip_path = os.path.join(self.models_dir, f"{model_name}.zip")
        
        logger.info(f"📥 Downloading Vosk model for '{lang}': {model_name}...")
        try:
            response = requests.get(url, stream=True)
            response.raise_for_status()
            
            with open(zip_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
                    
            logger.info(f"📦 Extracting model...")
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(self.models_dir)
                
            os.remove(zip_path)
            logger.info(f"✅ Vosk model ready: {model_path}")
            return model_path
        except Exception as e:
            logger.error(f"❌ Failed to download Vosk model: {e}")
            if os.path.exists(zip_path):
                os.remove(zip_path)
            return None

    def _convert_to_16k_mono(self, input_path: str) -> Optional[str]:
        output_path = os.path.join(os.path.dirname(input_path), f"temp_16k_{os.path.basename(input_path)}.wav")
        # Using ffmpeg directly via subprocess for robust conversion (matches VTR quality)
        cmd = [
            "ffmpeg", "-y", "-i", input_path,
            "-ar", "16000", "-ac", "1",
            "-acodec", "pcm_s16le",
            output_path
        ]
        try:
            logger.info("🎵 Converting audio to 16kHz Mono PCM...")
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            return output_path
        except Exception as e:
            logger.error(f"❌ FFmpeg conversion failed: {e}")
            return None

    def transcribe(self, audio_path: str, language: str = "en", gap_threshold: float = 0.8, max_words: int = 15) -> List[dict]:
        if not self.vosk: return []
        
        model_path = self.download_model(language)
        if not model_path: return []
        
        self.vosk.SetLogLevel(-1) # Hide verbose logs
        model = self.vosk.Model(model_path)
        
        wav_path = self._convert_to_16k_mono(audio_path)
        if not wav_path: return []

        wf = wave.open(wav_path, "rb")
        if wf.getnchannels() != 1 or wf.getframerate() != 16000 or wf.getsampwidth() != 2:
            logger.error("Audio format mismatch after conversion.")
            return []

        rec = self.vosk.KaldiRecognizer(model, wf.getframerate())
        rec.SetWords(True)

        results = []
        logger.info(f"🎙️ Starting transcription for {os.path.basename(audio_path)}...")
        while True:
            data = wf.readframes(4000)
            if len(data) == 0:
                break
            if rec.AcceptWaveform(data):
                res = json.loads(rec.Result())
                if 'result' in res:
                    results.extend(res['result'])

        res = json.loads(rec.FinalResult())
        if 'result' in res:
            results.extend(res['result'])
            
        wf.close()
        os.remove(wav_path) # Cleanup temp file

        # Format into SRT-like sentences based on natural gaps
        sentences = []
        if not results: return sentences
        
        current_sentence = []
        for word in results:
            if current_sentence:
                # Break sentence if gap > gap_threshold or length > max_words
                last_word = current_sentence[-1]
                if word['start'] - last_word['end'] > gap_threshold or len(current_sentence) > max_words:
                    sentences.append(self._format_sentence(current_sentence))
                    current_sentence = []
            current_sentence.append(word)
            
        if current_sentence:
            sentences.append(self._format_sentence(current_sentence))
            
        logger.info(f"✅ Transcription complete. Found {len(sentences)} segments.")
        return sentences

    def _format_sentence(self, words: List[dict]) -> dict:
        raw_text = " ".join([w['word'] for w in words])
        return {
            "start_sec": words[0]['start'],
            "end_sec": words[-1]['end'],
            "duration_sec": round(words[-1]['end'] - words[0]['start'], 2),
            "text": sanitize_repetitive_text(raw_text)
        }

class WhisperTranscriber(BaseTranscriber):
    def __init__(self, model_name: str = "openai/whisper-tiny"):
        self.model_name = model_name
        
    def transcribe(self, audio_path: str, language: str = "en", gap_threshold: float = 0.8, max_words: int = 15) -> List[dict]:
        # Resolve project-local path first (models/whisper/whisper-tiny/) for Termux portability
        resolved_model = _resolve_whisper_model_path(self.model_name)
        logger.info(f"🎙️ Loading Whisper model from: {resolved_model}")
        try:
            import torch
            from transformers import pipeline
        except ImportError:
            logger.error("transformers or torch not installed. Falling back to empty transcription.")
            return []
            
        device = "cuda" if torch.cuda.is_available() else "cpu"
        dtype = torch.float16 if device == "cuda" else torch.float32
        
        # ── Offline-mode compatibility fix ──
        # TRANSFORMERS_OFFLINE=1 can block cache lookups in some transformers versions.
        # Temporarily unset it so pipeline() can read local files, then restore immediately.
        _saved_tf_offline = os.environ.pop("TRANSFORMERS_OFFLINE", None)
        _saved_hf_offline = os.environ.pop("HF_HUB_OFFLINE", None)
        try:
            from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor
            
            is_local = os.path.isdir(resolved_model)
            
            # Explicitly load model and processor to prevent passing offline/cache configs (like local_files_only)
            # directly as keyword arguments to pipeline() where they contaminate generation_config/generate()
            model_kwargs = {"dtype": dtype}
            if is_local:
                model_kwargs["local_files_only"] = True
                
            model = AutoModelForSpeechSeq2Seq.from_pretrained(resolved_model, **model_kwargs)
            
            processor_kwargs = {}
            if is_local:
                processor_kwargs["local_files_only"] = True
                
            processor = AutoProcessor.from_pretrained(resolved_model, **processor_kwargs)
            
            pipe = pipeline(
                "automatic-speech-recognition",
                model=model,
                tokenizer=processor.tokenizer,
                feature_extractor=processor.feature_extractor,
                device=device,
                chunk_length_s=30,
                batch_size=8,
            )
        except Exception as e:
            logger.error(f"❌ Failed to load Whisper pipeline: {e}")
            return []
        finally:
            if _saved_tf_offline is not None:
                os.environ["TRANSFORMERS_OFFLINE"] = _saved_tf_offline
            if _saved_hf_offline is not None:
                os.environ["HF_HUB_OFFLINE"] = _saved_hf_offline
            
        logger.info(f"🎙️ Whisper transcribing '{audio_path}' (language={language})...")
        try:
            # We request word timestamps for custom segmentation
            result = pipe(audio_path, return_timestamps="word", generate_kwargs={"language": language})
        except Exception as e:
            logger.error(f"❌ Whisper transcription failed with word timestamps: {e}. Retrying with segment timestamps...")
            try:
                result = pipe(audio_path, return_timestamps=True, generate_kwargs={"language": language})
            except Exception as e2:
                logger.error(f"❌ Whisper transcription completely failed: {e2}")
                return []
                
        chunks = result.get("chunks", [])
        if not chunks:
            # If no chunks, fallback to single segment
            return [{
                "start_sec": 0.0,
                "end_sec": 10.0,
                "duration_sec": 10.0,
                "text": result.get("text", "")
            }]
            
        results = []
        for chunk in chunks:
            text = chunk.get("text", "").strip()
            if not text:
                continue
            ts = chunk.get("timestamp")
            if ts is None:
                continue
            start, end = ts
            if start is None:
                start = 0.0
            if end is None:
                end = start + 1.0
                
            results.append({
                "word": text,
                "start": start,
                "end": end
            })
            
        sentences = []
        if not results:
            return sentences
            
        current_sentence = []
        for item in results:
            if current_sentence:
                last_item = current_sentence[-1]
                gap = item['start'] - last_item['end']
                
                # Count actual words in current_sentence
                word_count = sum(len(w['word'].split()) for w in current_sentence)
                
                if gap > gap_threshold or word_count > max_words:
                    sentences.append(self._format_sentence(current_sentence))
                    current_sentence = []
            current_sentence.append(item)
            
        if current_sentence:
            sentences.append(self._format_sentence(current_sentence))
            
        logger.info(f"✅ Whisper transcription complete. Found {len(sentences)} segments.")
        return sentences

    def _format_sentence(self, words: List[dict]) -> dict:
        raw_text = " ".join([w['word'] for w in words])
        return {
            "start_sec": words[0]['start'],
            "end_sec": words[-1]['end'],
            "duration_sec": round(words[-1]['end'] - words[0]['start'], 2),
            "text": sanitize_repetitive_text(raw_text)
        }

# Factory for future extensibility
class TranscriberFactory:
    @staticmethod
    def get_transcriber(engine: str = "vosk", model_name: Optional[str] = None) -> BaseTranscriber:
        if engine == "vosk":
            return VoskTranscriber(model_name=model_name)
        elif engine == "whisper":
            return WhisperTranscriber(model_name=model_name or "openai/whisper-tiny")
        else:
            raise ValueError(f"Unknown transcription engine: {engine}")

def process_transcription_to_srt(
    audio_path: str, 
    output_srt_path: str, 
    engine: str = "vosk", 
    lang: str = "en",
    gap_threshold: float = 0.8,
    max_words: int = 15,
    model_name: Optional[str] = None
) -> Tuple[bool, List[dict]]:
    transcriber = TranscriberFactory.get_transcriber(engine, model_name=model_name)
    segments = transcriber.transcribe(audio_path, language=lang, gap_threshold=gap_threshold, max_words=max_words)
    
    if not segments:
        logger.error("Transcription returned no segments.")
        return False, []
        
    from tts_utils import write_srt
    write_srt(segments, output_srt_path)
    logger.info(f"💾 SRT saved to {output_srt_path}")
    return True, segments


# ── Phase 3: Prosody Bridge Coordinator ──
# Slices original audio into per-subtitle clips so they can be used
# as reference audio in the Prosody Bridge automatically.

def slice_audio_for_prosody(audio_path: str, segments: List[dict], output_dir: str) -> List[dict]:
    """
    Given a source audio file and a list of SRT segments (with start/end times),
    slice the audio into individual clips — one per subtitle line.
    These clips are used as reference audio for Prosody Bridge emotion cloning.
    
    Returns a list of dicts: [{ 'text': ..., 'start_sec': ..., 'ref_audio': path_to_clip }]
    """
    os.makedirs(output_dir, exist_ok=True)
    results = []
    
    try:
        from pydub import AudioSegment
        logger.info(f"✂️ Slicing {len(segments)} audio clips for Prosody Bridge...")
        source_audio = AudioSegment.from_file(audio_path)
        
        for i, seg in enumerate(segments):
            start_ms = int(seg["start_sec"] * 1000)
            end_ms = int((seg["start_sec"] + seg["duration_sec"]) * 1000)
            
            clip = source_audio[start_ms:end_ms]
            clip_path = os.path.join(output_dir, f"ref_clip_{i:04d}.wav")
            clip.export(clip_path, format="wav")
            
            results.append({
                "text": seg["text"],
                "start_sec": seg["start_sec"],
                "duration_sec": seg["duration_sec"],
                "ref_audio": clip_path
            })
        logger.info(f"✅ {len(results)} reference clips ready.")
    except Exception as e:
        logger.error(f"❌ Audio slicing failed: {e}")
    
    return results
