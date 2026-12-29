import ssl
from pathlib import Path

import httpx

from certificates import CertificatePair
from client import IngPsd2Client
from client_preflight import ClientPreflight
from config import CERTS_FOLDER, Environment
from signer import RequestSigner


def build_client(environment: Environment) -> IngPsd2Client:
    certs_path = Path(__file__).resolve().parents[1] / CERTS_FOLDER

    # Setting signer up
    signer_cert_path = certs_path / f"signing_{environment}.cer"
    signer_key_path = certs_path / f"signing_{environment}.key"
    signer_cert = CertificatePair(signer_cert_path, signer_key_path)
    request_signer = RequestSigner(signer_cert)

    # TLS certificate pair
    tls_cert_path = certs_path / f"tls_{environment}.cer"
    tls_key_path = certs_path / f"tls_{environment}.key"
    tls_cert = CertificatePair(tls_cert_path, tls_key_path)

    ClientPreflight.check(request_signer, tls_cert)

    ssl_context = ssl.create_default_context()
    ssl_context.load_cert_chain(
        certfile=tls_cert.certificate_path, keyfile=tls_cert.private_key_path
    )

    http_client = httpx.Client(verify=ssl_context)

    return IngPsd2Client(request_signer, http_client)
