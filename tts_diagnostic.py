import os
import sys
import importlib.util
import shutil
import socket
from pathlib import Path
from typing import Dict, Any

def check_package(package_name: str) -> bool:
    """Checks if a python package is installed."""
    return importlib.util.find_spec(package_name) is not None

def check_binary(binary_name: str) -> bool:
    """Checks if a system binary is available in PATH."""
    return shutil.which(binary_name) is not None

def check_connectivity(host: str = "8.8.8.8", port: int = 53, timeout: int = 2) -> bool:
    """Checks for internet access."""
    try:
        socket.setdefaulttimeout(timeout)
        socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect((host, port))
        return True
    except:
        return False

def check_models() -> bool:
    """Checks if the core MMS-TTS Myanmar model is downloaded."""
    # Standard HF cache path
    hf_cache = Path(os.path.expanduser("~/.cache/huggingface/hub"))
    if not hf_cache.exists():
        return False
    
    # Check for mms-tts-mya
    for folder in hf_cache.glob("models--facebook--mms-tts-mya"):
        if folder.is_dir():
            return True
    return False

def run_diagnostic() -> dict:
    """Runs a full system audit and returns a report."""
    espeak_installed = check_binary("espeak-ng") or check_binary("espeak")
    
    report = {
        "Connectivity": "🌐 Online" if check_connectivity() else "📡 Offline",
        "Core AI (Torch)": "✅ Installed" if check_package("torch") else "❌ Missing",
        "Transformers": "✅ Installed" if check_package("transformers") else "❌ Missing",
        "Audio Engine (FFmpeg)": "✅ Installed" if check_binary("ffmpeg") else "⚠️ Missing (Export limited)",
        "Fallback (espeak-ng)": "✅ Installed" if espeak_installed else "⚠️ Missing",
        "Online Engine (edge-tts)": "✅ Installed" if check_package("edge_tts") else "⚠️ Missing",
        "Mya Model Status": "📦 Ready" if check_models() else "📥 Not Downloaded"
    }
    
    # Recommendation
    if not espeak_installed:
        report["Recommendation"] = "💡 Run 'sudo apt install espeak-ng' or 'pkg install espeak-ng' to enable Fallback mode."
    elif report["Core AI (Torch)"] == "❌ Missing" and espeak_installed:
        report["Recommendation"] = "💡 Use 'Espeak' mode for low-resource synthesis."
    elif report["Connectivity"] == "📡 Offline" and report["Mya Model Status"] == "📥 Not Downloaded":
        report["Recommendation"] = "🚨 Internet required for first-time model download!"
    else:
        report["Recommendation"] = "🚀 System is ready for high-quality synthesis."
        
    return report

if __name__ == "__main__":
    print("\n🇲🇲 Myanmar TTS — System Diagnostic")
    print("="*35)
    diag = run_diagnostic()
    for key, val in diag.items():
        print(f"{key:25} : {val}")
    print("="*35)
