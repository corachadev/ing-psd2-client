from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

CERTS_FOLDER_NAME = ".certs"
PSD2_ENV = "PSD2_ENV"
PREFLIGHT_ENABLED = "PREFLIGHT_ENABLED"


class ApiEnvironment(StrEnum):
    SANDBOX = "sandbox"
    PROD = "prod"


@dataclass(frozen=True)
class Settings:
    api_environment: ApiEnvironment
    preflight_enabled: bool
    certs_folder: Path


def parse_api_environment(psd2_env: str | None) -> ApiEnvironment:
    return ApiEnvironment(psd2_env or ApiEnvironment.SANDBOX)


def build_settings(env_vars: Mapping[str, str], certs_folder: Path) -> Settings:
    return Settings(
        api_environment=parse_api_environment(env_vars.get(PSD2_ENV)),
        preflight_enabled=(
            env_vars.get(PREFLIGHT_ENABLED, "false").lower() in {"true", "1", "yes"}
        ),
        certs_folder=certs_folder,
    )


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
