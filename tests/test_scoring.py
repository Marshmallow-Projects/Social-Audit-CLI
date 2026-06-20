from social_audit.models import CategoryScore
from social_audit.scoring import (
    clamp,
    combine_platform_scores,
    grade_for,
    score_posting_frequency,
    weighted_overall,
)


def test_clamp_bounds():
    assert clamp(150) == 100
    assert clamp(-10) == 0
    assert clamp(50) == 50


def test_grade_for_thresholds():
    assert grade_for(95) == "A"
    assert grade_for(90) == "A"
    assert grade_for(85) == "B"
    assert grade_for(75) == "C"
    assert grade_for(65) == "D"
    assert grade_for(40) == "F"


def test_weighted_overall():
    categories = [
        CategoryScore(name="a", score=100, weight=50),
        CategoryScore(name="b", score=0, weight=50),
    ]
    assert weighted_overall(categories) == 50.0


def test_weighted_overall_empty_weight():
    categories = [CategoryScore(name="a", score=100, weight=0)]
    assert weighted_overall(categories) == 0.0


def test_combine_platform_scores():
    assert combine_platform_scores([80, 60]) == 70.0
    assert combine_platform_scores([]) == 0.0


def test_score_posting_frequency_ideal_range():
    assert score_posting_frequency(5, ideal_min=3, ideal_max=7, oversaturation_at=14) == 100.0


def test_score_posting_frequency_below_ideal():
    score = score_posting_frequency(1, ideal_min=3, ideal_max=7, oversaturation_at=14)
    assert 0 < score < 100


def test_score_posting_frequency_zero():
    assert score_posting_frequency(0, ideal_min=3, ideal_max=7, oversaturation_at=14) == 0.0


def test_score_posting_frequency_oversaturated():
    score = score_posting_frequency(20, ideal_min=3, ideal_max=7, oversaturation_at=14)
    assert score == 60.0
