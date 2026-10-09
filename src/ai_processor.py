"""Gemini processing, transcript chunking, and concept deduplication."""

from __future__ import annotations

import json
import logging
import os
import re
from collections.abc import Iterable
from typing import Any

from dotenv import load_dotenv
from google import genai
from pydantic import ValidationError

from src.exceptions import (
    AiProcessingError,
    InvalidAiResponseError,
    MissingApiKeyError,
    NetworkError,
    RateLimitError,
)
from src.models import Concept, KnowledgeMap, Relationship, TranscriptSnippet

logger = logging.getLogger(__name__)


def format_timestamp(total_seconds: int) -> str:
    minutes = total_seconds // 60
    seconds = total_seconds % 60
    return f"{minutes}:{seconds:02d}"


def format_transcript(snippets: Iterable[TranscriptSnippet]) -> str:
    """Convert transcript snippets to timestamped text for LLM input."""

    return "\n".join(
        f"[{format_timestamp(snippet.start_seconds)} | {snippet.start_seconds}s] {snippet.text}"
        for snippet in snippets
    )


def chunk_transcript(
    snippets: list[TranscriptSnippet],
    max_chars: int = 12000,
    overlap_snippets: int = 8,
) -> list[list[TranscriptSnippet]]:
    """Split transcript into overlapping chunks that are safe for LLM calls."""

    if not snippets:
        return []

    chunks: list[list[TranscriptSnippet]] = []
    current: list[TranscriptSnippet] = []
    current_chars = 0

    for snippet in snippets:
        rendered = f"[{format_timestamp(snippet.start_seconds)}] {snippet.text}\n"
        if current and current_chars + len(rendered) > max_chars:
            chunks.append(current)
            current = current[-overlap_snippets:] if overlap_snippets else []
            current_chars = sum(len(item.text) + 16 for item in current)

        current.append(snippet)
        current_chars += len(rendered)

    if current:
        chunks.append(current)
    return chunks


class GeminiKnowledgeExtractor:
    """Extract structured knowledge maps using Gemini."""

    def __init__(self, api_key: str | None = None, model: str = "gemini-2.5-flash", client: Any | None = None) -> None:
        load_dotenv()
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY")
        self.model = model
        self.client = client

    def extract(self, video_id: str, snippets: list[TranscriptSnippet]) -> KnowledgeMap:
        """Process transcript chunks and combine them into one validated map."""

        if not self.api_key and self.client is None:
            raise MissingApiKeyError()

        chunks = chunk_transcript(snippets)
        if not chunks:
            return KnowledgeMap(video_id=video_id, concepts=[], relationships=[], summary="")

        maps = [self._extract_chunk(video_id, chunk, index + 1, len(chunks)) for index, chunk in enumerate(chunks)]
        return combine_knowledge_maps(video_id, maps)

    def _extract_chunk(
        self,
        video_id: str,
        snippets: list[TranscriptSnippet],
        chunk_number: int,
        total_chunks: int,
    ) -> KnowledgeMap:
        prompt = build_prompt(video_id, snippets, chunk_number, total_chunks)
        client = self.client or genai.Client(api_key=self.api_key)

        try:
            response = client.models.generate_content(model=self.model, contents=prompt)
            response_text = getattr(response, "text", "")
        except Exception as exc:
            logger.exception("Gemini request failed")
            if _looks_like_rate_limit(exc):
                raise RateLimitError("Gemini is rate-limiting requests. Wait a moment and try again.") from exc
            if _looks_like_network_error(exc):
                raise NetworkError() from exc
            raise AiProcessingError() from exc

        return parse_knowledge_map_response(video_id, response_text)


