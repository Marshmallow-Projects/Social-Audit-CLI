from social_audit import instagram
from social_audit.models import InstagramProfile, Post


def test_analyze_bio_full_score():
    profile = InstagramProfile(
        username="brand",
        bio="We help founders grow. Shop now via the link below 👇",
        external_url="https://example.com",
    )
    result = instagram.analyze_bio(profile)
    assert result.score > 80
    assert result.details["has_cta"] is True
    assert result.details["has_link"] is True


def test_analyze_bio_empty():
    profile = InstagramProfile(username="brand", bio="", external_url="")
    result = instagram.analyze_bio(profile)
    assert result.score == 0
    assert "call-to-action" in " ".join(result.recommendations)


def test_analyze_post_frequency_healthy(demo_instagram_profile):
    result = instagram.analyze_post_frequency(demo_instagram_profile)
    assert result.score == 100.0


def test_analyze_post_frequency_no_posts():
    profile = InstagramProfile(username="brand")
    result = instagram.analyze_post_frequency(profile)
    assert result.score == 0.0


def test_analyze_engagement_no_data():
    profile = InstagramProfile(username="brand", followers=0)
    result = instagram.analyze_engagement(profile)
    assert result.score == 0.0
    assert "could not be estimated" in result.recommendations[0]


def test_analyze_engagement_healthy():
    posts = [Post(url="x", likes=600, comments=40) for _ in range(5)]
    profile = InstagramProfile(username="brand", followers=10000, posts=posts)
    result = instagram.analyze_engagement(profile)
    assert result.score == 100.0
    assert result.details["estimated_engagement_rate_pct"] == 6.4


def test_analyze_hashtags_overuse():
    caption = " ".join(f"#tag{i}" for i in range(20))
    posts = [Post(url="x", caption=caption)]
    profile = InstagramProfile(username="brand", posts=posts)
    result = instagram.analyze_hashtags(profile)
    assert result.details["avg_hashtags_per_post"] == 20.0
    assert result.score < 60


def test_analyze_handle_consistency_match():
    profile = InstagramProfile(username="acmeinc")
    result = instagram.analyze_handle_consistency(profile, brand_name="Acme Inc")
    assert result.score > 70


def test_full_audit_returns_platform_report(demo_instagram_profile):
    report = instagram.audit(demo_instagram_profile, brand_name="Demo Brand")
    assert report.platform == "instagram"
    assert 0 <= report.overall_score <= 100
    assert len(report.categories) == 5
