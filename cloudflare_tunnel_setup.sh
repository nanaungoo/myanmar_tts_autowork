#!/usr/bin/env bash
# cloudflare_tunnel_setup.sh — Automated Cloudflare free service tunnel deployment script
# Enables remote automated AI agents to connect securely to local Gradio APIs and UIs.

set -e

echo "=========================================================="
echo "⚡ Cloudflare Tunnel Quick-Launch Configuration"
echo "=========================================================="

# Check if cloudflared is installed
if ! command -v cloudflared &> /dev/null; then
    echo "⬇️ cloudflared CLI not found. Downloading package..."
    # Auto-detect architecture
    ARCH=$(uname -m)
    if [ "$ARCH" = "x86_64" ]; then
        curl -L --output cloudflared.deb https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb
        sudo dpkg -i cloudflared.deb
        rm cloudflared.deb
    elif [[ "$ARCH" = "aarch64" || "$ARCH" = "arm" ]]; then
        # Termux or Android architecture download
        curl -L --output cloudflared https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-arm64
        chmod +x cloudflared
        sudo mv cloudflared /usr/local/bin/ || mv cloudflared $PREFIX/bin/
    else
        echo "❌ Unsupported architecture: $ARCH. Please install cloudflared manually."
        exit 1
    fi
fi

echo "✅ cloudflared is installed. Launching public tunnel..."
echo "----------------------------------------------------------"
echo "💡 The local Gradio Studio runs on port 7860."
echo "💡 Cloudflare will generate a secure, temporary public URL (e.g. *.trycloudflare.com)"
echo "💡 Remote AI Agents can use this URL to trigger prediction APIs directly."
echo "----------------------------------------------------------"

# Launch tunnel securely in a background session or standard block
cloudflared tunnel --url http://localhost:7860
