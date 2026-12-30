import os

from bootstrap import build_client
from config import PSD2_ENV, Environment, parse_environment


def main(environment: Environment) -> None:
    with build_client(environment) as client:
        client.authenticate_application()


if __name__ == "__main__":
    main(parse_environment(os.getenv(PSD2_ENV)))
