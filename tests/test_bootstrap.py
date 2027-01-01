"""Check client wiring without loading real credentials or opening a connection."""

import ssl
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from httpx import Client, MockTransport

from bootstrap import build_client
from certificates import CertificatePair
from client import IngPsd2Client
from client_preflight import ClientPreflight
from config import ApiEnvironment, Settings
from main import main
from signer import RequestSigner

SANDBOX_SETTINGS = Settings(ApiEnvironment.SANDBOX, preflight_enabled=False)


@pytest.fixture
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


@pytest.fixture
def http_client(create_http_client: MagicMock) -> Client:
    transport = MockTransport(lambda _: pytest.fail("Unexpected HTTP request"))
    client = Client(transport=transport, trust_env=False)
    create_http_client.return_value = client
    return client


@pytest.mark.parametrize(
    "environment",
    [ApiEnvironment.SANDBOX, ApiEnvironment.PROD],
    ids=["sandbox", "production"],
)
def test_build_client_keeps_signing_and_tls_credentials_separate(
    environment: ApiEnvironment,
    preflight: MagicMock,
    tls_context: MagicMock,
    create_http_client: MagicMock,
    http_client: Client,
) -> None:
    settings = Settings(environment, preflight_enabled=True)
    certs = Path(__file__).resolve().parents[1] / ".certs"
    suffix = environment.value
    signing = CertificatePair(
        certs / f"signing_{suffix}.cer", certs / f"signing_{suffix}.key"
    )
    tls = CertificatePair(certs / f"tls_{suffix}.cer", certs / f"tls_{suffix}.key")

    with (
        patch("bootstrap.IngPsd2Client", autospec=True) as create_client,
        build_client(settings) as client,
    ):
        assert client is create_client.return_value

    preflight.assert_called_once()
    signer, checked_tls = preflight.call_args.args
    assert isinstance(signer, RequestSigner)
    assert signer.certificate_pair == signing
    assert checked_tls == tls

    tls_context.load_cert_chain.assert_called_once_with(
        certfile=tls.certificate_path, keyfile=tls.private_key_path
    )
    create_http_client.assert_called_once_with(verify=tls_context)

    create_client.assert_called_once()
    client_signer, client_http = create_client.call_args.args
    assert client_signer is signer
    assert client_http is http_client


def test_disabled_preflight_still_configures_tls(
    preflight: MagicMock, tls_context: MagicMock, create_http_client: MagicMock
) -> None:
    with build_client(SANDBOX_SETTINGS):
        tls_context.load_cert_chain.assert_called_once()
        create_http_client.assert_called_once_with(verify=tls_context)

    preflight.assert_not_called()


@pytest.mark.usefixtures("preflight", "tls_context")
def test_http_client_stays_open_until_context_exit(http_client: Client) -> None:
    with build_client(SANDBOX_SETTINGS):
        assert not http_client.is_closed

    assert http_client.is_closed


@pytest.mark.usefixtures("preflight", "tls_context")
def test_authentication_failure_closes_http_client_and_propagates(
    http_client: Client,
) -> None:
    error = RuntimeError("authentication failed")

    def fail_authentication(self: IngPsd2Client) -> None:
        assert not http_client.is_closed
        raise error

    with (
        patch.object(IngPsd2Client, "authenticate_application", fail_authentication),
        pytest.raises(RuntimeError) as raised,
    ):
        main(SANDBOX_SETTINGS)

    assert raised.value is error
    assert http_client.is_closed


def test_preflight_failure_stops_before_loading_tls_credentials(
    preflight: MagicMock, tls_context: MagicMock, create_http_client: MagicMock
) -> None:
    settings = Settings(ApiEnvironment.SANDBOX, preflight_enabled=True)
    preflight.side_effect = ValueError("invalid pair")

    with (
        pytest.raises(ValueError, match="invalid pair"),
        build_client(settings),
    ):
        pytest.fail("Preflight failure must prevent entering the client context")

    tls_context.load_cert_chain.assert_not_called()
    create_http_client.assert_not_called()


@pytest.mark.usefixtures("preflight")
@pytest.mark.parametrize(
    "preflight_enabled", [False, True], ids=["preflight-off", "preflight-on"]
)
def test_tls_failure_prevents_http_client_creation(
    preflight_enabled: bool, tls_context: MagicMock, create_http_client: MagicMock
) -> None:
    settings = Settings(ApiEnvironment.SANDBOX, preflight_enabled=preflight_enabled)
    tls_context.load_cert_chain.side_effect = ssl.SSLError("invalid TLS credentials")

    with (
        pytest.raises(ssl.SSLError, match="invalid TLS credentials"),
        build_client(settings),
    ):
        pytest.fail("TLS failure must prevent entering the client context")

    create_http_client.assert_not_called()
