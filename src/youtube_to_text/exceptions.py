"""Custom exceptions for youtube_to_text."""


class ValidationError(Exception):
    """Raised when input validation fails."""


class DownloadError(Exception):
    """Raised when audio download fails."""


class TranscriptionError(Exception):
    """Raised when transcription fails."""
