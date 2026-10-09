"""Export helpers for validated knowledge maps."""

from __future__ import annotations

import json

from src.ai_processor import format_timestamp
from src.models import KnowledgeMap


def youtube_timestamp_url(video_id: str, seconds: int) -> str:
    return f"https://www.youtube.com/watch?v={video_id}&t={seconds}s"


def timestamp_link(video_id: str, seconds: int) -> str:
    label = format_timestamp(seconds)
    return f"[Watch at {label}]({youtube_timestamp_url(video_id, seconds)})"


def knowledge_map_to_markdown(knowledge_map: KnowledgeMap) -> str:
    """Render study notes from validated structured data."""

    lines = [
        f"# YouTube Knowledge Map: {knowledge_map.video_id}",
        "",
    ]
    if knowledge_map.summary:
        lines.extend(["## Summary", knowledge_map.summary, ""])

    lines.append("## Concepts")
    for concept in knowledge_map.concepts:
        links = [
            f"- {timestamp_link(knowledge_map.video_id, moment.seconds)} - {moment.reason}"
            for moment in concept.timestamps
        ]
        lines.extend(
            [
                f"### {concept.name}",
                concept.explanation,
                f"- Importance: {concept.importance}/5",
                "- Key moments:",
                *(links or ["- No timestamp provided"]),
                "",
            ]
        )

    if knowledge_map.relationships:
        concept_names = {concept.id: concept.name for concept in knowledge_map.concepts}
        lines.append("## Relationships")
        for relationship in knowledge_map.relationships:
            source = concept_names.get(relationship.source, relationship.source)
            target = concept_names.get(relationship.target, relationship.target)
            lines.append(f"- **{source}** -> **{target}** ({relationship.relationship_type}): {relationship.explanation}")
        lines.append("")

    return "\n".join(lines).strip() + "\n"


def knowledge_map_to_json(knowledge_map: KnowledgeMap) -> str:
    return json.dumps(knowledge_map.model_dump(), indent=2, ensure_ascii=False)
