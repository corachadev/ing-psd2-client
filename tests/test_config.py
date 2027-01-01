"""Check client settings and API endpoint selection."""

from pathlib import Path

import pytest

from config import (
    ApiEnvironment,
    IngPsd2Urls,
    Settings,
    build_settings,
    parse_api_environment,
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, ApiEnvironment.SANDBOX),
        ("", ApiEnvironment.SANDBOX),
        ("sandbox", ApiEnvironment.SANDBOX),
        ("prod", ApiEnvironment.PROD),
    ],
    ids=["unset", "empty", "sandbox", "production"],
)
def test_parse_api_environment(value: str | None, expected: ApiEnvironment) -> None:
    assert parse_api_environment(value) is expected


def test_invalid_environment_is_rejected() -> None:
    with pytest.raises(ValueError):
        parse_api_environment("production")


def test_build_settings_defaults_to_sandbox_without_preflight(tmp_path: Path) -> None:
    certs_folder = tmp_path / "custom-certs"
    assert build_settings({}, certs_folder) == Settings(
        api_environment=ApiEnvironment.SANDBOX,
        preflight_enabled=False,
        certs_folder=certs_folder,
    )


@pytest.mark.parametrize(
    ("value", "enabled"),
    [
        pytest.param("true", True, id="true"),
        pytest.param("1", True, id="one"),
        pytest.param("yes", True, id="yes"),
        pytest.param("TRUE", True, id="uppercase"),
        pytest.param("YeS", True, id="mixed-case"),
        pytest.param("", False, id="empty"),
        pytest.param("false", False, id="false"),
        pytest.param("0", False, id="zero"),
        pytest.param("no", False, id="no"),
        pytest.param("typo", False, id="unrecognized"),
    ],
)
def test_build_settings_requires_explicit_preflight_opt_in(
    value: str, enabled: bool, tmp_path: Path
) -> None:
    env_vars = {"PSD2_ENV": "prod", "PREFLIGHT_ENABLED": value}
    settings = build_settings(env_vars, certs_folder=tmp_path)

    assert settings.api_environment is ApiEnvironment.PROD
    assert settings.preflight_enabled is enabled
    assert settings.certs_folder == tmp_path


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
