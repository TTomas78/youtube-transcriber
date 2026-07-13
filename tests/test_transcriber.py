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
