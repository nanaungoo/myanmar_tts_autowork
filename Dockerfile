# 🐳 Dockerfile for Myanmar TTS & Cinematic Dubbing Studio
# Optimized for high-fidelity audio synthesis and offline/online hybrid orchestration

FROM python:3.10-slim AS builder

# Set shell and environment
SHELL ["/bin/bash", "-c"]
ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

# Install system compilation dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    git \
    ffmpeg \
    espeak-ng \
    libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy dependency requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -U pip setuptools wheel && \
    pip install --no-cache-dir -r requirements.txt

# --- Final Production Stage ---
FROM python:3.10-slim AS runner

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV TRANSFORMERS_OFFLINE=1
ENV HF_HUB_OFFLINE=1
ENV HOME=/root

# Install runtime system requirements
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    espeak-ng \
    libsndfile1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy site packages and binaries from builder stage
COPY --from=builder /usr/local/lib/python3.10/site-packages /usr/local/lib/python3.10/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy app code
COPY . .

# Create cache directories and download standard weights headlessly
RUN mkdir -p /root/.cache/huggingface/hub && \
    mkdir -p /root/.myanmar_tts && \
    mkdir -p /app/tts_output && \
    mkdir -p /app/logs

# Expose Gradio port
EXPOSE 7860

# Default execution running the web dashboard
CMD ["python3", "tts_gui.py"]
