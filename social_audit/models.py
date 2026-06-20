"""Shared data structures used across analyzers, scoring, reporting, and export."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Optional


@dataclass
class Post:
    url: str
    caption: str = ""
    likes: int = 0
    comments: int = 0
    posted_at: Optional[date] = None

    @property
    def hashtags(self) -> list[str]:
        import re

        return re.findall(r"#(\w+)", self.caption)


@dataclass
class InstagramProfile:
    username: str
    full_name: str = ""
    bio: str = ""
    external_url: str = ""
    followers: int = 0
    posts: list[Post] = field(default_factory=list)


@dataclass
class LinkedInProfile:
    slug: str
    name: str = ""
    about: str = ""
    website: str = ""
    followers: int = 0
    posts: list[Post] = field(default_factory=list)


@dataclass
class CategoryScore:
    name: str
    score: float
    weight: float
    details: dict = field(default_factory=dict)
    recommendations: list[str] = field(default_factory=list)


@dataclass
class PlatformReport:
    platform: str
    handle: str
    categories: list[CategoryScore]
    overall_score: float
    data_available: bool = True
    warning: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "platform": self.platform,
            "handle": self.handle,
            "overall_score": round(self.overall_score, 1),
            "data_available": self.data_available,
            "warning": self.warning,
            "categories": [
                {
                    "name": c.name,
                    "score": round(c.score, 1),
                    "weight": c.weight,
                    "details": c.details,
                    "recommendations": c.recommendations,
                }
                for c in self.categories
            ],
        }


@dataclass
class AuditReport:
    brand: str
    platforms: list[PlatformReport]
    overall_score: float
    grade: str

    def to_dict(self) -> dict:
        return {
            "brand": self.brand,
            "overall_score": round(self.overall_score, 1),
            "grade": self.grade,
            "platforms": [p.to_dict() for p in self.platforms],
        }
