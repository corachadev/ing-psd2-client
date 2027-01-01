from certificates import CertificatePair
from signer import RequestSigner
from urls import IngPsd2Urls


class ClientPreflight:
    @staticmethod
    def check_request_signer(signer: RequestSigner):
        pass

    @staticmethod
    def check_tls_certificates(tls: CertificatePair):
        pass

    @staticmethod
    def check_ing_psd2_urls(urls: IngPsd2Urls):
        pass
