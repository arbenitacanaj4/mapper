from src.models import Concept
from src.timestamps import RawTimestampMoment, cluster_timestamp_moments


def test_clusters_nearby_timestamps_to_earliest_representative():
    moments = [
        RawTimestampMoment(3, "Concept introduced"),
        RawTimestampMoment(9, "Repeated mention"),
        RawTimestampMoment(11, "Repeated mention"),
        RawTimestampMoment(19, "Repeated mention"),
        RawTimestampMoment(23, "Repeated mention"),
    ]

    clustered = cluster_timestamp_moments(moments, cluster_seconds=30)

    assert clustered == [RawTimestampMoment(3, "Concept introduced")]


def test_preserves_timestamps_that_are_meaningfully_far_apart():
    moments = [
        RawTimestampMoment(23, "Concept introduced"),
        RawTimestampMoment(145, "Core mechanism explained"),
        RawTimestampMoment(313, "Example discussed"),
    ]

    clustered = cluster_timestamp_moments(moments, cluster_seconds=30)

    assert [moment.seconds for moment in clustered] == [23, 145, 313]


def test_limits_timestamps_per_concept_to_five():
    concept = Concept(
        id="architecture",
        name="Architecture",
        explanation="How the system is structured.",
        timestamps=[
            {"seconds": 10, "reason": "Introduced"},
            {"seconds": 50, "reason": "Explained"},
            {"seconds": 90, "reason": "Revisited"},
            {"seconds": 130, "reason": "Example"},
            {"seconds": 170, "reason": "Tradeoff"},
            {"seconds": 210, "reason": "Summary"},
        ],
        importance=5,
    )

    assert [moment.seconds for moment in concept.timestamps] == [10, 50, 90, 130, 170]
