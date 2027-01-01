import os
from pathlib import Path

from bootstrap import build_client
from config import (
    CERTS_FOLDER_NAME,
    Settings,
    build_settings,
)


def main(settings: Settings) -> None:
    with build_client(settings) as client:
        client.authenticate_application()


if __name__ == "__main__":
    certs_folder = Path(__file__).resolve().parents[1] / CERTS_FOLDER_NAME
    settings = build_settings(
        env_vars=os.environ,
        certs_folder=certs_folder,
    )
    main(settings)
