"""Shared scoring primitives: grading, weighted averages, and frequency curves.

Score curves here encode rough, documented industry heuristics (e.g. "3-7
posts/week is healthy for an Instagram brand account"). They are intentionally
simple and tunable rather than derived from a statistical model.
"""

from __future__ import annotations

from social_audit.models import CategoryScore

GRADE_THRESHOLDS = (
    (90, "A"),
    (80, "B"),
    (70, "C"),
    (60, "D"),
)


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def grade_for(score: float) -> str:
    for threshold, letter in GRADE_THRESHOLDS:
        if score >= threshold:
            return letter
    return "F"


def weighted_overall(categories: list[CategoryScore]) -> float:
    total_weight = sum(c.weight for c in categories)
    if total_weight == 0:
        return 0.0
    return clamp(sum(c.score * c.weight for c in categories) / total_weight)


def combine_platform_scores(scores: list[float]) -> float:
    scores = [s for s in scores if s is not None]
    if not scores:
        return 0.0
    return clamp(sum(scores) / len(scores))


def score_posting_frequency(
    posts_per_week: float,
    ideal_min: float,
    ideal_max: float,
    oversaturation_at: float,
) -> float:
    """Map a posts/week rate to a 0-100 score.

    Below `ideal_min`: scales up from 0.
    Between `ideal_min` and `ideal_max`: full score (100).
    Above `ideal_max` up to `oversaturation_at`: scales down (diminishing
    returns / audience fatigue risk).
    Beyond `oversaturation_at`: floors at 60 (still posting, but likely spammy).
    """
    if posts_per_week <= 0:
        return 0.0
    if posts_per_week < ideal_min:
        return clamp(100 * posts_per_week / ideal_min)
    if posts_per_week <= ideal_max:
        return 100.0
    if posts_per_week <= oversaturation_at:
        span = oversaturation_at - ideal_max
        overshoot = posts_per_week - ideal_max
        return clamp(100 - (overshoot / span) * 40)
    return 60.0
