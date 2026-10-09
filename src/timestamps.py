"""Timestamp cleanup helpers for concept key moments."""

from __future__ import annotations

from dataclasses import dataclass

DEFAULT_TIMESTAMP_CLUSTER_SECONDS = 30
DEFAULT_MAX_TIMESTAMPS_PER_CONCEPT = 5
DEFAULT_TIMESTAMP_REASON = "Concept discussed"


@dataclass(frozen=True)
class RawTimestampMoment:
    seconds: int
    reason: str = DEFAULT_TIMESTAMP_REASON


def cluster_timestamp_moments(
    moments: list[RawTimestampMoment],
    cluster_seconds: int = DEFAULT_TIMESTAMP_CLUSTER_SECONDS,
    limit: int = DEFAULT_MAX_TIMESTAMPS_PER_CONCEPT,
) -> list[RawTimestampMoment]:
    """Collapse nearby timestamp moments and keep the earliest representative."""

    sorted_moments = sorted(
        (moment for moment in moments if moment.seconds >= 0),
        key=lambda moment: moment.seconds,
    )
    if not sorted_moments:
        return []

    clustered: list[RawTimestampMoment] = []
    cluster_representative = sorted_moments[0]
    cluster_start = cluster_representative.seconds

    for moment in sorted_moments[1:]:
        if moment.seconds - cluster_start <= cluster_seconds:
            continue

        clustered.append(cluster_representative)
        cluster_representative = moment
        cluster_start = moment.seconds

    clustered.append(cluster_representative)
    return clustered[:limit]
