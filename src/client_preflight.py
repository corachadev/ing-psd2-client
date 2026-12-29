from certificates import CertificatePair
from signer import RequestSigner


class ClientPreflight:
    @staticmethod
    def check(signer: RequestSigner, tls: CertificatePair):
        pass
