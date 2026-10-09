import json

from src.ai_processor import GeminiKnowledgeExtractor
from src.pipeline import build_knowledge_map


class FakeTranscriptService:
    def fetch_transcript(self, video_id, language_code):
        assert video_id == "bxuYDT-BWaI"
        assert language_code == "en"
        from src.models import TranscriptSnippet

        return [TranscriptSnippet(start=35, duration=3, text="An API connects systems.")]


class FakeResponse:
    text = json.dumps(
        {
            "video_id": "bxuYDT-BWaI",
            "summary": "API basics",
            "concepts": [
                {
                    "id": "api",
                    "name": "API",
                    "explanation": "A contract between systems.",
                    "timestamps": [{"seconds": 35, "reason": "Concept introduced"}],
                    "importance": 5,
                }
            ],
            "relationships": [],
        }
    )


class FakeModels:
    def generate_content(self, model, contents):
        assert model == "gemini-2.5-flash"
        assert "An API connects systems." in contents
        return FakeResponse()


class FakeClient:
    models = FakeModels()


def test_build_knowledge_map_with_mocked_services():
    extractor = GeminiKnowledgeExtractor(api_key="test", client=FakeClient())

    video_id, snippets, knowledge_map = build_knowledge_map(
        "https://youtu.be/bxuYDT-BWaI",
        "en",
        transcript_service=FakeTranscriptService(),
        extractor=extractor,
    )

    assert video_id == "bxuYDT-BWaI"
    assert snippets[0].text == "An API connects systems."
    assert knowledge_map.concepts[0].id == "api"
