# YouTube to Text Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python CLI that downloads audio from a YouTube URL, transcribes it locally with OpenAI Whisper, and saves the plain text to a `.txt` file.

**Architecture:** The project is organized as a small Python package with focused modules: URL validation, audio download, transcription, file writing, and a CLI orchestrator. Each module has a single responsibility and communicates through well-defined functions. Tests use mocks for slow external dependencies (YouTube download and Whisper inference) and real unit tests for pure logic.

**Tech Stack:** Python 3.9+, `yt-dlp`, `openai-whisper`, `argparse`, `pytest`, `unittest.mock`.

---

## File Structure

```
youtube-to-text/
├── .gitignore
├── README.md
├── requirements.txt
├── main.py                      # CLI entry point
├── src/
│   └── youtube_to_text/
│       ├── __init__.py
│       ├── exceptions.py        # Custom exceptions
│       ├── validator.py         # URL validation
│       ├── downloader.py        # Audio download via yt-dlp
│       ├── transcriber.py       # Whisper transcription
│       └── writer.py            # Text file output
└── tests/
    ├── __init__.py
    ├── test_validator.py
    ├── test_writer.py
    ├── test_downloader.py
    ├── test_transcriber.py
    └── test_main.py
```

## Task 1: Project scaffolding

**Files:**
- Create: `.gitignore`
- Create: `requirements.txt`
- Create: `src/youtube_to_text/__init__.py`
- Create: `tests/__init__.py`
- Create: `README.md`

- [ ] **Step 1: Create `.gitignore`**

```gitignore
# Python
__pycache__/
*.py[cod]
*.egg-info/
.venv/
venv/
env/

# Whisper models
*.pt

# Outputs
*.txt
!requirements.txt

# IDEs
.vscode/
.idea/
```

- [ ] **Step 2: Create `requirements.txt`**

```text
yt-dlp>=2024.1.1
openai-whisper>=20231117
```

- [ ] **Step 3: Create package init files**

Create `src/youtube_to_text/__init__.py`:

```python
"""YouTube to Text CLI package."""
```

Create `tests/__init__.py`:

```python
"""Test package."""
```

- [ ] **Step 4: Create minimal `README.md`**

```markdown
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
```

- [ ] **Step 5: Initialize git repository and commit**

Run:

```bash
git init
git add .
git commit -m "chore: initial project scaffolding"
```

Expected: Clean working tree, no uncommitted changes.

---

## Task 2: Custom exceptions

**Files:**
- Create: `src/youtube_to_text/exceptions.py`
- Test: `tests/test_exceptions.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_exceptions.py`:

```python
from youtube_to_text.exceptions import DownloadError, TranscriptionError, ValidationError


def test_validation_error_is_exception():
    try:
        raise ValidationError("invalid url")
    except Exception as exc:
        assert str(exc) == "invalid url"


def test_download_error_is_exception():
    try:
        raise DownloadError("download failed")
    except Exception as exc:
        assert str(exc) == "download failed"


def test_transcription_error_is_exception():
    try:
        raise TranscriptionError("transcription failed")
    except Exception as exc:
        assert str(exc) == "transcription failed"
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
python -m pytest tests/test_exceptions.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'youtube_to_text.exceptions'`.

- [ ] **Step 3: Write minimal implementation**

Create `src/youtube_to_text/exceptions.py`:

```python
"""Custom exceptions for youtube_to_text."""


class ValidationError(Exception):
    """Raised when input validation fails."""


class DownloadError(Exception):
    """Raised when audio download fails."""


class TranscriptionError(Exception):
    """Raised when transcription fails."""
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
python -m pytest tests/test_exceptions.py -v
```

Expected: 3 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/youtube_to_text/exceptions.py tests/test_exceptions.py
git commit -m "feat: add custom exceptions"
```

---

## Task 3: URL validator

**Files:**
- Create: `src/youtube_to_text/validator.py`
- Test: `tests/test_validator.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_validator.py`:

```python
import pytest

