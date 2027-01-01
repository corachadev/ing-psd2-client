import os

from bootstrap import build_client
from config import (
    Settings,
    parse_settings,
)


def main(settings: Settings) -> None:
    with build_client(settings) as client:
        client.authenticate_application()


if __name__ == "__main__":
    settings = parse_settings(os.environ)
    main(settings)
