FROM python:3.11-slim

# Install ffmpeg and git (required by yt-dlp/whisper)
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy dependency files first to leverage Docker cache
COPY requirements.txt pyproject.toml ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY . .

# Install package in editable mode
RUN pip install -e .

# Create directory for Whisper model cache
RUN mkdir -p /root/.cache/whisper

# Expose API port
EXPOSE 8000

# Default command runs the API server
CMD ["python", "api_main.py"]
