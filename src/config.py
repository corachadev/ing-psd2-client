from enum import StrEnum

CERTS_FOLDER = ".certs"
PSD2_ENV = "PSD2_ENV"


class Environment(StrEnum):
    SANDBOX = "sandbox"
    PROD = "prod"
