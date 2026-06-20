"""Command-line entry point for social-audit-cli."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import click
from rich.console import Console

from social_audit import instagram, linkedin
from social_audit.aggregate import build_audit_report
from social_audit.compare import compare_reports
from social_audit.demo_data import build_demo_instagram_profile, build_demo_linkedin_profile
from social_audit.export import export_json, export_pdf
from social_audit.models import AuditReport, PlatformReport, Post
from social_audit.report import render_audit_report, render_comparison
from social_audit.utils import DataUnavailableError

console = Console()


def _load_posts(posts_file: Path | None, key: str) -> list[Post]:
    if not posts_file:
        return []
    data = json.loads(Path(posts_file).read_text())
    entries = data.get(key, [])
    posts = []
    for entry in entries:
        posted_at = entry.get("posted_at")
        posts.append(
            Post(
                url=entry.get("url", ""),
                caption=entry.get("caption", ""),
                likes=entry.get("likes", 0),
                comments=entry.get("comments", 0),
                posted_at=date.fromisoformat(posted_at) if posted_at else None,
            )
        )
    return posts


def _build_platform_reports(
    *,
    brand_label: str,
    instagram_handle: str | None,
    linkedin_slug: str | None,
    demo: bool,
    keywords: list[str],
    posts_file: Path | None,
    followers_override: int | None,
) -> list[PlatformReport]:
    reports: list[PlatformReport] = []

    if instagram_handle:
        try:
            if demo:
                profile = build_demo_instagram_profile(instagram_handle)
            else:
                profile = instagram.fetch_profile(instagram_handle)
            extra_posts = _load_posts(posts_file, "instagram")
            if extra_posts:
                profile.posts = extra_posts
            reports.append(
                instagram.audit(
                    profile,
                    brand_name=brand_label,
                    keywords=keywords or None,
                    other_handle=linkedin_slug,
                )
            )
        except DataUnavailableError as exc:
            console.print(f"[yellow]Warning:[/yellow] {exc} (try --demo)")
            reports.append(
                PlatformReport(
                    platform="instagram",
                    handle=instagram_handle,
                    categories=[],
                    overall_score=0.0,
                    data_available=False,
                    warning=str(exc),
                )
            )

    if linkedin_slug:
        try:
            if demo:
                profile = build_demo_linkedin_profile(linkedin_slug)
            else:
                profile = linkedin.fetch_company_page(linkedin_slug)
            extra_posts = _load_posts(posts_file, "linkedin")
            if extra_posts:
                profile.posts = extra_posts
            if followers_override:
                profile.followers = followers_override
            reports.append(linkedin.audit(profile, keywords=keywords or None))
        except DataUnavailableError as exc:
            console.print(f"[yellow]Warning:[/yellow] {exc} (try --demo)")
            reports.append(
                PlatformReport(
                    platform="linkedin",
                    handle=linkedin_slug,
                    categories=[],
                    overall_score=0.0,
                    data_available=False,
                    warning=str(exc),
                )
            )

    return reports


def _export(audit_report: AuditReport, formats: tuple[str, ...], output_dir: Path) -> None:
    for fmt in formats:
        safe_brand = audit_report.brand.lower().replace(" ", "-")
        if fmt == "json":
            path = export_json(audit_report, output_dir / f"{safe_brand}.json")
        elif fmt == "pdf":
            path = export_pdf(audit_report, output_dir / f"{safe_brand}.pdf")
        else:  # pragma: no cover - guarded by click.Choice
            continue
        console.print(f"[green]Exported[/green] {fmt.upper()} report to {path}")


@click.group()
@click.version_option(package_name="social-audit-cli")
def main() -> None:
    """social-audit-cli: audit a brand's Instagram and LinkedIn public presence."""


@main.command()
@click.option("--instagram", "instagram_handle", help="Instagram username to audit.")
@click.option("--linkedin", "linkedin_slug", help="LinkedIn company page slug to audit.")
@click.option("--brand", "brand_name", help="Display name for the brand (defaults to the handle).")
@click.option("--keyword", "keywords", multiple=True, help="Brand/industry keyword (repeatable).")
@click.option("--demo", is_flag=True, help="Use deterministic sample data instead of live network calls.")
@click.option(
    "--posts-file",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    help='JSON file with {"instagram": [...], "linkedin": [...]} post-level data (likes/comments/dates).',
)
@click.option("--followers", "followers_override", type=int, help="Manual LinkedIn follower count override.")
@click.option(
    "--compare-instagram",
    "compare_instagram_handle",
    help="Instagram username of a second brand to compare side-by-side.",
)
@click.option(
    "--compare-linkedin",
    "compare_linkedin_slug",
    help="LinkedIn company slug of a second brand to compare side-by-side.",
)
@click.option("--compare-brand", "compare_brand_name", help="Display name for the comparison brand.")
@click.option(
    "--export",
    "export_formats",
    type=click.Choice(["json", "pdf"]),
    multiple=True,
    help="Export the report in one or more formats (repeatable).",
)
@click.option(
    "--output",
    "output_dir",
    type=click.Path(file_okay=False, path_type=Path),
    default=Path("./reports"),
    show_default=True,
    help="Directory to write exports to.",
)
def audit(
    instagram_handle: str | None,
    linkedin_slug: str | None,
    brand_name: str | None,
    keywords: tuple[str, ...],
    demo: bool,
    posts_file: Path | None,
    followers_override: int | None,
    compare_instagram_handle: str | None,
    compare_linkedin_slug: str | None,
    compare_brand_name: str | None,
    export_formats: tuple[str, ...],
    output_dir: Path,
) -> None:
    """Audit a brand's Instagram and/or LinkedIn presence and print a scored report."""
    if not instagram_handle and not linkedin_slug:
        raise click.UsageError("Provide at least one of --instagram or --linkedin.")

    brand_label = brand_name or instagram_handle or linkedin_slug
    keyword_list = list(keywords)

    reports = _build_platform_reports(
        brand_label=brand_label,
        instagram_handle=instagram_handle,
        linkedin_slug=linkedin_slug,
        demo=demo,
        keywords=keyword_list,
        posts_file=posts_file,
        followers_override=followers_override,
    )
    audit_report = build_audit_report(brand_label, reports)
    render_audit_report(console, audit_report)

    if export_formats:
        _export(audit_report, export_formats, output_dir)

    if compare_instagram_handle or compare_linkedin_slug:
        compare_label = compare_brand_name or compare_instagram_handle or compare_linkedin_slug
        compare_reports_list = _build_platform_reports(
            brand_label=compare_label,
            instagram_handle=compare_instagram_handle,
            linkedin_slug=compare_linkedin_slug,
            demo=demo,
            keywords=keyword_list,
            posts_file=None,
            followers_override=None,
        )
        compare_audit_report = build_audit_report(compare_label, compare_reports_list)
        console.print()
        comparison = compare_reports(audit_report, compare_audit_report)
        render_comparison(console, comparison)

        if export_formats:
            _export(compare_audit_report, export_formats, output_dir)


if __name__ == "__main__":
    main()
