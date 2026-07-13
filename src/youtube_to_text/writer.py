"""Write transcription text to disk."""

from pathlib import Path


def write_text(text: str, output_path: Path) -> None:
    """Write `text` to `output_path` as UTF-8.

    Creates parent directories if they do not exist.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(text, encoding="utf-8")
