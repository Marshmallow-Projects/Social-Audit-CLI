"""Instagram public-presence fetching and scoring.

Data access reality check (read this before trusting live mode):

* Instagram's oEmbed endpoint (``https://api.instagram.com/oembed``) only
  ever returns embed HTML/author/thumbnail for a *single public post URL* —
  it has never exposed bio, follower counts, or like/comment counts, and as
  of the Meta Graph API changes it increasingly requires an app access
  token even for that. We call it best-effort for caption/thumbnail data and
  degrade gracefully if it 401s.
* Bio, follower count, and external link come from Instagram's public
  ``web_profile_info`` endpoint, the same unauthenticated JSON endpoint
  instagram.com's own web client calls to render a profile page. This is
  the technique used by long-standing open-source tools such as
  Instaloader. It is not authenticated and does not bypass any login wall,
  but Instagram may still rate-limit or block the request — when that
  happens we raise ``DataUnavailableError`` and the CLI falls back to a
  warning instead of crashing.
* Like/comment counts per post are not available from any unauthenticated
  endpoint anymore. Pass them in explicitly (e.g. from an export you already
  have authorized access to) if you want a real engagement-rate score;
  otherwise that category is reported as unavailable.

For a guaranteed-working showcase, use ``--demo``.
"""

from __future__ import annotations

from datetime import date, timedelta

from social_audit.models import CategoryScore, InstagramProfile, PlatformReport, Post
from social_audit.scoring import score_posting_frequency, weighted_overall
from social_audit.utils import (
    DataUnavailableError,
    contains_cta,
    contains_url,
    get_http_client,
    similarity,
)

IG_WEB_PROFILE_URL = "https://www.instagram.com/api/v1/users/web_profile_info/"
IG_OEMBED_URL = "https://api.instagram.com/oembed/"
# Public app ID used by instagram.com's own web client to query
# web_profile_info; not a secret, not tied to any account.
IG_APP_ID = "936619743392459"

WEIGHTS = {
    "bio_quality": 25,
    "post_frequency": 20,
    "engagement_rate": 30,
    "hashtag_analysis": 15,
    "handle_consistency": 10,
}


def fetch_profile(username: str) -> InstagramProfile:
    """Best-effort fetch of public profile data. Raises DataUnavailableError on failure."""
    try:
        with get_http_client() as client:
            resp = client.get(
                IG_WEB_PROFILE_URL,
                params={"username": username},
                headers={"X-IG-App-ID": IG_APP_ID},
            )
            resp.raise_for_status()
            payload = resp.json()
    except Exception as exc:  # noqa: BLE001 - network/parsing errors all collapse to one signal
        raise DataUnavailableError(
            f"Could not fetch Instagram profile for @{username}: {exc}"
        ) from exc

    user = (payload or {}).get("data", {}).get("user")
    if not user:
        raise DataUnavailableError(f"Instagram returned no profile data for @{username}")

    posts = []
    edges = user.get("edge_owner_to_timeline_media", {}).get("edges", [])
    for edge in edges:
        node = edge.get("node", {})
        caption_edges = node.get("edge_media_to_caption", {}).get("edges", [])
        caption = caption_edges[0]["node"]["text"] if caption_edges else ""
        timestamp = node.get("taken_at_timestamp")
        posts.append(
            Post(
                url=f"https://www.instagram.com/p/{node.get('shortcode', '')}/",
                caption=caption,
                likes=node.get("edge_liked_by", {}).get("count", 0),
                comments=node.get("edge_media_to_comment", {}).get("count", 0),
                posted_at=date.fromtimestamp(timestamp) if timestamp else None,
            )
        )

    return InstagramProfile(
        username=username,
        full_name=user.get("full_name", ""),
        bio=user.get("biography", ""),
        external_url=user.get("external_url") or "",
        followers=user.get("edge_followed_by", {}).get("count", 0),
        posts=posts,
    )


