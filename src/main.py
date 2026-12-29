import os

from bootstrap import build_client
from client import IngPsd2Client
from config import PSD2_ENV, Environment

if __name__ == "__main__":
    environment = Environment(os.getenv(PSD2_ENV) or Environment.SANDBOX)
    client: IngPsd2Client = build_client(environment)
    client.authenticate_application()
