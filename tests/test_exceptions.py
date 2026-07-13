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
