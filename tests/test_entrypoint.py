"""Exercise the script's settings without loading credentials."""

import os
import runpy
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch

import pytest

from config import ApiEnvironment, Settings


@pytest.mark.parametrize(
    ("env_vars", "environment", "preflight_enabled"),
    [
        ({}, ApiEnvironment.SANDBOX, False),
        (
            {"PSD2_ENV": "sandbox", "PREFLIGHT_ENABLED": "true"},
            ApiEnvironment.SANDBOX,
            True,
        ),
        (
            {"PSD2_ENV": "prod", "PREFLIGHT_ENABLED": "false"},
            ApiEnvironment.PROD,
            False,
        ),
    ],
    ids=["defaults", "sandbox-preflight-on", "production-preflight-off"],
)
def test_script_builds_settings_from_environment_and_project_root(
    env_vars: dict[str, str],
    environment: ApiEnvironment,
    preflight_enabled: bool,
    tmp_path: Path,
    pytestconfig: pytest.Config,
) -> None:
    expected = Settings(
        api_environment=environment,
        preflight_enabled=preflight_enabled,
        certs_folder=pytestconfig.rootpath / ".certs",
    )
    with (
        chdir(tmp_path),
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
