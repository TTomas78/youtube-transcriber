# YouTube to Text

CLI tool to transcribe YouTube videos to plain text using local Whisper models.

## Requirements

- Python 3.9+
- ffmpeg installed and available in PATH

## Installation

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Usage

```bash
python main.py "https://www.youtube.com/watch?v=VIDEO_ID" --output transcripcion.txt
```

## Tests

```bash
pytest
```
