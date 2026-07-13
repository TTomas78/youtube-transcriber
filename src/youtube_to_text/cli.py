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
