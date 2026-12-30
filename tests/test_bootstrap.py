"""Check client wiring without loading real credentials or opening a connection."""

import ssl
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from bootstrap import build_client
from certificates import CertificatePair
from client_preflight import ClientPreflight
from config import Environment


@pytest.fixture(autouse=True)
def create_signer() -> Iterator[MagicMock]:
    with patch("bootstrap.RequestSigner", autospec=True) as factory:
        yield factory


@pytest.fixture(autouse=True)
def preflight() -> Iterator[MagicMock]:
    with patch.object(ClientPreflight, "check", autospec=True) as check:
        yield check


@pytest.fixture
def tls_context() -> Iterator[MagicMock]:
    with patch("bootstrap.ssl.create_default_context", autospec=True) as create_context:
        yield create_context.return_value


@pytest.fixture
def create_http_client() -> Iterator[MagicMock]:
    with patch("bootstrap.httpx.Client", autospec=True) as factory:
        yield factory


@pytest.mark.parametrize(
    "environment",
    [Environment.SANDBOX, Environment.PROD],
    ids=["sandbox", "production"],
)
def test_build_client_keeps_signing_and_tls_credentials_separate(
    environment: Environment,
    create_signer: MagicMock,
    preflight: MagicMock,
    tls_context: MagicMock,
    create_http_client: MagicMock,
) -> None:
    certs = Path(__file__).resolve().parents[1] / ".certs"
    suffix = environment.value
    signing = CertificatePair(
        certs / f"signing_{suffix}.cer", certs / f"signing_{suffix}.key"
    )
    tls = CertificatePair(certs / f"tls_{suffix}.cer", certs / f"tls_{suffix}.key")

    with patch("bootstrap.IngPsd2Client", autospec=True) as create_client:
        client = build_client(environment)

    create_signer.assert_called_once_with(signing)
    preflight.assert_called_once_with(create_signer.return_value, tls)
    tls_context.load_cert_chain.assert_called_once_with(
        certfile=tls.certificate_path, keyfile=tls.private_key_path
    )
    create_http_client.assert_called_once_with(verify=tls_context)
    create_client.assert_called_once_with(
        create_signer.return_value, create_http_client.return_value
    )
    assert client is create_client.return_value


def test_preflight_failure_stops_before_loading_tls_credentials(
    preflight: MagicMock, tls_context: MagicMock, create_http_client: MagicMock
) -> None:
    preflight.side_effect = ValueError("invalid pair")

    with pytest.raises(ValueError, match="invalid pair"):
        build_client(Environment.SANDBOX)

    tls_context.load_cert_chain.assert_not_called()
    create_http_client.assert_not_called()


def test_tls_failure_prevents_http_client_creation(
    tls_context: MagicMock, create_http_client: MagicMock
) -> None:
    tls_context.load_cert_chain.side_effect = ssl.SSLError("invalid TLS credentials")

    with pytest.raises(ssl.SSLError, match="invalid TLS credentials"):
        build_client(Environment.SANDBOX)

    create_http_client.assert_not_called()
