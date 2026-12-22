"""Errors that are safe to show to API callers."""


class TranscriptError(Exception):
    """A request failed for a reason the caller should see."""

    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
