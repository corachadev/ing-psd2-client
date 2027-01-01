"""Verify that main authenticates the client built with the given settings."""

from contextlib import nullcontext
from pathlib import Path
from unittest.mock import create_autospec, patch

import pytest

from client import IngPsd2Client
from config import ApiEnvironment, Settings
from main import main


@pytest.mark.parametrize(
    ("environment", "preflight_enabled"),
    [(ApiEnvironment.SANDBOX, True), (ApiEnvironment.PROD, False)],
    ids=["sandbox-preflight-on", "production-preflight-off"],
)
def test_main_authenticates_with_the_given_settings(
    environment: ApiEnvironment, preflight_enabled: bool, tmp_path: Path
) -> None:
    settings = Settings(environment, preflight_enabled, certs_folder=tmp_path)
    client = create_autospec(IngPsd2Client, instance=True)
    with patch(
        "main.build_client", autospec=True, return_value=nullcontext(client)
    ) as build:
        main(settings)

    build.assert_called_once_with(settings)
    client.authenticate_application.assert_called_once_with()
