from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Certificate:
    certificate_path: Path


@dataclass(frozen=True)
class CertificatePair(Certificate):
    private_key_path: Path
