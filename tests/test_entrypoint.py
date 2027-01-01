"""Exercise the script's settings without loading credentials."""

import os
import runpy
from unittest.mock import patch

import pytest

from config import ApiEnvironment, Settings


@pytest.mark.parametrize(
    ("env_vars", "expected"),
    [
        ({}, Settings(ApiEnvironment.SANDBOX, preflight_enabled=False)),
        (
            {"PSD2_ENV": "sandbox", "PREFLIGHT_ENABLED": "true"},
            Settings(ApiEnvironment.SANDBOX, preflight_enabled=True),
        ),
        (
            {"PSD2_ENV": "prod", "PREFLIGHT_ENABLED": "false"},
            Settings(ApiEnvironment.PROD, preflight_enabled=False),
        ),
    ],
    ids=["defaults", "sandbox-preflight-on", "production-preflight-off"],
)
def test_script_builds_settings_from_environment(
    env_vars: dict[str, str], expected: Settings
) -> None:
    with (
        patch("bootstrap.build_client", autospec=True) as build,
        patch.dict(os.environ, env_vars, clear=True),
    ):
        runpy.run_module("main", run_name="__main__")

    build.assert_called_once_with(expected)


def test_script_rejects_invalid_environment_before_building_client() -> None:
    with (
        patch("bootstrap.build_client", autospec=True) as build,
        patch.dict(os.environ, {"PSD2_ENV": "production"}, clear=True),
        pytest.raises(ValueError),
    ):
        runpy.run_module("main", run_name="__main__")

    build.assert_not_called()
