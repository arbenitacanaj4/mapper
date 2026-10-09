import json

import pytest

from src.ai_processor import (
    combine_knowledge_maps,
    format_transcript,
    parse_knowledge_map_response,
)
from src.exceptions import InvalidAiResponseError
from src.models import Concept, KnowledgeMap, Relationship, TranscriptSnippet


def test_format_transcript_preserves_timestamps():
    transcript = [
        TranscriptSnippet(start=65, duration=2, text="APIs connect systems."),
        TranscriptSnippet(start=70, duration=3, text="JSON is common."),
    ]

    assert format_transcript(transcript) == "[1:05 | 65s] APIs connect systems.\n[1:10 | 70s] JSON is common."


def test_parse_knowledge_map_response_validates_json():
    data = {
        "video_id": "bxuYDT-BWaI",
        "summary": "API overview",
        "concepts": [
            {
                "id": "api",
                "name": "API",
                "explanation": "A contract between systems.",
                "timestamps": [35],
                "importance": 5,
            }
        ],
        "relationships": [],
    }

    result = parse_knowledge_map_response("bxuYDT-BWaI", json.dumps(data))

    assert result.concepts[0].name == "API"


def test_parse_knowledge_map_response_rejects_invalid_json():
    with pytest.raises(InvalidAiResponseError):
        parse_knowledge_map_response("bxuYDT-BWaI", "not json")


def test_combine_knowledge_maps_deduplicates_concepts():
    first = KnowledgeMap(
        video_id="v1234567890",
        summary="First",
        concepts=[
            Concept(id="api", name="API", explanation="Short.", timestamps=[10], importance=3),
        ],
        relationships=[],
    )
    second = KnowledgeMap(
        video_id="v1234567890",
        summary="Second",
        concepts=[
            Concept(id="apis", name="API", explanation="Longer explanation.", timestamps=[60], importance=5),
            Concept(id="json", name="JSON", explanation="Data format.", timestamps=[30], importance=4),
        ],
        relationships=[
            Relationship(
                source="apis",
                target="json",
                relationship_type="related_to",
                explanation="APIs often return JSON.",
            )
        ],
    )

    result = combine_knowledge_maps("v1234567890", [first, second])

    assert len(result.concepts) == 2
    assert [moment.seconds for moment in result.concepts[0].timestamps] == [10, 60]
    assert result.concepts[0].importance == 5
    assert result.relationships[0].source == "api"
