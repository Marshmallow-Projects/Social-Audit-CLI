"""Side-by-side comparison between two brand AuditReports."""

from __future__ import annotations

from dataclasses import dataclass

from social_audit.models import AuditReport


@dataclass
class CategoryComparison:
    name: str
    score_a: float
    score_b: float

    @property
    def winner(self) -> str:
        if abs(self.score_a - self.score_b) < 1e-6:
            return "tie"
        return "a" if self.score_a > self.score_b else "b"


@dataclass
class PlatformComparison:
    platform: str
    categories: list[CategoryComparison]
    overall_a: float
    overall_b: float


@dataclass
class Comparison:
    brand_a: str
    brand_b: str
    overall_a: float
    overall_b: float
    grade_a: str
    grade_b: str
    platforms: list[PlatformComparison]


def compare_reports(report_a: AuditReport, report_b: AuditReport) -> Comparison:
    platforms_b_by_name = {p.platform: p for p in report_b.platforms}
    platform_comparisons = []

    for platform_a in report_a.platforms:
        platform_b = platforms_b_by_name.get(platform_a.platform)
        if platform_b is None:
            continue
        categories_b_by_name = {c.name: c for c in platform_b.categories}
        category_comparisons = [
            CategoryComparison(
                name=cat_a.name,
                score_a=cat_a.score,
                score_b=categories_b_by_name[cat_a.name].score,
            )
            for cat_a in platform_a.categories
            if cat_a.name in categories_b_by_name
        ]
        platform_comparisons.append(
            PlatformComparison(
                platform=platform_a.platform,
                categories=category_comparisons,
                overall_a=platform_a.overall_score,
                overall_b=platform_b.overall_score,
            )
        )

    return Comparison(
        brand_a=report_a.brand,
        brand_b=report_b.brand,
        overall_a=report_a.overall_score,
        overall_b=report_b.overall_score,
        grade_a=report_a.grade,
        grade_b=report_b.grade,
        platforms=platform_comparisons,
    )
