from signer import RequestSigner


class IngPsd2Client:
    def __init__(self, request_signer: RequestSigner, http_client, psd2_urls):
        self._request_signer = request_signer
        self._http_client = http_client
        self._psd2_urls = psd2_urls

    def authenticate_application(self):
        return
