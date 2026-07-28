#!/data/data/com.termux/files/usr/bin/bash
# ==============================================================================
# setup_termux.sh - Automated Setup for Myanmar TTS (Optimized for Mobile/Termux)
# ==============================================================================
# This script installs all necessary packages and dependencies for running 
# the Myanmar TTS Engine locally on an Android phone using Termux.
# It uses the optimized ONNX backend, completely skipping heavy PyTorch libraries.

echo "========================================="
echo "📱 Myanmar TTS Pro - Termux Setup Utility"
echo "========================================="

# 1. Update Termux and install system packages
echo "➤ Updating package lists and upgrading system packages..."
pkg update -y && pkg upgrade -y

echo "➤ Installing essential system libraries (Python, Git, C/C++ Compilers)..."
pkg install -y python git clang make cmake wget curl pkg-config

# Some python packages need these dependencies in termux
pkg install -y libffi openssl binutils rust

# 2. Setup Python Virtual Environment (Optional but recommended)
echo "➤ Setting up Python environment..."
# Upgrade pip to latest
python3 -m pip install --upgrade pip

# 3. Install Requirements
echo "➤ Installing optimized Python dependencies (No PyTorch required!)..."
echo "   This will install sherpa-onnx, scipy, numpy, and other core tools."
# We use requirements-termux.txt which excludes torch
python3 -m pip install -r requirements-termux.txt

# 4. Final verification
echo "========================================="
echo "✅ Setup Complete!"
echo "You can now run the optimized engine via:"
echo "  python3 tts_gui.py"
echo "========================================="
