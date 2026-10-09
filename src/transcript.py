"""YouTube URL parsing and transcript retrieval."""

from __future__ import annotations

import logging
import re
from typing import Any
from urllib.parse import parse_qs, urlparse

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    CouldNotRetrieveTranscript,
    HTTPError,
    InvalidVideoId,
    IpBlocked,
    NoTranscriptFound,
    RequestBlocked,
    TranscriptsDisabled,
    VideoUnavailable,
    YouTubeRequestFailed,
)

from src.exceptions import (
    EmptyTranscriptError,
    InvalidYouTubeURLError,
    LanguageUnavailableError,
    NetworkError,
    RateLimitError,
    TranscriptDisabledError,
    TranscriptUnavailableError,
)
from src.models import TranscriptLanguage, TranscriptSnippet

logger = logging.getLogger(__name__)

VIDEO_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{11}$")


def extract_video_id(url: str) -> str:
    """Extract a YouTube video id from supported URL formats."""

    parsed = urlparse(url.strip())
    host = parsed.netloc.lower().replace("www.", "")

    if host in {"youtube.com", "m.youtube.com", "music.youtube.com"} and parsed.path == "/watch":
        video_id = parse_qs(parsed.query).get("v", [""])[0]
    elif host == "youtu.be":
        video_id = parsed.path.strip("/").split("/")[0]
    elif host in {"youtube.com", "m.youtube.com"} and parsed.path.startswith("/shorts/"):
        video_id = parsed.path.split("/")[2] if len(parsed.path.split("/")) > 2 else ""
    else:
        raise InvalidYouTubeURLError()

    if not VIDEO_ID_PATTERN.fullmatch(video_id):
        raise InvalidYouTubeURLError()
    return video_id


class TranscriptService:
    """Small wrapper around youtube-transcript-api."""

    def __init__(self, api: YouTubeTranscriptApi | None = None) -> None:
        self.api = api or YouTubeTranscriptApi()

    def list_languages(self, video_id: str) -> list[TranscriptLanguage]:
        """Return transcript languages available for the video."""

        try:
            transcript_list = self.api.list(video_id)
            languages = [
                TranscriptLanguage(
                    code=item.language_code,
                    name=item.language,
                    is_generated=item.is_generated,
                )
                for item in transcript_list
            ]
        except TranscriptsDisabled as exc:
            raise TranscriptDisabledError() from exc
        except (InvalidVideoId, VideoUnavailable) as exc:
            raise TranscriptUnavailableError("The video is unavailable or does not exist.") from exc
        except (IpBlocked, RequestBlocked) as exc:
            raise RateLimitError("YouTube is temporarily blocking transcript requests. Try again later.") from exc
        except (HTTPError, YouTubeRequestFailed) as exc:
            raise NetworkError() from exc
        except CouldNotRetrieveTranscript as exc:
            raise TranscriptUnavailableError() from exc
        except Exception as exc:
            logger.exception("Failed to list transcript languages")
            raise TranscriptUnavailableError() from exc

        if not languages:
            raise TranscriptUnavailableError("No transcript languages were found for this video.")
        return languages

    def fetch_transcript(self, video_id: str, language_code: str = "en") -> list[TranscriptSnippet]:
        """Fetch transcript snippets for a selected language."""

        try:
            fetched = self.api.fetch(video_id, languages=(language_code,))
        except TranscriptsDisabled as exc:
            raise TranscriptDisabledError() from exc
        except NoTranscriptFound as exc:
            raise LanguageUnavailableError() from exc
        except (InvalidVideoId, VideoUnavailable) as exc:
            raise TranscriptUnavailableError("The video is unavailable or does not exist.") from exc
        except (IpBlocked, RequestBlocked) as exc:
            raise RateLimitError("YouTube is temporarily blocking transcript requests. Try again later.") from exc
        except (HTTPError, YouTubeRequestFailed) as exc:
            raise NetworkError() from exc
        except CouldNotRetrieveTranscript as exc:
            raise TranscriptUnavailableError() from exc
        except Exception as exc:
            logger.exception("Failed to fetch transcript")
            raise TranscriptUnavailableError() from exc

        snippets = [_snippet_from_api(item) for item in fetched]
        if not snippets:
            raise EmptyTranscriptError()
        return snippets


def _snippet_from_api(item: Any) -> TranscriptSnippet:
    if isinstance(item, dict):
        return TranscriptSnippet(
            start=float(item.get("start", 0)),
            duration=float(item.get("duration", 0)),
            text=str(item.get("text", "")).strip(),
        )

    return TranscriptSnippet(
        start=float(getattr(item, "start", 0)),
        duration=float(getattr(item, "duration", 0)),
        text=str(getattr(item, "text", "")).strip(),
    )
