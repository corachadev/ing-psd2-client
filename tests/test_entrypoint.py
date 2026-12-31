"""Exercise the script's environment selection without loading credentials."""

import os
import runpy
from unittest.mock import patch

import pytest

from config import Environment


@pytest.mark.parametrize(
    "environment",
    [Environment.SANDBOX, Environment.PROD],
    ids=["sandbox", "production"],
)
def test_script_selects_environment_from_psd2_env(environment: Environment) -> None:
    with (
        patch("bootstrap.build_client", autospec=True) as build,
        patch.dict(os.environ, {"PSD2_ENV": environment.value}),
    ):
        runpy.run_module("main", run_name="__main__")

    build.assert_called_once()
    assert build.call_args.args[0] is environment