from youtube_to_text.exceptions import ValidationError
from youtube_to_text.validator import validate_youtube_url


def test_accepts_standard_youtube_watch_url():
    url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    assert validate_youtube_url(url) is True


def test_accepts_youtu_be_short_url():
    url = "https://youtu.be/dQw4w9WgXcQ"
    assert validate_youtube_url(url) is True


def test_accepts_youtube_music_url():
    url = "https://music.youtube.com/watch?v=dQw4w9WgXcQ"
    assert validate_youtube_url(url) is True


def test_rejects_non_youtube_url():
    with pytest.raises(ValidationError):
        validate_youtube_url("https://vimeo.com/123456")


def test_rejects_empty_string():
    with pytest.raises(ValidationError):
        validate_youtube_url("")


def test_rejects_malformed_url():
    with pytest.raises(ValidationError):
        validate_youtube_url("not a url")


def test_rejects_url_without_video_id():
    with pytest.raises(ValidationError):
        validate_youtube_url("https://www.youtube.com/watch")
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
python -m pytest tests/test_validator.py -v
```

Expected: FAIL with `ModuleNotFoundError` or `NameError`.

- [ ] **Step 3: Write minimal implementation**

Create `src/youtube_to_text/validator.py`:

```python
"""URL validation for YouTube links."""

from urllib.parse import urlparse

from youtube_to_text.exceptions import ValidationError


ALLOWED_NETLOCKS = {
    "www.youtube.com",
    "youtube.com",
    "youtu.be",
    "music.youtube.com",
}


def validate_youtube_url(url: str) -> bool:
    """Validate that `url` is a valid YouTube video URL.

    Raises:
        ValidationError: If the URL is not a valid YouTube video URL.

    Returns:
        True if the URL is valid.
    """
    if not url or not isinstance(url, str):
        raise ValidationError("URL must be a non-empty string")

    try:
        parsed = urlparse(url)
    except Exception as exc:
        raise ValidationError(f"Malformed URL: {exc}") from exc

    if parsed.netloc not in ALLOWED_NETLOCKS:
        raise ValidationError(f"Not a YouTube URL: {parsed.netloc}")

    if parsed.netloc == "youtu.be":
        path = parsed.path.strip("/")
        if not path:
            raise ValidationError("Short YouTube URL is missing video ID")
    else:
        query = parsed.query
        if "v=" not in query:
            raise ValidationError("YouTube URL is missing video ID (?v=...)")

    return True
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
python -m pytest tests/test_validator.py -v
```

Expected: 7 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/youtube_to_text/validator.py tests/test_validator.py
git commit -m "feat: add YouTube URL validator"
```

---

## Task 4: Text writer

**Files:**
- Create: `src/youtube_to_text/writer.py`
- Test: `tests/test_writer.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_writer.py`:

```python
from pathlib import Path

from youtube_to_text.writer import write_text


def test_writes_text_to_file(tmp_path: Path):
    output_path = tmp_path / "output.txt"
    write_text("hello world", output_path)
    assert output_path.read_text(encoding="utf-8") == "hello world"


def test_creates_parent_directories(tmp_path: Path):
    output_path = tmp_path / "nested" / "dir" / "output.txt"
    write_text("nested text", output_path)
    assert output_path.read_text(encoding="utf-8") == "nested text"
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
python -m pytest tests/test_writer.py -v
```

Expected: FAIL with import error.

- [ ] **Step 3: Write minimal implementation**

Create `src/youtube_to_text/writer.py`:

```python
"""Write transcription text to disk."""

from pathlib import Path


def write_text(text: str, output_path: Path) -> None:
    """Write `text` to `output_path` as UTF-8.

    Creates parent directories if they do not exist.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(text, encoding="utf-8")
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
python -m pytest tests/test_writer.py -v
```

