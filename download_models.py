import os
from huggingface_hub import hf_hub_download
from transformers import VitsModel, AutoTokenizer

# List of models to pre-download
MODELS = [
    "facebook/mms-tts-mya", # Myanmar
    "facebook/mms-tts-eng", # English
    "facebook/mms-tts-tha", # Thai
    "BricksDisplay/vits-cmn" # Chinese
]

def download_all():
    print("--- 🇲🇲 Myanmar TTS Model Pre-loader ---")
    print(f"Starting download of {len(MODELS)} models...")
    
    # Disable symlink warnings for Termux
    os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
    
    for model_id in MODELS:
        print(f"\n📦 Fetching: {model_id}...")
        try:
            # This downloads and caches the model files locally
            VitsModel.from_pretrained(model_id)
            AutoTokenizer.from_pretrained(model_id)
            print(f"✅ {model_id} is ready!")
        except Exception as e:
            print(f"❌ Error downloading {model_id}: {e}")

    print("\n--- All models downloaded and ready for OFFLINE use! ---")

if __name__ == "__main__":
    download_all()
