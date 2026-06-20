from social_audit import instagram
from social_audit.aggregate import build_audit_report
from social_audit.compare import compare_reports
from social_audit.demo_data import build_demo_instagram_profile


def test_compare_reports():
    profile_a = build_demo_instagram_profile("brand_a")
    profile_b = build_demo_instagram_profile("brand_b")
    profile_b.bio = ""  # make brand_b clearly worse on bio quality

    report_a = build_audit_report("Brand A", [instagram.audit(profile_a, brand_name="Brand A")])
    report_b = build_audit_report("Brand B", [instagram.audit(profile_b, brand_name="Brand B")])

    comparison = compare_reports(report_a, report_b)

    assert comparison.brand_a == "Brand A"
    assert comparison.brand_b == "Brand B"
    assert len(comparison.platforms) == 1

    bio_comparison = next(c for c in comparison.platforms[0].categories if c.name == "Bio Quality")
    assert bio_comparison.winner == "a"
