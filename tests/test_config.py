"""Verify how PSD2_ENV values map to client environments."""

import pytest

from config import Environment, parse_environment


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, Environment.SANDBOX),
        ("", Environment.SANDBOX),
        ("sandbox", Environment.SANDBOX),
        ("prod", Environment.PROD),
    ],
    ids=["unset", "empty", "sandbox", "production"],
)
def test_parse_environment(value: str | None, expected: Environment) -> None:
    assert parse_environment(value) is expected


def test_invalid_environment_is_rejected() -> None:
    with pytest.raises(ValueError):
        parse_environment("production")
