"""LinkedIn public company-page fetching and scoring.

Data access reality check: LinkedIn shows a login wall for nearly all
content to unauthenticated requests. What typically *does* survive in the
raw HTML of a public company page without logging in are the Open Graph
meta tags (``og:title``, ``og:description``) used for link-preview cards
elsewhere on the web — that's what we parse here. Follower count and post
history are normally behind the login wall, so when they can't be found we
report the category as unavailable rather than guessing.

This module makes no attempt to defeat LinkedIn's bot detection (no
headless-browser stealth, no proxy rotation, no CAPTCHA solving) — if
LinkedIn blocks the request, we surface that clearly via
``DataUnavailableError`` and the CLI suggests ``--demo`` mode.
"""

from __future__ import annotations

from datetime import date, timedelta

from bs4 import BeautifulSoup

from social_audit.models import CategoryScore, LinkedInProfile, PlatformReport
from social_audit.scoring import score_posting_frequency, weighted_overall
from social_audit.utils import DataUnavailableError, contains_cta, get_http_client

LINKEDIN_COMPANY_URL = "https://www.linkedin.com/company/{slug}/about/"

WEIGHTS = {
    "about_completeness": 30,
    "post_frequency": 20,
    "follower_tier": 20,
    "cta_present": 30,
}

FOLLOWER_TIERS = (
    (50_000, 100.0),
    (10_000, 85.0),
    (2_000, 70.0),
    (500, 50.0),
)


def fetch_company_page(slug: str) -> LinkedInProfile:
    url = LINKEDIN_COMPANY_URL.format(slug=slug)
    try:
        with get_http_client() as client:
            resp = client.get(url)
            resp.raise_for_status()
            html = resp.text
    except Exception as exc:  # noqa: BLE001
        raise DataUnavailableError(f"Could not fetch LinkedIn company page '{slug}': {exc}") from exc

    soup = BeautifulSoup(html, "html.parser")

    def meta(prop: str) -> str:
        tag = soup.find("meta", attrs={"property": prop}) or soup.find("meta", attrs={"name": prop})
        return tag["content"].strip() if tag and tag.get("content") else ""

    name = meta("og:title")
    about = meta("og:description")

    if not name and not about:
        raise DataUnavailableError(
            f"LinkedIn returned no public data for '{slug}' (likely behind the login wall)."
        )

    return LinkedInProfile(slug=slug, name=name, about=about, website="", followers=0, posts=[])


def analyze_about_completeness(profile: LinkedInProfile, keywords: list[str] | None = None) -> CategoryScore:
    about = profile.about or ""
    length = len(about)

    if length == 0:
        length_score = 0.0
    elif length < 50:
        length_score = 20 + (length / 50) * 30
    elif length < 200:
        length_score = 50 + (length - 50) / 150 * 40
    else:
        length_score = 100.0

    website_score = 100.0 if profile.website else 0.0

    if keywords:
        keyword_score = 100.0 if any(k.lower() in about.lower() for k in keywords) else 40.0
    else:
        keyword_score = 70.0 if about else 0.0

    score = length_score * 0.5 + website_score * 0.3 + keyword_score * 0.2

    recommendations = []
    if length_score < 100:
        recommendations.append(
            "Flesh out the About section (aim for 200+ characters) covering what you do, who you serve, "
            "and why it matters — thin About sections read as inactive or unprofessional."
        )
    if website_score == 0:
        recommendations.append("Add a website link to your company page — it's free, high-intent traffic.")

    return CategoryScore(
        name="About Completeness",
        score=score,
        weight=WEIGHTS["about_completeness"],
        details={"length": length, "has_website": profile.website != ""},
        recommendations=recommendations,
    )


def analyze_post_frequency(profile: LinkedInProfile) -> CategoryScore:
    if not profile.posts:
        return CategoryScore(
            name="Post Frequency",
            score=0.0,
            weight=WEIGHTS["post_frequency"],
            details={"reason": "post history unavailable without authentication"},
            recommendations=[
                "Post history isn't exposed on the public About page — supply it via --posts-file "
                "if you have authorized access, or check manually in LinkedIn analytics."
            ],
        )

    cutoff = date.today() - timedelta(days=30)
    recent = [p for p in profile.posts if p.posted_at and p.posted_at >= cutoff]
    posts_per_week = len(recent) / (30 / 7)
    score = score_posting_frequency(posts_per_week, ideal_min=1, ideal_max=3, oversaturation_at=7)

    recommendations = []
    if posts_per_week < 1:
        recommendations.append("Post at least weekly — LinkedIn company pages with gaps over 2 weeks lose reach.")

    return CategoryScore(
        name="Post Frequency",
        score=score,
        weight=WEIGHTS["post_frequency"],
        details={"posts_last_30_days": len(recent), "posts_per_week": round(posts_per_week, 2)},
        recommendations=recommendations,
    )


def analyze_follower_tier(profile: LinkedInProfile) -> CategoryScore:
    if not profile.followers:
        return CategoryScore(
            name="Follower Tier",
            score=0.0,
            weight=WEIGHTS["follower_tier"],
            details={"reason": "follower count unavailable without authentication"},
            recommendations=[
                "Follower count isn't exposed on the public About page without logging in — "
                "supply it via --followers if you have it from LinkedIn analytics."
            ],
        )

    score = 30.0
    for threshold, tier_score in FOLLOWER_TIERS:
        if profile.followers >= threshold:
            score = tier_score
            break

    recommendations = []
    if score < 70:
        recommendations.append(
            "Follower count is below the benchmark for an established B2B presence — "
            "invest in employee advocacy and targeted content to grow the page."
        )

    return CategoryScore(
        name="Follower Tier",
        score=score,
        weight=WEIGHTS["follower_tier"],
        details={"followers": profile.followers},
        recommendations=recommendations,
    )


def analyze_cta(profile: LinkedInProfile) -> CategoryScore:
    has_cta = contains_cta(profile.about or "")
    score = 100.0 if has_cta else 0.0

    recommendations = []
    if not has_cta:
        recommendations.append(
            "Add a clear call-to-action to your About section (e.g. 'Visit our website', 'Contact us') "
            "— company pages with no CTA convert visitors at a much lower rate."
        )

    return CategoryScore(
        name="CTA Present",
        score=score,
        weight=WEIGHTS["cta_present"],
        details={"has_cta": has_cta},
        recommendations=recommendations,
    )


def audit(profile: LinkedInProfile, keywords: list[str] | None = None) -> PlatformReport:
    categories = [
        analyze_about_completeness(profile, keywords=keywords),
        analyze_post_frequency(profile),
        analyze_follower_tier(profile),
        analyze_cta(profile),
    ]
    return PlatformReport(
        platform="linkedin",
        handle=profile.slug,
        categories=categories,
        overall_score=weighted_overall(categories),
    )
