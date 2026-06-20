"""Rich terminal rendering for audit reports and comparisons."""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from social_audit.compare import Comparison
from social_audit.models import AuditReport, PlatformReport


def _score_color(score: float) -> str:
    if score >= 80:
        return "green"
    if score >= 60:
        return "yellow"
    return "red"


def _score_text(score: float) -> Text:
    return Text(f"{score:.0f}", style=f"bold {_score_color(score)}")


def render_platform_report(console: Console, report: PlatformReport) -> None:
    title = f"{report.platform.title()} — @{report.handle}"

    if not report.data_available:
        console.print(
            Panel(
                Text(report.warning or "Data unavailable.", style="yellow"),
                title=title,
                border_style="yellow",
            )
        )
        return

    table = Table(title=title, expand=True, show_lines=False)
    table.add_column("Category", style="bold")
    table.add_column("Score", justify="right")
    table.add_column("Weight", justify="right")
    table.add_column("Recommendations")

    for cat in report.categories:
        recs = "\n".join(f"• {r}" for r in cat.recommendations) if cat.recommendations else "—"
        table.add_row(cat.name, _score_text(cat.score), f"{cat.weight:.0f}%", recs)

    console.print(table)
    overall_color = _score_color(report.overall_score)
    console.print(
        Panel(
            Text(f"{report.overall_score:.0f} / 100", style=f"bold {overall_color}", justify="center"),
            title=f"{report.platform.title()} Overall Score",
            border_style=overall_color,
        )
    )


def render_audit_report(console: Console, audit_report: AuditReport) -> None:
    console.rule(f"[bold]Social Audit Report — {audit_report.brand}[/bold]")
    for platform_report in audit_report.platforms:
        render_platform_report(console, platform_report)
        console.print()

    grade_color = _score_color(audit_report.overall_score)
    console.print(
        Panel(
            Text(
                f"Overall Brand Score: {audit_report.overall_score:.0f}/100   "
                f"Grade: {audit_report.grade}",
                style=f"bold {grade_color}",
                justify="center",
            ),
            border_style=grade_color,
        )
    )


def render_comparison(console: Console, comparison: Comparison) -> None:
    console.rule(f"[bold]Comparison — {comparison.brand_a} vs {comparison.brand_b}[/bold]")

    for platform_cmp in comparison.platforms:
        table = Table(title=platform_cmp.platform.title(), expand=True)
        table.add_column("Category", style="bold")
        table.add_column(comparison.brand_a, justify="right")
        table.add_column(comparison.brand_b, justify="right")
        table.add_column("Lead")

        for cat in platform_cmp.categories:
            lead = (
                comparison.brand_a
                if cat.winner == "a"
                else comparison.brand_b
                if cat.winner == "b"
                else "tie"
            )
            table.add_row(cat.name, _score_text(cat.score_a), _score_text(cat.score_b), lead)

        table.add_row(
            "[bold]Overall[/bold]",
            _score_text(platform_cmp.overall_a),
            _score_text(platform_cmp.overall_b),
            "",
        )
        console.print(table)
        console.print()

    overall_color_a = _score_color(comparison.overall_a)
    overall_color_b = _score_color(comparison.overall_b)
    console.print(
        Panel(
            Text.assemble(
                (f"{comparison.brand_a}: {comparison.overall_a:.0f} ({comparison.grade_a})  ", f"bold {overall_color_a}"),
                ("vs  ", "dim"),
                (f"{comparison.brand_b}: {comparison.overall_b:.0f} ({comparison.grade_b})", f"bold {overall_color_b}"),
                justify="center",
            ),
            title="Overall Brand Score",
        )
    )
