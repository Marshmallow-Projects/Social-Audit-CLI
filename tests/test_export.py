import json
from pathlib import Path

from social_audit import instagram
from social_audit.aggregate import build_audit_report
from social_audit.export import export_json, export_pdf


def test_export_json(tmp_path: Path, demo_instagram_profile):
    report = instagram.audit(demo_instagram_profile, brand_name="Demo Brand")
    audit_report = build_audit_report("Demo Brand", [report])

    out_path = export_json(audit_report, tmp_path / "demo.json")
    assert out_path.exists()

    data = json.loads(out_path.read_text())
    assert data["brand"] == "Demo Brand"
    assert data["grade"] in {"A", "B", "C", "D", "F"}
    assert data["platforms"][0]["platform"] == "instagram"


def test_export_pdf(tmp_path: Path, demo_instagram_profile):
    report = instagram.audit(demo_instagram_profile, brand_name="Demo Brand")
    audit_report = build_audit_report("Demo Brand", [report])

    out_path = export_pdf(audit_report, tmp_path / "demo.pdf")
    assert out_path.exists()
    assert out_path.stat().st_size > 0