def build_prompt(video_id: str, snippets: list[TranscriptSnippet], chunk_number: int, total_chunks: int) -> str:
    """Build a strict JSON prompt for Gemini."""

    return f"""
You extract study knowledge from YouTube transcripts.

Return only valid JSON matching this schema:
{{
  "video_id": "{video_id}",
  "summary": "short summary of this transcript chunk",
  "concepts": [
    {{
      "id": "lowercase-kebab-case-id",
      "name": "Concept name",
      "explanation": "Plain English explanation",
      "timestamps": [
        {{
          "seconds": 23,
          "reason": "Concept introduced"
        }}
      ],
      "importance": 1
    }}
  ],
  "relationships": [
    {{
      "source": "source-concept-id",
      "target": "target-concept-id",
      "relationship_type": "supports|contrasts|depends_on|example_of|related_to",
      "explanation": "Why these concepts are related"
    }}
  ]
}}

Rules:
- Extract 5 to 8 important concepts from chunk {chunk_number} of {total_chunks}.
- Return only key moments where each concept is meaningfully discussed, not every mention.
- Use 1 to 5 timestamp moments per concept.
- Choose moments such as concept introduction, core explanation, meaningful revisit, or practical example.
- Do not include multiple timestamps that are only a few seconds apart.
- Use only timestamp seconds that appear in the transcript.
- Concepts must have stable lowercase kebab-case ids.
- Relationships must reference concept ids present in your concepts array.
- No Markdown, no code fences, no comments.

Transcript:
{format_transcript(snippets)}
"""


def parse_knowledge_map_response(video_id: str, response_text: str) -> KnowledgeMap:
    """Parse and validate Gemini JSON."""

    try:
        data = json.loads(_strip_json_fence(response_text))
        data["video_id"] = data.get("video_id") or video_id
        return KnowledgeMap.model_validate(data)
    except (json.JSONDecodeError, ValidationError, TypeError, ValueError) as exc:
        logger.exception("Invalid Gemini response")
        raise InvalidAiResponseError() from exc


def combine_knowledge_maps(video_id: str, maps: list[KnowledgeMap]) -> KnowledgeMap:
    """Deduplicate concepts and relationships from chunk-level maps."""

    concepts_by_key: dict[str, Concept] = {}
    id_by_original_id: dict[str, str] = {}

    for knowledge_map in maps:
        for concept in knowledge_map.concepts:
            key = _concept_key(concept)
            if key in concepts_by_key:
                existing = concepts_by_key[key]
                concepts_by_key[key] = Concept(
                    id=existing.id,
                    name=existing.name,
                    explanation=_prefer_explanation(existing.explanation, concept.explanation),
                    timestamps=existing.timestamps + concept.timestamps,
                    importance=max(existing.importance, concept.importance),
                )
            else:
                concepts_by_key[key] = concept
            id_by_original_id[concept.id] = concepts_by_key[key].id

    relationships: dict[tuple[str, str, str], Relationship] = {}
    for knowledge_map in maps:
        for relationship in knowledge_map.relationships:
            source = id_by_original_id.get(relationship.source)
            target = id_by_original_id.get(relationship.target)
            if not source or not target or source == target:
                continue
            key = (source, target, relationship.relationship_type)
            relationships[key] = relationship.model_copy(update={"source": source, "target": target})

    summaries = [item.summary.strip() for item in maps if item.summary.strip()]
    return KnowledgeMap(
        video_id=video_id,
        concepts=list(concepts_by_key.values()),
        relationships=list(relationships.values()),
        summary=" ".join(summaries),
    )


def _strip_json_fence(text: str) -> str:
    match = re.search(r"```(?:json)?\s*(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    return match.group(1).strip() if match else text.strip()


def _concept_key(concept: Concept) -> str:
    return re.sub(r"[^a-z0-9]+", " ", concept.name.lower()).strip()


def _prefer_explanation(left: str, right: str) -> str:
    return right if len(right) > len(left) else left


def _looks_like_rate_limit(exc: Exception) -> bool:
    text = str(exc).lower()
    return "429" in text or "rate" in text or "quota" in text


def _looks_like_network_error(exc: Exception) -> bool:
    text = str(exc).lower()
    return any(marker in text for marker in ["timeout", "connection", "network", "temporarily unavailable"])
