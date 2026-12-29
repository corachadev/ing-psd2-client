from dataclasses import dataclass

from certificates import CertificatePair


@dataclass
class RequestSigner:
    certificate_pair: CertificatePair
