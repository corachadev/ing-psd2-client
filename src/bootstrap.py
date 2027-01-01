import ssl
from contextlib import contextmanager
from pathlib import Path
from typing import Generator

import httpx

from certificates import CertificatePair
from client import IngPsd2Client
from client_preflight import ClientPreflight
from config import CERTS_FOLDER, IngPsd2Urls, Settings
from signer import RequestSigner


@contextmanager
def build_client(settings: Settings) -> Generator[IngPsd2Client]:
    certs_path = Path(__file__).resolve().parents[1] / CERTS_FOLDER

    # Setting signer up
    signer_cert_path = certs_path / f"signing_{settings.api_environment}.cer"
    signer_key_path = certs_path / f"signing_{settings.api_environment}.key"
    signer_cert = CertificatePair(signer_cert_path, signer_key_path)
    request_signer = RequestSigner(signer_cert)

    # TLS certificate pair
    tls_cert_path = certs_path / f"tls_{settings.api_environment}.cer"
    tls_key_path = certs_path / f"tls_{settings.api_environment}.key"
    tls_cert = CertificatePair(tls_cert_path, tls_key_path)

    # URLs instantiation
    ing_psd2_urls = IngPsd2Urls(settings.api_environment)

    if settings.preflight_enabled:
        ClientPreflight.check_request_signer(request_signer)
        ClientPreflight.check_tls_certificates(tls_cert)
        ClientPreflight.check_ing_psd2_urls(ing_psd2_urls)

    ssl_context = ssl.create_default_context()
    ssl_context.load_cert_chain(
        certfile=tls_cert.certificate_path,
        keyfile=tls_cert.private_key_path,
    )

    with httpx.Client(verify=ssl_context) as http_client:
        yield IngPsd2Client(request_signer, http_client, ing_psd2_urls)
