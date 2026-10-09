"""Application-specific exceptions with user-facing messages."""


class KnowledgeMapperError(Exception):
    """Base exception for expected application errors."""

    user_message = "Something went wrong while processing the video."

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or self.user_message)


class InvalidYouTubeURLError(KnowledgeMapperError):
    user_message = "Enter a valid YouTube URL."


class TranscriptUnavailableError(KnowledgeMapperError):
    user_message = "A transcript is not available for this video."


class TranscriptDisabledError(TranscriptUnavailableError):
    user_message = "Transcripts are disabled for this video."


class EmptyTranscriptError(TranscriptUnavailableError):
    user_message = "The transcript is empty."


class LanguageUnavailableError(TranscriptUnavailableError):
    user_message = "The selected transcript language is not available."


class MissingApiKeyError(KnowledgeMapperError):
    user_message = "Set GEMINI_API_KEY before processing a video."


class AiProcessingError(KnowledgeMapperError):
    user_message = "Gemini could not process the transcript. Try again later."


class InvalidAiResponseError(AiProcessingError):
    user_message = "Gemini returned data that did not match the expected schema."


class RateLimitError(KnowledgeMapperError):
    user_message = "The upstream service is rate-limiting requests. Wait a moment and try again."


class NetworkError(KnowledgeMapperError):
    user_message = "A network request failed. Check your connection and try again."
