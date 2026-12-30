"""Verify that the entry point authenticates the client for the given environment."""

from contextlib import nullcontext
from unittest.mock import create_autospec, patch

import pytest

from client import IngPsd2Client
from config import Environment
from main import main


@pytest.mark.parametrize(
    "environment",
    [Environment.SANDBOX, Environment.PROD],
    ids=["sandbox", "production"],
)
def test_main_authenticates_in_the_selected_environment(
    environment: Environment,
) -> None:
    client = create_autospec(IngPsd2Client, instance=True)
    with patch(
        "main.build_client", autospec=True, return_value=nullcontext(client)
    ) as build:
        main(environment)

    build.assert_called_once()
    assert build.call_args.args[0] is environment
    client.authenticate_application.assert_called_once_with()