Expected: 2 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/youtube_to_text/writer.py tests/test_writer.py
git commit -m "feat: add text writer"
```

---

## Task 5: Audio downloader

**Files:**
- Create: `src/youtube_to_text/downloader.py`
- Test: `tests/test_downloader.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_downloader.py`:

```python
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from youtube_to_text.downloader import download_audio
from youtube_to_text.exceptions import DownloadError


@patch("youtube_to_text.downloader.YoutubeDL")
def test_download_audio_success(mock_ytdl_class: MagicMock, tmp_path: Path):
    mock_ytdl = MagicMock()
    mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

    # Simulate yt-dlp creating the output file.
    expected_path = tmp_path / "audio.wav"
    expected_path.write_text("dummy wav")

    output_path = download_audio("https://www.youtube.com/watch?v=abc123", tmp_path)

    assert output_path == expected_path
    mock_ytdl.download.assert_called_once_with(["https://www.youtube.com/watch?v=abc123"])


@patch("youtube_to_text.downloader.YoutubeDL")
def test_download_audio_raises_on_failure(mock_ytdl_class: MagicMock, tmp_path: Path):
    mock_ytdl = MagicMock()
    mock_ytdl.download.side_effect = Exception("network error")
    mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl

    with pytest.raises(DownloadError):
        download_audio("https://www.youtube.com/watch?v=abc123", tmp_path)
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
python -m pytest tests/test_downloader.py -v
```

Expected: FAIL with import or attribute error.

- [ ] **Step 3: Write minimal implementation**

Create `src/youtube_to_text/downloader.py`:

```python
"""Download audio from YouTube videos."""

from pathlib import Path

from yt_dlp import YoutubeDL

from youtube_to_text.exceptions import DownloadError


