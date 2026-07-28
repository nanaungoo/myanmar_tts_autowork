import os
import torch
import logging
import subprocess
import tempfile
import torchaudio
import numpy as np
from tts_logger import logger
from tts_utils import write_wav

try:
    from omnivoice import OmniVoice
    HAS_OMNIVOICE = True
except ImportError:
    HAS_OMNIVOICE = False

class OmniVoiceEngine:
    """
    Backend Engine for k2-fsa/OmniVoice
    Supports Zero-Shot Voice Cloning and Voice Design.
    """
    def __init__(self, model_id="k2-fsa/OmniVoice", device=None):
        self.model_id = model_id
        if device is None:
            self.device = "cuda:0" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device
            
        self.model = None

    def load_model(self):
        if not HAS_OMNIVOICE:
            logger.error("omnivoice package is not installed. Run: pip install omnivoice")
            raise ImportError("omnivoice package is missing.")
            
        if self.model is None:
            logger.info(f"Loading OmniVoice model '{self.model_id}' on {self.device}...")
            dtype = torch.float16 if "cuda" in self.device else torch.float32
            self.model = OmniVoice.from_pretrained(
                self.model_id, 
                device_map=self.device,
                dtype=dtype
            )
            logger.info("OmniVoice model loaded successfully.")

    def synthesize(self, text, ref_audio_path=None, voice_design_prompt=None, lang="my", output_path="output.wav"):
        """
        Synthesizes text using OmniVoice.
        """
        logger.info(f"OmniVoice Synthesis Triggered | Lang: {lang} | Mode: {'Clone' if ref_audio_path else 'Design' if voice_design_prompt else 'Auto'}")
        
        # 1. Ensure model is loaded (if using Python API)
        # Try using Python API first
        try:
            self.load_model()
            
            kwargs = {"text": text}
            if ref_audio_path and os.path.exists(ref_audio_path):
                kwargs["ref_audio"] = ref_audio_path
                # Optional: kwargs["ref_text"] = "" if you have the transcript of the ref_audio
            elif voice_design_prompt:
                kwargs["prompt"] = voice_design_prompt

            # Assuming the standard .infer() or __call__() method
            # As API docs for OmniVoice may evolve, we wrap it
            if hasattr(self.model, "infer"):
                audio_output = self.model.infer(**kwargs)
            else:
                audio_output = self.model(**kwargs)
                
            # Handle output saving (tuple of array/sr or tensor)
            if isinstance(audio_output, tuple):
                wav, sr = audio_output
                write_wav(output_path, sr, np.array(wav))
            else:
                # Assume torch tensor at 24kHz default
                wav = audio_output
                torchaudio.save(output_path, torch.tensor(wav).unsqueeze(0).cpu(), 24000)
                
            return output_path

        except Exception as api_err:
            logger.warning(f"Python API failed or not supported in this version: {api_err}. Falling back to CLI 'omnivoice-infer'...")
            return self._synthesize_via_cli(text, ref_audio_path, output_path)

    def _synthesize_via_cli(self, text, ref_audio_path, output_path):
        """
        Fallback method using the omnivoice-infer CLI tool.
        """
        cmd = [
            "omnivoice-infer",
            "--model", self.model_id,
            "--text", text,
            "--output", output_path
        ]
        
        if ref_audio_path and os.path.exists(ref_audio_path):
            cmd.extend(["--ref_audio", ref_audio_path])
            
        logger.info(f"Running CLI: {' '.join(cmd)}")
        
        try:
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
            logger.info("CLI synthesis completed successfully.")
            return output_path
        except subprocess.CalledProcessError as e:
            logger.error(f"OmniVoice CLI failed: {e.stderr}")
            raise RuntimeError(f"OmniVoice CLI failed: {e.stderr}")

# --- Standalone Testing ---
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    engine = OmniVoiceEngine()
    
    # Test text
    sample_text = "မင်္ဂလာပါ၊ ဤအသံသည် OmniVoice စနစ်ဖြင့် ဖန်တီးထားသော အသံဖြစ်ပါသည်။"
    
    try:
        out = engine.synthesize(
            text=sample_text,
            output_path="test_omnivoice_output.wav"
        )
        print(f"Success! Saved to {out}")
    except Exception as e:
        print(f"Failed: {e}")
