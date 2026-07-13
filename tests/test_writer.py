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
