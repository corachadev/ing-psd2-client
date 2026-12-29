"""Verify environment selection at the application entry point."""

import runpy
from unittest.mock import create_autospec, patch

import pytest

from client import IngPsd2Client
from config import Environment


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, Environment.SANDBOX),
        ("", Environment.SANDBOX),
        ("sandbox", Environment.SANDBOX),
        ("prod", Environment.PROD),
    ],
)
def test_main_authenticates_in_the_selected_environment(
    monkeypatch: pytest.MonkeyPatch, value: str | None, expected: Environment
) -> None:
    if value is None:
        monkeypatch.delenv("PSD2_ENV", raising=False)
    else:
        monkeypatch.setenv("PSD2_ENV", value)

    client = create_autospec(IngPsd2Client, instance=True)
    with patch("bootstrap.build_client", autospec=True, return_value=client) as build:
        runpy.run_module("main", run_name="__main__")

    build.assert_called_once()
    assert build.call_args.args[0] is expected
    client.authenticate_application.assert_called_once_with()


def test_invalid_environment_is_rejected_before_building_the_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PSD2_ENV", "production")
    with patch("bootstrap.build_client") as build, pytest.raises(ValueError):
        runpy.run_module("main", run_name="__main__")

    build.assert_not_called()
