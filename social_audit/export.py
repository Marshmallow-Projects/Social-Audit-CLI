"""JSON and PDF export of audit reports."""

from __future__ import annotations

import json
from pathlib import Path

from fpdf import FPDF

from social_audit.models import AuditReport


def export_json(audit_report: AuditReport, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(audit_report.to_dict(), indent=2))
    return path


_PDF_CHAR_REPLACEMENTS = {
    "—": "-",
    "–": "-",
    "‘": "'",
    "’": "'",
    "“": '"',
    "”": '"',
    "…": "...",
}


def _pdf_safe(text: str) -> str:
    """The PDF core fonts are latin-1 only; transliterate or drop anything outside that range."""
    for src, dst in _PDF_CHAR_REPLACEMENTS.items():
        text = text.replace(src, dst)
    return text.encode("latin-1", "ignore").decode("latin-1")


class _ReportPDF(FPDF):
    def header(self) -> None:
        self.set_font("Helvetica", "B", 16)
        self.cell(0, 10, "Social Audit Report", new_x="LMARGIN", new_y="NEXT", align="C")
        self.ln(2)


def export_pdf(audit_report: AuditReport, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)

    pdf = _ReportPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, _pdf_safe(f"Brand: {audit_report.brand}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 12)
    pdf.cell(
        0,
        8,
        _pdf_safe(f"Overall Score: {audit_report.overall_score:.0f}/100   Grade: {audit_report.grade}"),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(4)

    for platform in audit_report.platforms:
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(
            0,
            8,
            _pdf_safe(f"{platform.platform.title()} (@{platform.handle}) - {platform.overall_score:.0f}/100"),
            new_x="LMARGIN",
            new_y="NEXT",
        )

        if not platform.data_available:
            pdf.set_font("Helvetica", "I", 11)
            pdf.multi_cell(0, 6, _pdf_safe(platform.warning or "Data unavailable."))
            pdf.ln(2)
            continue

        for cat in platform.categories:
            pdf.set_font("Helvetica", "B", 11)
            pdf.cell(
                0,
                6,
                _pdf_safe(f"{cat.name}: {cat.score:.0f}/100 (weight {cat.weight:.0f}%)"),
                new_x="LMARGIN",
                new_y="NEXT",
            )
            pdf.set_font("Helvetica", "", 10)
            for rec in cat.recommendations:
                pdf.multi_cell(0, 5, _pdf_safe(f"  - {rec}"))
            pdf.ln(1)
        pdf.ln(3)

    pdf.output(str(path))
    return path
