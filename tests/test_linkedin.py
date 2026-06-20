from social_audit import linkedin
from social_audit.models import LinkedInProfile


def test_analyze_about_completeness_thin():
    profile = LinkedInProfile(slug="brand", about="", website="")
    result = linkedin.analyze_about_completeness(profile)
    assert result.score == 0.0


def test_analyze_about_completeness_full():
    profile = LinkedInProfile(
        slug="brand",
        about="A" * 250 + " Visit our website to learn more.",
        website="https://example.com",
    )
    result = linkedin.analyze_about_completeness(profile)
    assert result.score > 80


def test_analyze_post_frequency_unavailable():
    profile = LinkedInProfile(slug="brand", posts=[])
    result = linkedin.analyze_post_frequency(profile)
    assert result.score == 0.0
    assert "unavailable" in result.details["reason"]


def test_analyze_post_frequency_healthy(demo_linkedin_profile):
    result = linkedin.analyze_post_frequency(demo_linkedin_profile)
    assert result.score == 100.0


def test_analyze_follower_tier_unavailable():
    profile = LinkedInProfile(slug="brand", followers=0)
    result = linkedin.analyze_follower_tier(profile)
    assert result.score == 0.0


def test_analyze_follower_tier_top():
    profile = LinkedInProfile(slug="brand", followers=60000)
    result = linkedin.analyze_follower_tier(profile)
    assert result.score == 100.0


def test_analyze_cta_present():
    profile = LinkedInProfile(slug="brand", about="Visit our website for more info.")
    result = linkedin.analyze_cta(profile)
    assert result.score == 100.0


def test_analyze_cta_absent():
    profile = LinkedInProfile(slug="brand", about="We are a company.")
    result = linkedin.analyze_cta(profile)
    assert result.score == 0.0


def test_full_audit_returns_platform_report(demo_linkedin_profile):
    report = linkedin.audit(demo_linkedin_profile)
    assert report.platform == "linkedin"
    assert 0 <= report.overall_score <= 100
    assert len(report.categories) == 4
