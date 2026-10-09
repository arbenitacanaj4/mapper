from src.formatter import knowledge_map_to_markdown, timestamp_link
from src.models import Concept, KnowledgeMap, Relationship


def test_timestamp_link_generation():
    assert (
        timestamp_link("bxuYDT-BWaI", 65)
        == "[Watch at 1:05](https://www.youtube.com/watch?v=bxuYDT-BWaI&t=65s)"
    )


def test_markdown_export_contains_concepts_and_relationships():
    knowledge_map = KnowledgeMap(
        video_id="bxuYDT-BWaI",
        summary="Summary",
        concepts=[
            Concept(id="api", name="API", explanation="Contract.", timestamps=[35], importance=5),
            Concept(id="json", name="JSON", explanation="Format.", timestamps=[70], importance=3),
        ],
        relationships=[
            Relationship(source="api", target="json", relationship_type="related_to", explanation="APIs use JSON.")
        ],
    )

    markdown = knowledge_map_to_markdown(knowledge_map)

    assert "### API" in markdown
    assert "Watch at 0:35" in markdown
    assert "**API** -> **JSON**" in markdown
