"""Verify ING OAuth endpoint URLs for each API environment."""

import pytest

from config import ApiEnvironment
from urls import IngPsd2Urls


@pytest.mark.parametrize(
    ("environment", "applications_url", "token_url"),
    [
        pytest.param(
            ApiEnvironment.SANDBOX,
            "https://api.sandbox.ing.com/oauth2/applications",
            "https://api.sandbox.ing.com/oauth2/token",
            id="sandbox",
        ),
        pytest.param(
            ApiEnvironment.PROD,
            "https://api.ing.com/oauth2/applications",
            "https://api.ing.com/oauth2/token",
            id="production",
        ),
    ],
)
def test_oauth_urls_match_selected_environment(
    environment: ApiEnvironment, applications_url: str, token_url: str
) -> None:
    urls = IngPsd2Urls(environment)

    assert urls.environment is environment
    assert urls.oauth_applications_url == applications_url
    assert urls.oauth_application_token_url == token_url
