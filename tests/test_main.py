"""Verify that main authenticates the client built with the given settings."""

from contextlib import nullcontext
from unittest.mock import create_autospec, patch

import pytest

from client import IngPsd2Client
from config import ApiEnvironment, Settings
from main import main


@pytest.mark.parametrize(
    "settings",
    [
        Settings(ApiEnvironment.SANDBOX, preflight_enabled=True),
        Settings(ApiEnvironment.PROD, preflight_enabled=False),
    ],
    ids=["sandbox-preflight-on", "production-preflight-off"],
)
def test_main_authenticates_with_the_given_settings(settings: Settings) -> None:
    client = create_autospec(IngPsd2Client, instance=True)
    with patch(
        "main.build_client", autospec=True, return_value=nullcontext(client)
    ) as build:
        main(settings)

    build.assert_called_once_with(settings)
    client.authenticate_application.assert_called_once_with()