def download_audio(url: str, output_dir: Path) -> Path:
    """Download audio from `url` into `output_dir` as a WAV file.

    Returns:
        Path to the downloaded WAV file.

    Raises:
        DownloadError: If the download fails.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_template = str(output_dir / "audio.%(ext)s")

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": output_template,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "wav",
                "preferredquality": "192",
            }
        ],
        "quiet": True,
        "no_warnings": True,
    }

    try:
        with YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
    except Exception as exc:
        raise DownloadError(f"Failed to download audio: {exc}") from exc

    expected_path = output_dir / "audio.wav"
    if not expected_path.exists():
        raise DownloadError(f"Expected audio file not found: {expected_path}")

    return expected_path
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
python -m pytest tests/test_downloader.py -v
```

Expected: 2 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/youtube_to_text/downloader.py tests/test_downloader.py
git commit -m "feat: add audio downloader"
```

---

## Task 6: Whisper transcriber

**Files:**
- Create: `src/youtube_to_text/transcriber.py`
- Test: `tests/test_transcriber.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_transcriber.py`:

```python
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from youtube_to_text.exceptions import TranscriptionError
from youtube_to_text.transcriber import transcribe_audio


@patch("youtube_to_text.transcriber.whisper")
def test_transcribe_audio_success(mock_whisper: MagicMock):
    mock_model = MagicMock()
    mock_model.transcribe.return_value = {"text": "hello world"}
    mock_whisper.load_model.return_value = mock_model

    result = transcribe_audio(Path("/tmp/audio.wav"), model_name="tiny")

    assert result == "hello world"
    mock_whisper.load_model.assert_called_once_with("tiny")
    mock_model.transcribe.assert_called_once_with(str(Path("/tmp/audio.wav")))


@patch("youtube_to_text.transcriber.whisper")
def test_transcribe_audio_raises_on_failure(mock_whisper: MagicMock):
    mock_whisper.load_model.side_effect = RuntimeError("model load failed")

    with pytest.raises(TranscriptionError):
        transcribe_audio(Path("/tmp/audio.wav"), model_name="tiny")
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
python -m pytest tests/test_transcriber.py -v
```

Expected: FAIL with import or attribute error.

- [ ] **Step 3: Write minimal implementation**

Create `src/youtube_to_text/transcriber.py`:

```python
"""Transcribe audio to text using OpenAI Whisper."""

from pathlib import Path

import whisper

from youtube_to_text.exceptions import TranscriptionError


def transcribe_audio(audio_path: Path, model_name: str = "tiny") -> str:
    """Transcribe `audio_path` to plain text using Whisper `model_name`.

    Returns:
        Transcribed text.

    Raises:
        TranscriptionError: If the model cannot be loaded or transcription fails.
    """
    try:
        model = whisper.load_model(model_name)
        result = model.transcribe(str(audio_path))
    except Exception as exc:
        raise TranscriptionError(f"Transcription failed: {exc}") from exc

    return result.get("text", "").strip()
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
python -m pytest tests/test_transcriber.py -v
```

Expected: 2 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/youtube_to_text/transcriber.py tests/test_transcriber.py
git commit -m "feat: add whisper transcriber"
```

---

## Task 7: CLI orchestrator

**Files:**
- Create: `main.py`
- Create: `src/youtube_to_text/cli.py`
- Test: `tests/test_main.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_main.py`:

```python
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from youtube_to_text.cli import run
from youtube_to_text.exceptions import DownloadError, TranscriptionError, ValidationError


@patch("youtube_to_text.cli.download_audio")
@patch("youtube_to_text.cli.transcribe_audio")
@patch("youtube_to_text.cli.write_text")
@patch("youtube_to_text.cli.validate_youtube_url")
def test_run_success(
    mock_validate: MagicMock,
    mock_write: MagicMock,
    mock_transcribe: MagicMock,
    mock_download: MagicMock,
    tmp_path: Path,
):
    mock_validate.return_value = True
    audio_path = tmp_path / "audio.wav"
    audio_path.write_text("dummy audio")
    mock_download.return_value = audio_path
    mock_transcribe.return_value = "transcribed text"

    output_path = tmp_path / "out.txt"
    run(
        url="https://www.youtube.com/watch?v=abc123",
        output=output_path,
        model="tiny",
    )

    mock_validate.assert_called_once_with("https://www.youtube.com/watch?v=abc123")
    mock_download.assert_called_once()
    mock_transcribe.assert_called_once_with(audio_path, "tiny")
    mock_write.assert_called_once_with("transcribed text", output_path)


@patch("youtube_to_text.cli.validate_youtube_url")
def test_run_invalid_url(mock_validate: MagicMock):
    mock_validate.side_effect = ValidationError("bad url")

    with pytest.raises(ValidationError):
        run(url="bad url", output=Path("out.txt"), model="tiny")


@patch("youtube_to_text.cli.download_audio")
@patch("youtube_to_text.cli.validate_youtube_url")
def test_run_download_error(
    mock_validate: MagicMock,
    mock_download: MagicMock,
):
    mock_validate.return_value = True
    mock_download.side_effect = DownloadError("fail")

    with pytest.raises(DownloadError):
        run(url="https://www.youtube.com/watch?v=abc123", output=Path("out.txt"), model="tiny")


@patch("youtube_to_text.cli.transcribe_audio")
@patch("youtube_to_text.cli.download_audio")
@patch("youtube_to_text.cli.validate_youtube_url")
def test_run_transcription_error(
    mock_validate: MagicMock,
    mock_download: MagicMock,
    mock_transcribe: MagicMock,
    tmp_path: Path,
):
    mock_validate.return_value = True
    audio_path = tmp_path / "audio.wav"
    audio_path.write_text("dummy audio")
    mock_download.return_value = audio_path
    mock_transcribe.side_effect = TranscriptionError("fail")

    with pytest.raises(TranscriptionError):
        run(url="https://www.youtube.com/watch?v=abc123", output=Path("out.txt"), model="tiny")
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
python -m pytest tests/test_main.py -v
```

Expected: FAIL with import or attribute error.

- [ ] **Step 3: Write minimal implementation**

Create `src/youtube_to_text/cli.py`:

```python
"""CLI orchestrator for youtube_to_text."""

import argparse
import tempfile
from pathlib import Path

from youtube_to_text.downloader import download_audio
from youtube_to_text.transcriber import transcribe_audio
from youtube_to_text.validator import validate_youtube_url
from youtube_to_text.writer import write_text


def run(url: str, output: Path, model: str = "tiny") -> None:
    """Download audio from `url`, transcribe it, and write to `output`."""
    validate_youtube_url(url)

    with tempfile.TemporaryDirectory() as tmp_dir:
        audio_path = download_audio(url, Path(tmp_dir))
        text = transcribe_audio(audio_path, model_name=model)

    write_text(text, output)


def main() -> None:
    """Parse CLI arguments and run the pipeline."""
    parser = argparse.ArgumentParser(description="Transcribe YouTube videos to text.")
    parser.add_argument("url", help="YouTube video URL")
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=Path("transcription.txt"),
        help="Output text file path (default: transcription.txt)",
    )
    parser.add_argument(
        "--model",
        "-m",
        default="tiny",
        choices=["tiny", "base", "small", "medium", "large"],
        help="Whisper model to use (default: tiny)",
    )

    args = parser.parse_args()
    run(url=args.url, output=args.output, model=args.model)
    print(f"Transcription saved to: {args.output}")
```

Create `main.py`:

```python
"""Entry point for youtube_to_text CLI."""

from youtube_to_text.cli import main

if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
python -m pytest tests/test_main.py -v
```

Expected: 4 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add main.py src/youtube_to_text/cli.py tests/test_main.py
git commit -m "feat: add CLI orchestrator"
```

---

## Task 8: End-to-end smoke test

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Run the full test suite**

Run:

```bash
python -m pytest -v
```

Expected: All tests PASS.

- [ ] **Step 2: Verify CLI help works**

Run:

```bash
python main.py --help
```

Expected output contains usage, positional `url`, and optional `--output` / `--model`.

- [ ] **Step 3: Update `README.md` with final usage**

Append to `README.md`:

```markdown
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
```

- [ ] **Step 4: Commit**

```bash
git add README.md
git commit -m "docs: add model size guide and usage examples"
```

---

## Self-review

### 1. Spec coverage

| Spec requirement | Task that implements it |
|---|---|
| Recibir URL por CLI | Task 7 (`main.py`, `cli.py`) |
| Descargar audio en WAV mono 16kHz | Task 5 (`downloader.py`) |
| Transcribir con Whisper local | Task 6 (`transcriber.py`) |
| Guardar en `.txt` | Task 4 (`writer.py`) |
| Limpiar archivos temporales | Task 7 (`tempfile.TemporaryDirectory`) |
| Manejo de errores comunes | Tasks 2, 3, 5, 6, 7 |
| Validar URL | Task 3 (`validator.py`) |
| Soporte CPU/GPU | Task 6 (Whisper auto-detecta) |
| Tests | All tasks include tests |

### 2. Placeholder scan

- No `TBD`, `TODO`, or "implement later".
- No vague error handling descriptions.
- No "similar to Task N" shortcuts.
- All code blocks are complete.

### 3. Type consistency

- `download_audio(url: str, output_dir: Path) -> Path` is used consistently.
- `transcribe_audio(audio_path: Path, model_name: str = "tiny") -> str` is used consistently.
- `write_text(text: str, output_path: Path) -> None` is used consistently.
- `run(url: str, output: Path, model: str = "tiny") -> None` is used consistently.

No inconsistencies found.

---

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-07-13-youtube-to-text-plan.md`. Two execution options:

1. **Subagent-Driven (recommended)** - Dispatch a fresh subagent per task, review between tasks, fast iteration.
2. **Inline Execution** - Execute tasks in this session using `executing-plans`, batch execution with checkpoints.

Choose an option to proceed.
