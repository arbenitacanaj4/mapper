"""High-level application pipeline."""

from __future__ import annotations

from src.ai_processor import GeminiKnowledgeExtractor
from src.models import KnowledgeMap, TranscriptSnippet
from src.transcript import TranscriptService, extract_video_id


def build_knowledge_map(
    url: str,
    language_code: str,
    transcript_service: TranscriptService | None = None,
    extractor: GeminiKnowledgeExtractor | None = None,
) -> tuple[str, list[TranscriptSnippet], KnowledgeMap]:
    """Fetch a transcript and convert it into a structured knowledge map."""

    video_id = extract_video_id(url)
    service = transcript_service or TranscriptService()
    snippets = service.fetch_transcript(video_id, language_code)
    knowledge_map = (extractor or GeminiKnowledgeExtractor()).extract(video_id, snippets)
    return video_id, snippets, knowledge_map
