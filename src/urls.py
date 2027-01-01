from config import ApiEnvironment


class IngPsd2Urls:
    def __init__(self, environment: ApiEnvironment):
        self.environment = environment
        match environment:
            case ApiEnvironment.SANDBOX:
                self._base_url = "https://api.sandbox.ing.com"
            case ApiEnvironment.PROD:
                self._base_url = "https://api.ing.com"

    @property
    def oauth_applications_url(self):
        return f"{self._base_url}/oauth2/applications"

    @property
    def oauth_application_token_url(self):
        return f"{self._base_url}/oauth2/token"
