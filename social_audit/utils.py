"""Shared HTTP and text-analysis helpers used by both platform analyzers."""

from __future__ import annotations

import difflib
import re

import httpx

USER_AGENT = (
    "Mozilla/5.0 (compatible; social-audit-cli/0.1; "
    "+https://github.com/marshmallow-projects/social-audit-cli)"
)

DEFAULT_TIMEOUT = 10.0

CTA_PHRASES = [
    "shop now",
    "link in bio",
    "dm us",
    "dm to order",
    "sign up",
    "book now",
    "swipe up",
    "learn more",
    "visit our website",
    "order now",
    "click the link",
    "get started",
    "contact us",
    "subscribe",
    "join us",
    "👉",
    "🔗",
    "⬇️",
]

URL_RE = re.compile(r"https?://\S+|www\.\S+")


class DataUnavailableError(RuntimeError):
    """Raised when live data could not be fetched from a platform.

    Both Instagram and LinkedIn aggressively rate-limit or block
    unauthenticated requests. Callers should catch this and fall back to a
    clear warning in the report rather than crashing the CLI.
    """


def get_http_client() -> httpx.Client:
    return httpx.Client(
        headers={"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9"},
        timeout=DEFAULT_TIMEOUT,
        follow_redirects=True,
    )


def contains_cta(text: str) -> bool:
    lowered = text.lower()
    return any(phrase in lowered for phrase in CTA_PHRASES)


def contains_url(text: str) -> bool:
    return bool(URL_RE.search(text))


def similarity(a: str, b: str) -> float:
    """Fuzzy string similarity in [0, 100], case/space-insensitive."""
    a_norm = re.sub(r"[^a-z0-9]", "", a.lower())
    b_norm = re.sub(r"[^a-z0-9]", "", b.lower())
    if not a_norm or not b_norm:
        return 0.0
    return difflib.SequenceMatcher(None, a_norm, b_norm).ratio() * 100