def fetch_oembed(post_url: str) -> dict:
    """Best-effort fetch of oEmbed metadata for a single public post URL."""
    try:
        with get_http_client() as client:
            resp = client.get(IG_OEMBED_URL, params={"url": post_url, "omitscript": "true"})
            resp.raise_for_status()
            return resp.json()
    except Exception as exc:  # noqa: BLE001
        raise DataUnavailableError(f"oEmbed lookup failed for {post_url}: {exc}") from exc


def analyze_bio(profile: InstagramProfile, keywords: list[str] | None = None) -> CategoryScore:
    bio = profile.bio or ""
    length = len(bio)

    if length == 0:
        length_score = 0.0
    elif length < 40:
        length_score = 40 + (length / 40) * 30
    elif length <= 150:
        length_score = 100.0
    else:
        length_score = 70.0

    if keywords:
        keyword_score = 100.0 if any(k.lower() in bio.lower() for k in keywords) else 30.0
    else:
        keyword_score = 70.0 if bio else 0.0

    cta_score = 100.0 if contains_cta(bio) else 0.0
    link_score = 100.0 if (profile.external_url and contains_url(profile.external_url)) else (
        100.0 if profile.external_url else 0.0
    )

    score = (
        length_score * 0.20
        + keyword_score * 0.20
        + cta_score * 0.30
        + link_score * 0.30
    )

    recommendations = []
    if length_score < 100:
        recommendations.append(
            "Expand your bio to 40-150 characters that clearly state who you serve and how."
        )
    if cta_score == 0:
        recommendations.append(
            "Add a clear call-to-action to your bio (e.g. 'Shop now', 'Book a call', 'DM us')."
        )
    if link_score == 0:
        recommendations.append(
            "Add a link-in-bio URL — bio traffic with no destination is a lost conversion."
        )
    if keywords and keyword_score < 100:
        recommendations.append(
            "Work at least one core brand/industry keyword into your bio for searchability."
        )

    return CategoryScore(
        name="Bio Quality",
        score=score,
        weight=WEIGHTS["bio_quality"],
        details={
            "length": length,
            "has_cta": cta_score == 100.0,
            "has_link": link_score == 100.0,
        },
        recommendations=recommendations,
    )


def analyze_post_frequency(profile: InstagramProfile) -> CategoryScore:
    cutoff = date.today() - timedelta(days=30)
    recent = [p for p in profile.posts if p.posted_at and p.posted_at >= cutoff]
    posts_per_week = len(recent) / (30 / 7)
    score = score_posting_frequency(posts_per_week, ideal_min=3, ideal_max=7, oversaturation_at=14)

    recommendations = []
    if posts_per_week < 3:
        recommendations.append(
            "Increase posting cadence to 3-7x/week — inconsistent posting suppresses reach."
        )
    elif posts_per_week > 14:
        recommendations.append(
            "Posting frequency is very high — watch for audience fatigue and engagement drop-off."
        )

    return CategoryScore(
        name="Post Frequency",
        score=score,
        weight=WEIGHTS["post_frequency"],
        details={"posts_last_30_days": len(recent), "posts_per_week": round(posts_per_week, 2)},
        recommendations=recommendations,
    )


def analyze_engagement(profile: InstagramProfile) -> CategoryScore:
    if not profile.followers or not profile.posts:
        return CategoryScore(
            name="Engagement Rate",
            score=0.0,
            weight=WEIGHTS["engagement_rate"],
            details={"reason": "insufficient data (followers or post-level likes/comments missing)"},
            recommendations=[
                "Engagement rate could not be estimated — like/comment counts are not exposed by "
                "any public unauthenticated API. Supply post-level data via --posts-file for a real score."
            ],
        )

    avg_interactions = sum(p.likes + p.comments for p in profile.posts) / len(profile.posts)
    rate = (avg_interactions / profile.followers) * 100

    if rate >= 6:
        score = 100.0
    elif rate >= 3:
        score = 80 + (rate - 3) / 3 * 20
    elif rate >= 1:
        score = 50 + (rate - 1) / 2 * 30
    elif rate >= 0.5:
        score = 30 + (rate - 0.5) / 0.5 * 20
    else:
        score = (rate / 0.5) * 30

    recommendations = []
    if rate < 1:
        recommendations.append(
            "Engagement rate is below 1% — revisit content format, posting times, and captions "
            "that invite comments rather than passive scrolling."
        )
    elif rate < 3:
        recommendations.append(
            "Engagement is decent but below the 3-6% range typical of healthy brand accounts — "
            "experiment with more direct questions/polls in captions."
        )

    return CategoryScore(
        name="Engagement Rate",
        score=score,
        weight=WEIGHTS["engagement_rate"],
        details={"estimated_engagement_rate_pct": round(rate, 2)},
        recommendations=recommendations,
    )


