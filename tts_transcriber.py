import os
import sys
import json
import wave
import requests
import zipfile
import logging
import subprocess
import numpy as np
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

class SherpaOnnxTranscriber(BaseTranscriber):
    def __init__(self, model_name: str = "csukuangfj/sherpa-onnx-nemotron-speech-streaming-en-0.6b-int8-2026-01-14"):
        self.model_name = model_name
        self.models_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "sherpa-onnx")
        os.makedirs(self.models_dir, exist_ok=True)
        
    def _check_model_files_complete(self, local_path: str) -> bool:
        if not os.path.isdir(local_path):
            return False
        try:
            files = os.listdir(local_path)
        except Exception:
            return False
            
        # Must have tokens
        tokens_present = any("tokens" in f and f.endswith(".txt") for f in files) or "tokens.txt" in files
        if not tokens_present:
            return False
            
        # Check ONNX files based on model type
        model_name_lower = self.model_name.lower()
        
        if "whisper" in model_name_lower:
            # Whisper offline needs encoder and decoder ONNX files
            has_encoder = any("encoder" in f.lower() and f.endswith(".onnx") for f in files)
            has_decoder = any("decoder" in f.lower() and f.endswith(".onnx") for f in files)
            return has_encoder and has_decoder
            
        elif "sense-voice" in model_name_lower or "sensevoice" in model_name_lower:
            # SenseVoice offline needs model ONNX file
            return any(f.endswith(".onnx") for f in files)
            
        elif "streaming" in model_name_lower or "online" in model_name_lower or "transducer" in model_name_lower:
            # Transducer online needs encoder, decoder, and joiner ONNX files
            has_encoder = any("encoder" in f.lower() and f.endswith(".onnx") for f in files)
            has_decoder = any("decoder" in f.lower() and f.endswith(".onnx") for f in files)
            has_joiner = any("joiner" in f.lower() and f.endswith(".onnx") for f in files)
            return has_encoder and has_decoder and has_joiner
            
        else:
            # CTC or general fallback
            return any(f.endswith(".onnx") for f in files)

    def download_model(self) -> str:
        """
        Download the model from Hugging Face hub if not present locally.
        Returns the local directory path of the model.
        """
        shortname = self.model_name.split("/")[-1]
        local_path = os.path.join(self.models_dir, shortname)
        
        # Check if already downloaded and has config/model files complete
        if self._check_model_files_complete(local_path):
            logger.info(f"📂 Using project-local sherpa-onnx model: {local_path}")
            return local_path

        logger.info(f"📡 Downloading sherpa-onnx model '{self.model_name}' from HF hub...")
        from huggingface_hub import snapshot_download
        
        allow_patterns = None
        # Optimize SenseVoice download: only download INT8 ONNX and tokens.txt to save ~900MB bandwidth
        if "sense-voice" in self.model_name.lower() or "sensevoice" in self.model_name.lower():
            allow_patterns = ["*model.int8.onnx", "*tokens.txt"]
            
        # Temporarily disable offline mode for downloading from HF Hub
        _saved_hf = os.environ.pop("HF_HUB_OFFLINE", None)
        _saved_tf = os.environ.pop("TRANSFORMERS_OFFLINE", None)
        try:
            snapshot_download(
                repo_id=self.model_name,
                local_dir=local_path,
                local_dir_use_symlinks=False,
                allow_patterns=allow_patterns
            )
            logger.info(f"✅ Model downloaded successfully to: {local_path}")
        finally:
            if _saved_hf:
                os.environ["HF_HUB_OFFLINE"] = _saved_hf
            if _saved_tf:
                os.environ["TRANSFORMERS_OFFLINE"] = _saved_tf
                
        return local_path

    def download_vad_model(self) -> str:
        """
        Download silero_vad.onnx to models/sherpa-onnx/silero_vad.onnx if not present.
        """
        vad_path = os.path.join(self.models_dir, "silero_vad.onnx")
        if os.path.exists(vad_path):
            return vad_path
            
        logger.info("📥 Downloading silero_vad.onnx model...")
        import urllib.request
        url = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/silero_vad.onnx"
        urllib.request.urlretrieve(url, vad_path)
        logger.info(f"✅ silero_vad.onnx saved to {vad_path}")
        return vad_path

    def _convert_to_16k_mono(self, input_path: str) -> Optional[str]:
        output_path = os.path.join(os.path.dirname(input_path), f"temp_16k_{os.path.basename(input_path)}.wav")
        cmd = [
            "ffmpeg", "-y", "-i", input_path,
            "-ar", "16000", "-ac", "1",
            "-acodec", "pcm_s16le",
            output_path
        ]
        try:
            logger.info("🎵 Converting audio to 16kHz Mono PCM for sherpa-onnx...")
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            return output_path
        except Exception as e:
            logger.error(f"❌ FFmpeg conversion failed: {e}")
            return None

    def transcribe(self, audio_path: str, language: str = "en", gap_threshold: float = 0.8, max_words: int = 15) -> List[dict]:
        try:
            import sherpa_onnx
            import soundfile as sf
        except ImportError as e:
            logger.error(f"❌ sherpa-onnx or soundfile is not installed: {e}")
            return []

        # Download model and VAD
        model_dir = self.download_model()
        vad_model_path = self.download_vad_model()

        # Convert audio to 16kHz Mono WAV
        wav_path = self._convert_to_16k_mono(audio_path)
        if not wav_path:
            return []

        # Read audio using soundfile (normalized float32)
        try:
            audio_data, sample_rate = sf.read(wav_path, dtype='float32')
            logger.info(f"🎵 sf.read: shape={audio_data.shape}, min={np.min(audio_data)}, max={np.max(audio_data)}, has_nan={np.any(np.isnan(audio_data))}")
            os.remove(wav_path) # cleanup temp file immediately
        except Exception as e:
            logger.error(f"❌ Failed to read wav file: {e}")
            if os.path.exists(wav_path):
                os.remove(wav_path)
            return []

        if sample_rate != 16000:
            logger.error(f"❌ Expected 16000Hz audio, got {sample_rate}Hz")
            return []

        # Initialize VAD
        vad_config = sherpa_onnx.VadModelConfig()
        vad_config.silero_vad.model = vad_model_path
        vad_config.silero_vad.threshold = 0.5
        vad_config.silero_vad.min_silence_duration = gap_threshold
        vad_config.silero_vad.min_speech_duration = 0.1
        vad_config.sample_rate = 16000
        
        # Pad audio with trailing silence to ensure VAD detects and closes active segments at the end
        padding_duration = max(2.0, gap_threshold + 0.5)
        silence_padding = np.zeros(int(16000 * padding_duration), dtype=np.float32)
        audio_data_padded = np.concatenate([audio_data, silence_padding])
        
        # Create Voice Activity Detector
        buffer_size = int(len(audio_data_padded) / 16000) + 100
        vad = sherpa_onnx.VoiceActivityDetector(vad_config, buffer_size_in_seconds=buffer_size)
        
        # Feed waveform in chunks of window_size (required for Silero VAD state updates)
        window_size = vad_config.silero_vad.window_size
        i = 0
        while i < len(audio_data_padded):
            chunk = audio_data_padded[i:i + window_size]
            if len(chunk) < window_size:
                chunk = np.pad(chunk, (0, window_size - len(chunk)), 'constant')
            vad.accept_waveform(chunk)
            i += window_size
        
        # Get speech segments from VAD
        speech_segments = []
        while not vad.empty():
            segment = vad.front
            # Copy start time and samples immediately before popping to prevent C++ memory reclamation
            speech_segments.append({
                "start": segment.start,
                "samples": np.array(segment.samples, dtype=np.float32)
            })
            vad.pop()

        if not speech_segments:
            logger.info("ℹ️ No speech segments detected by VAD.")
            return []

        logger.info(f"🎙️ VAD detected {len(speech_segments)} speech segments. Initializing recognizer...")

        # Initialize Recognizer based on model type
        recognizer = self._init_recognizer(model_dir)
        if not recognizer:
            return []

        is_online = isinstance(recognizer, sherpa_onnx.OnlineRecognizer)
        sentences = []

        # Transcribe each segment
        for idx, segment in enumerate(speech_segments):
            start_sec = segment["start"] / 16000.0
            duration_sec = len(segment["samples"]) / 16000.0
            samples_np = segment["samples"]
            
            # Feed segment audio to recognizer
            if is_online:
                stream = recognizer.create_stream()
                stream.accept_waveform(16000, samples_np)
                # Add tail paddings to flush final chunks in online models
                tail_paddings = np.zeros(int(0.66 * 16000), dtype=np.float32)
                stream.accept_waveform(16000, tail_paddings)
                stream.input_finished()
                while recognizer.is_ready(stream):
                    recognizer.decode_stream(stream)
                text = recognizer.get_result(stream).strip()
            else:
                stream = recognizer.create_stream()
                stream.accept_waveform(16000, samples_np)
                recognizer.decode_stream(stream)
                text = stream.result.text.strip()

            logger.info(f"🎙️ Segment {idx+1}: start={start_sec:.2f}s, dur={duration_sec:.2f}s -> Raw Text: '{text}'")
            if not text:
                continue

            sentences.append({
                "start_sec": round(start_sec, 3),
                "end_sec": round(start_sec + duration_sec, 3),
                "duration_sec": round(duration_sec, 3),
                "text": sanitize_repetitive_text(text)
            })

        logger.info(f"✅ sherpa-onnx transcription complete. Found {len(sentences)} segments.")
        return sentences

    def _init_recognizer(self, model_dir: str):
        import sherpa_onnx
        
        # Resolve common file names
        tokens_path = os.path.join(model_dir, "tokens.txt")
        if not os.path.exists(tokens_path):
            # Check for other variations like tiny.en-tokens.txt
            files = os.listdir(model_dir)
            t_file = next((f for f in files if "tokens" in f and f.endswith(".txt")), None)
            if t_file:
                tokens_path = os.path.join(model_dir, t_file)
            else:
                logger.error(f"❌ tokens file not found in {model_dir}")
                return None

        # Check files to determine model type
        files = os.listdir(model_dir)
        
        # Check if it is a transducer
        encoder_path = next((os.path.join(model_dir, f) for f in files if "encoder" in f and not "whisper" in f.lower() and not "tiny" in f.lower() and f.endswith(".onnx")), None)
        decoder_path = next((os.path.join(model_dir, f) for f in files if "decoder" in f and not "whisper" in f.lower() and not "tiny" in f.lower() and f.endswith(".onnx")), None)
        joiner_path = next((os.path.join(model_dir, f) for f in files if "joiner" in f and f.endswith(".onnx")), None)

        # Check if it is SenseVoice
        sense_voice_path = next((os.path.join(model_dir, f) for f in files if f.endswith(".onnx") and ("sense-voice" in model_dir.lower() or "sensevoice" in f.lower() or "sense_voice" in f.lower() or "model" in f.lower())), None)

        # Check if it is NeMo CTC
        ctc_path = next((os.path.join(model_dir, f) for f in files if "nemo" in model_dir.lower() and f.endswith(".onnx")), None)

        # Check if it is Whisper
        whisper_encoder = next((os.path.join(model_dir, f) for f in files if "encoder" in f.lower() and ("whisper" in f.lower() or "tiny" in f.lower() or "base" in f.lower() or "small" in f.lower() or "medium" in f.lower()) and f.endswith(".onnx")), None)
        whisper_decoder = next((os.path.join(model_dir, f) for f in files if "decoder" in f.lower() and ("whisper" in f.lower() or "tiny" in f.lower() or "base" in f.lower() or "small" in f.lower() or "medium" in f.lower()) and f.endswith(".onnx")), None)
        
        # Detect if streaming vs offline
        is_streaming = "streaming" in self.model_name.lower() or "online" in self.model_name.lower()

        try:
            if is_streaming:
                logger.info(f"⚙️ Initializing Online (Streaming) Recognizer for transducer model...")
                if not (encoder_path and decoder_path and joiner_path):
                    logger.error(f"❌ Transducer model files (encoder/decoder/joiner) missing in {model_dir}")
                    return None
                    
                return sherpa_onnx.OnlineRecognizer.from_transducer(
                    tokens=tokens_path,
                    encoder=encoder_path,
                    decoder=decoder_path,
                    joiner=joiner_path,
                    num_threads=2,
                    decoding_method="greedy_search"
                )
            else:
                logger.info(f"⚙️ Initializing Offline Recognizer...")
                if whisper_encoder and whisper_decoder:
                    logger.info(f"ℹ️ Detected Whisper model: {whisper_encoder}")
                    return sherpa_onnx.OfflineRecognizer.from_whisper(
                        encoder=whisper_encoder,
                        decoder=whisper_decoder,
                        tokens=tokens_path,
                        num_threads=2
                    )
                elif sense_voice_path:
                    logger.info(f"ℹ️ Detected SenseVoice model: {sense_voice_path}")
                    return sherpa_onnx.OfflineRecognizer.from_sense_voice(
                        model=sense_voice_path,
                        tokens=tokens_path,
                        num_threads=2,
                        use_itn=True
                    )
                elif encoder_path and decoder_path and joiner_path:
                    logger.info(f"ℹ️ Detected Transducer model: {encoder_path}")
                    return sherpa_onnx.OfflineRecognizer.from_transducer(
                        encoder=encoder_path,
                        decoder=decoder_path,
                        joiner=joiner_path,
                        tokens=tokens_path,
                        num_threads=2,
                        decoding_method="greedy_search"
                    )
                elif ctc_path:
                    logger.info(f"ℹ️ Detected NeMo CTC model: {ctc_path}")
                    return sherpa_onnx.OfflineRecognizer.from_nemo_ctc(
                        model=ctc_path,
                        tokens=tokens_path,
                        num_threads=2,
                        decoding_method="greedy_search"
                    )
                else:
                    fallback_path = next((os.path.join(model_dir, f) for f in files if f.endswith(".onnx")), None)
                    if fallback_path:
                        logger.info(f"ℹ️ Fallback CTC model: {fallback_path}")
                        return sherpa_onnx.OfflineRecognizer.from_nemo_ctc(
                            model=fallback_path,
                            tokens=tokens_path,
                            num_threads=2,
                            decoding_method="greedy_search"
                        )
                    logger.error(f"❌ No valid ONNX model file found in {model_dir}")
                    return None
        except Exception as e:
            logger.error(f"❌ Failed to instantiate sherpa-onnx recognizer: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None

# Factory for future extensibility
class TranscriberFactory:
    @staticmethod
    def get_transcriber(engine: str = "vosk", model_name: Optional[str] = None) -> BaseTranscriber:
        if engine == "vosk":
            return VoskTranscriber(model_name=model_name)
        elif engine == "whisper":
            return WhisperTranscriber(model_name=model_name or "openai/whisper-tiny")
        elif engine == "sherpa-onnx":
            return SherpaOnnxTranscriber(model_name=model_name or "csukuangfj/sherpa-onnx-nemotron-speech-streaming-en-0.6b-int8-2026-01-14")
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
