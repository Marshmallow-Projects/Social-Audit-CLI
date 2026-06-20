"""Combine per-platform reports into a single brand-level AuditReport."""

from __future__ import annotations

from social_audit.models import AuditReport, PlatformReport
from social_audit.scoring import combine_platform_scores, grade_for


def build_audit_report(brand: str, platforms: list[PlatformReport]) -> AuditReport:
    overall = combine_platform_scores([p.overall_score for p in platforms if p.data_available])
    return AuditReport(
        brand=brand,
        platforms=platforms,
        overall_score=overall,
        grade=grade_for(overall),
    )
