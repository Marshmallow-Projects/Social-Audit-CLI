import pytest

from social_audit.demo_data import build_demo_instagram_profile, build_demo_linkedin_profile


@pytest.fixture
def demo_instagram_profile():
    return build_demo_instagram_profile("demo_brand")


@pytest.fixture
def demo_linkedin_profile():
    return build_demo_linkedin_profile("demo-brand")
