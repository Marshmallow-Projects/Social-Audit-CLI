"""Deterministic sample data for --demo mode, tests, and README screenshots.

Live scraping of Instagram/LinkedIn is fragile and ToS-sensitive (see the
module docstrings in instagram.py / linkedin.py). --demo guarantees the CLI
always has something realistic to render, without making any network calls.
"""

from __future__ import annotations

from datetime import date, timedelta

from social_audit.models import InstagramProfile, LinkedInProfile, Post


def _ig_posts(today: date, *, count: int, likes_base: int, comments_base: int) -> list[Post]:
    posts = []
    for i in range(count):
        posts.append(
            Post(
                url=f"https://www.instagram.com/p/demo{i:03d}/",
                caption=(
                    "Behind the scenes of our latest drop ✨ link in bio to shop now! "
                    "#smallbusiness #founderlife #brandstrategy"
                ),
                likes=likes_base + (i * 7) % 40,
                comments=comments_base + (i * 3) % 12,
                posted_at=today - timedelta(days=i * 2),
            )
        )
    return posts


def build_demo_instagram_profile(username: str) -> InstagramProfile:
    today = date.today()
    return InstagramProfile(
        username=username,
        full_name=username.replace("_", " ").title(),
        bio=(
            "Helping ambitious founders grow their brand online \U0001F680\n"
            "New drops every Friday ↓ Shop now"
        ),
        external_url="https://example.com/shop",
        followers=18400,
        posts=_ig_posts(today, count=14, likes_base=210, comments_base=14),
    )


def build_demo_linkedin_profile(slug: str) -> LinkedInProfile:
    today = date.today()
    posts = [
        Post(
            url=f"https://www.linkedin.com/company/{slug}/posts/demo{i}",
            caption="Excited to share our latest case study — visit our website to read more.",
            likes=45 + i * 3,
            comments=4 + i,
            posted_at=today - timedelta(days=i * 5),
        )
        for i in range(5)
    ]
    return LinkedInProfile(
        slug=slug,
        name=slug.replace("-", " ").title(),
        about=(
            "We help growing brands turn social presence into pipeline. Our team partners with "
            "founders and marketing leaders to build content systems that convert. "
            "Visit our website to see case studies and book a call with our team."
        ),
        website="https://example.com",
        followers=6200,
        posts=posts,
    )
