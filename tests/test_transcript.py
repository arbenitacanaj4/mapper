import pytest

from src.exceptions import InvalidYouTubeURLError
from src.models import TranscriptSnippet
from src.transcript import TranscriptService, extract_video_id


@pytest.mark.parametrize(
    ("url", "video_id"),
    [
        ("https://www.youtube.com/watch?v=bxuYDT-BWaI", "bxuYDT-BWaI"),
        ("https://youtu.be/bxuYDT-BWaI?si=abc", "bxuYDT-BWaI"),
        ("https://www.youtube.com/shorts/bxuYDT-BWaI", "bxuYDT-BWaI"),
    ],
)
def test_extract_video_id_supported_urls(url, video_id):
    assert extract_video_id(url) == video_id


def test_extract_video_id_rejects_invalid_url():
    with pytest.raises(InvalidYouTubeURLError):
        extract_video_id("https://example.com/watch?v=bxuYDT-BWaI")


class FakeApi:
    def fetch(self, video_id, languages):
        assert video_id == "bxuYDT-BWaI"
        assert languages == ("en",)
        return [
            {"start": 1.2, "duration": 2.0, "text": "First line"},
            {"start": 4.8, "duration": 2.0, "text": "Second line"},
        ]


def test_fetch_transcript_maps_api_items():
    snippets = TranscriptService(api=FakeApi()).fetch_transcript("bxuYDT-BWaI", "en")

    assert snippets == [
        TranscriptSnippet(start=1.2, duration=2.0, text="First line"),
        TranscriptSnippet(start=4.8, duration=2.0, text="Second line"),
    ]