def analyze_hashtags(profile: InstagramProfile, keywords: list[str] | None = None) -> CategoryScore:
    if not profile.posts:
        return CategoryScore(
            name="Hashtag Analysis",
            score=0.0,
            weight=WEIGHTS["hashtag_analysis"],
            details={"reason": "no posts available"},
            recommendations=["No post data available to analyze hashtag usage."],
        )

    tag_counts = [len(p.hashtags) for p in profile.posts]
    avg_tags = sum(tag_counts) / len(tag_counts)

    if avg_tags == 0:
        count_score = 0.0
    elif avg_tags < 3:
        count_score = 40 + (avg_tags / 3) * 50
    elif avg_tags <= 10:
        count_score = 100.0
    elif avg_tags <= 15:
        count_score = 70.0
    else:
        count_score = 40.0

    all_tags = [t.lower() for p in profile.posts for t in p.hashtags]
    if keywords:
        overlap = any(any(k.lower() in tag for k in keywords) for tag in all_tags)
        relevance_score = 100.0 if overlap else 50.0
    else:
        relevance_score = 70.0

    score = count_score * 0.6 + relevance_score * 0.4

    recommendations = []
    if avg_tags == 0:
        recommendations.append("Add 3-10 relevant hashtags per post — you're leaving reach on the table.")
    elif avg_tags > 15:
        recommendations.append("Cut hashtag count to under 15 per post; overuse reads as spammy and can suppress reach.")
    if keywords and relevance_score < 100:
        recommendations.append("Use hashtags that match your core brand/industry keywords, not generic ones.")

    return CategoryScore(
        name="Hashtag Analysis",
        score=score,
        weight=WEIGHTS["hashtag_analysis"],
        details={"avg_hashtags_per_post": round(avg_tags, 1)},
        recommendations=recommendations,
    )


def analyze_handle_consistency(
    profile: InstagramProfile,
    brand_name: str | None = None,
    other_handle: str | None = None,
) -> CategoryScore:
    comparisons = []
    if brand_name:
        comparisons.append(similarity(profile.username, brand_name))
    if other_handle:
        comparisons.append(similarity(profile.username, other_handle))

    score = sum(comparisons) / len(comparisons) if comparisons else 70.0

    recommendations = []
    if comparisons and score < 70:
        recommendations.append(
            "Your Instagram handle diverges noticeably from your brand name / other platform "
            "handles — align them so customers can find you by searching your brand."
        )

    return CategoryScore(
        name="Handle Consistency",
        score=score,
        weight=WEIGHTS["handle_consistency"],
        details={"username": profile.username, "compared_against": comparisons is not None},
        recommendations=recommendations,
    )


def audit(
    profile: InstagramProfile,
    brand_name: str | None = None,
    keywords: list[str] | None = None,
    other_handle: str | None = None,
) -> PlatformReport:
    categories = [
        analyze_bio(profile, keywords=keywords),
        analyze_post_frequency(profile),
        analyze_engagement(profile),
        analyze_hashtags(profile, keywords=keywords),
        analyze_handle_consistency(profile, brand_name=brand_name, other_handle=other_handle),
    ]
    return PlatformReport(
        platform="instagram",
        handle=profile.username,
        categories=categories,
        overall_score=weighted_overall(categories),
    )
