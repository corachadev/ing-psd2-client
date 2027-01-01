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
from config import ApiEnvironment, Settings
from main import main
from signer import RequestSigner
from urls import IngPsd2Urls


@pytest.fixture
def sandbox_settings(tmp_path: Path) -> Settings:
    return Settings(
        api_environment=ApiEnvironment.SANDBOX,
        preflight_enabled=False,
        certs_folder=tmp_path,
    )


@pytest.fixture(
    params=[ApiEnvironment.SANDBOX, ApiEnvironment.PROD],
    ids=["sandbox", "production"],
)
def preflight_settings(request: pytest.FixtureRequest, tmp_path: Path) -> Settings:
    return Settings(
        api_environment=request.param,
        preflight_enabled=True,
        certs_folder=tmp_path,
    )


@pytest.fixture
def preflight() -> Iterator[MagicMock]:
    with patch("bootstrap.ClientPreflight", autospec=True) as checks:
        yield checks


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


def test_build_client_uses_the_checked_signer_tls_credentials_and_urls(
    preflight_settings: Settings,
    preflight: MagicMock,
    tls_context: MagicMock,
    create_http_client: MagicMock,
    http_client: Client,
) -> None:
    certs = preflight_settings.certs_folder
    suffix = preflight_settings.api_environment.value
    signing = CertificatePair(
        certs / f"signing_{suffix}.cer", certs / f"signing_{suffix}.key"
    )
    tls = CertificatePair(certs / f"tls_{suffix}.cer", certs / f"tls_{suffix}.key")

    with (
        patch("bootstrap.IngPsd2Client", autospec=True) as create_client,
        build_client(preflight_settings) as client,
    ):
        assert client is create_client.return_value

    preflight.check_request_signer.assert_called_once()
    signer = preflight.check_request_signer.call_args.args[0]
    assert isinstance(signer, RequestSigner)
    assert signer.certificate_pair == signing

    preflight.check_tls_certificates.assert_called_once_with(tls)
    tls_context.load_cert_chain.assert_called_once_with(
        certfile=tls.certificate_path, keyfile=tls.private_key_path
    )
    create_http_client.assert_called_once_with(verify=tls_context)

    preflight.check_ing_psd2_urls.assert_called_once()
    urls = preflight.check_ing_psd2_urls.call_args.args[0]
    assert isinstance(urls, IngPsd2Urls)
    assert urls.environment is preflight_settings.api_environment

    create_client.assert_called_once()
    client_signer, client_http, client_urls = create_client.call_args.args
    assert client_signer is signer
    assert client_http is http_client
    assert client_urls is urls


def test_disabled_preflight_still_configures_tls_and_urls(
    tmp_path: Path,
    preflight: MagicMock,
    tls_context: MagicMock,
    create_http_client: MagicMock,
) -> None:
    settings = Settings(
        api_environment=ApiEnvironment.PROD,
        preflight_enabled=False,
        certs_folder=tmp_path,
    )
    with (
        patch("bootstrap.IngPsd2Client", autospec=True) as create_client,
        build_client(settings),
    ):
        tls_context.load_cert_chain.assert_called_once_with(
            certfile=tmp_path / "tls_prod.cer",
            keyfile=tmp_path / "tls_prod.key",
        )
        create_http_client.assert_called_once_with(verify=tls_context)

    assert preflight.mock_calls == []
    create_client.assert_called_once()
    signer, _, urls = create_client.call_args.args
    assert signer.certificate_pair == CertificatePair(
        tmp_path / "signing_prod.cer",
        tmp_path / "signing_prod.key",
    )
    assert isinstance(urls, IngPsd2Urls)
    assert urls.environment is settings.api_environment


@pytest.mark.usefixtures("preflight", "tls_context")
def test_http_client_stays_open_until_context_exit(
    sandbox_settings: Settings,
    http_client: Client,
) -> None:
    with build_client(sandbox_settings):
        assert not http_client.is_closed

    assert http_client.is_closed


@pytest.mark.usefixtures("preflight", "tls_context")
def test_authentication_failure_closes_http_client_and_propagates(
    sandbox_settings: Settings,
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
        main(sandbox_settings)

    assert raised.value is error
    assert http_client.is_closed


@pytest.mark.parametrize(
    "failed_check",
    ["check_request_signer", "check_tls_certificates", "check_ing_psd2_urls"],
    ids=["request-signer", "tls-credentials", "urls"],
)
def test_preflight_failure_stops_before_loading_tls_credentials(
    failed_check: str,
    preflight_settings: Settings,
    preflight: MagicMock,
    tls_context: MagicMock,
    create_http_client: MagicMock,
) -> None:
    error = ValueError("preflight failed")
    getattr(preflight, failed_check).side_effect = error

    with pytest.raises(ValueError) as raised, build_client(preflight_settings):
        pytest.fail("Preflight failure must prevent entering the client context")

    assert raised.value is error
    tls_context.load_cert_chain.assert_not_called()
    create_http_client.assert_not_called()


@pytest.mark.usefixtures("preflight")
@pytest.mark.parametrize(
    "preflight_enabled", [False, True], ids=["preflight-off", "preflight-on"]
)
def test_tls_failure_prevents_http_client_creation(
    preflight_enabled: bool,
    tmp_path: Path,
    tls_context: MagicMock,
    create_http_client: MagicMock,
) -> None:
    settings = Settings(
        api_environment=ApiEnvironment.SANDBOX,
        preflight_enabled=preflight_enabled,
        certs_folder=tmp_path,
    )
    tls_context.load_cert_chain.side_effect = ssl.SSLError("invalid TLS credentials")

    with (
        pytest.raises(ssl.SSLError, match="invalid TLS credentials"),
        build_client(settings),
    ):
        pytest.fail("TLS failure must prevent entering the client context")

    create_http_client.assert_not_called()
