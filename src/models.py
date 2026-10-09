"""Validated data models for transcript and knowledge-map data."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator

from src.timestamps import (
    DEFAULT_TIMESTAMP_REASON,
    RawTimestampMoment,
    cluster_timestamp_moments,
)


class TranscriptSnippet(BaseModel):
    """One timestamped transcript line."""

    start: float = Field(ge=0)
    duration: float = Field(default=0, ge=0)
    text: str = Field(min_length=1)

    @property
    def start_seconds(self) -> int:
        return int(self.start)


class TranscriptLanguage(BaseModel):
    """A selectable transcript language."""

    code: str = Field(min_length=1)
    name: str = Field(min_length=1)
    is_generated: bool = False


class TimestampMoment(BaseModel):
    """A representative moment where a concept is meaningfully discussed."""

    seconds: int = Field(ge=0)
    reason: str = Field(default=DEFAULT_TIMESTAMP_REASON, min_length=1)


class Concept(BaseModel):
    """A concept extracted from the video transcript."""

    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    explanation: str = Field(min_length=1)
    timestamps: list[TimestampMoment] = Field(default_factory=list)
    importance: int = Field(default=3, ge=1, le=5)

    @field_validator("id")
    @classmethod
    def normalize_id(cls, value: str) -> str:
        return value.strip().lower().replace(" ", "-")

    @field_validator("timestamps", mode="before")
    @classmethod
    def normalize_timestamp_input(cls, value: Any) -> list[dict[str, Any]]:
        if value is None:
            return []

        normalized = []
        for item in value:
            if isinstance(item, int):
                normalized.append({"seconds": item, "reason": DEFAULT_TIMESTAMP_REASON})
            elif isinstance(item, dict):
                seconds = item.get("seconds", item.get("timestamp", item.get("time")))
                normalized.append(
                    {
                        "seconds": seconds,
                        "reason": item.get("reason") or DEFAULT_TIMESTAMP_REASON,
                    }
                )
            else:
                normalized.append(item)
        return normalized

    @field_validator("timestamps")
    @classmethod
    def cluster_and_limit_timestamps(cls, value: list[TimestampMoment]) -> list[TimestampMoment]:
        raw_moments = [RawTimestampMoment(moment.seconds, moment.reason) for moment in value]
        clustered = cluster_timestamp_moments(raw_moments)
        return [TimestampMoment(seconds=moment.seconds, reason=moment.reason) for moment in clustered]


class Relationship(BaseModel):
    """A directed relationship between two concepts."""

    source: str = Field(min_length=1)
    target: str = Field(min_length=1)
    relationship_type: str = Field(min_length=1)
    explanation: str = Field(min_length=1)

    @model_validator(mode="after")
    def prevent_self_reference(self) -> Relationship:
        if self.source == self.target:
            raise ValueError("Relationship source and target must differ")
        return self


class KnowledgeMap(BaseModel):
    """The complete structured result produced by the application."""

    video_id: str = Field(min_length=1)
    concepts: list[Concept] = Field(default_factory=list)
    relationships: list[Relationship] = Field(default_factory=list)
    summary: str = Field(default="")

    @field_validator("concepts")
    @classmethod
    def require_unique_concept_ids(cls, value: list[Concept]) -> list[Concept]:
        ids = [concept.id for concept in value]
        if len(ids) != len(set(ids)):
            raise ValueError("Concept ids must be unique")
        return value

    @model_validator(mode="after")
    def require_relationship_targets(self) -> KnowledgeMap:
        concept_ids = {concept.id for concept in self.concepts}
        for relationship in self.relationships:
            if relationship.source not in concept_ids or relationship.target not in concept_ids:
                raise ValueError("Relationships must reference existing concept ids")
        return self
