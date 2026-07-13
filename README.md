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
pip install -e .
```

## Usage

```bash
python main.py "https://www.youtube.com/watch?v=VIDEO_ID" --output transcripcion.txt
```

## Model sizes

Choose a Whisper model with `--model`:

- `tiny` (default): fastest, lowest accuracy, ~75 MB
- `base`: good balance, ~150 MB
- `small`: better accuracy, ~500 MB
- `medium`: high accuracy, ~1.5 GB
- `large`: best accuracy, ~3 GB

Example:

```bash
python main.py "https://www.youtube.com/watch?v=VIDEO_ID" --output transcripcion.txt --model base
```

## Tests

```bash
pytest
```
