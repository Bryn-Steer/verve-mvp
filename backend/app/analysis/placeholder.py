from typing import Any
from uuid import UUID


def generate_placeholder_analysis(
    *,
    session_id: UUID,
    processing_version: str,
) -> dict[str, Any]:
    """Produce structured placeholder coaching output for pilot sessions."""
    coaching_points = [
        "Keep your eyes on the road for longer stretches — brief glances away can add up.",
        "Ease into stops a little earlier to keep the ride smooth for passengers.",
        "Leave a bit more space in stop-start traffic so you have time to react calmly.",
    ]
    risk_events = [
        {
            "event_type": "distraction",
            "severity": "medium",
            "start_offset_sec": 320.0,
            "end_offset_sec": 324.0,
            "confidence": 0.72,
            "label": "Eyes off road",
        },
        {
            "event_type": "harsh_braking",
            "severity": "low",
            "start_offset_sec": 540.0,
            "end_offset_sec": 542.0,
            "confidence": 0.68,
            "label": "Sharp braking",
        },
    ]
    return {
        "session_id": str(session_id),
        "overall_score": 72,
        "focus_score": 65,
        "smoothness_score": 80,
        "following_distance_score": 74,
        "risk_events": risk_events,
        "observations": [
            "Head orientation away from the road was detected briefly in the middle of the lesson.",
            "One braking moment was slightly sharper than ideal for smooth progress.",
            "Following distance was generally acceptable with room to improve in queues.",
        ],
        "coaching_points": coaching_points,
        "confidence_score": 0.75,
        "processing_version": processing_version,
    }
