"""Check the Python files in Git's index without rewriting or stashing edits."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

CONFIG = ("pyproject.toml", ".jscpd.json")
SCRIPTS = Path(sys.executable).parent


def _git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], timeout=30)


def _snapshot(directory: Path) -> set[str]:
    """Include unchanged Python files for import classification and clone detection."""
    records = _git("ls-files", "--stage", "-z", "--", "*.py", "*.pyi", *CONFIG)
    sources = set()
    for record in records.split(b"\0"):
        if not record:
            continue
        metadata, raw_path = record.split(b"\t", 1)
        mode, oid, stage = metadata.split()
        if stage != b"0":
            sys.exit("Resolve merge conflicts before checking staged files.")
        if mode not in (b"100644", b"100755"):
            continue
        name = os.fsdecode(raw_path)
        target = directory / name
        if not target.is_relative_to(directory) or ".." in target.parts:
            sys.exit("Invalid path in Git index.")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(_git("cat-file", "blob", oid.decode("ascii")))
        if name not in CONFIG:
            sources.add(name)
    return sources


def main() -> int:
    """Check changed Python files and compare them with the complete staged tree."""
    paths = _git(
        "diff",
        "--cached",
        "--no-renames",
        "--name-only",
        "-z",
        "--",
        "*.py",
        "*.pyi",
        *CONFIG,
    )
    if not paths:
        return 0

    changed = set(os.fsdecode(paths).split("\0"))
    with tempfile.TemporaryDirectory(prefix="ing-psd2-") as tmp:
        snapshot = Path(tmp)
        sources = _snapshot(snapshot)
        if not sources:
            return 0
        for name in CONFIG:
            # A new checkout may still have the tooling configuration untracked.
            if not (snapshot / name).is_file():
                local = Path(name)
                if name in changed or local.is_symlink() or not local.is_file():
                    sys.exit(f"Missing regular file in the Git index: {name}")
                (snapshot / name).write_bytes(local.read_bytes())

        files = sorted(sources & changed)
        checks = [[SCRIPTS / "jscpd", "--threshold", "0", "."]]
        if files:
            checks.append([SCRIPTS / "ruff", "check", "--no-fix", "--", *files])
            checks.append(
                [SCRIPTS / "ruff", "format", "--check", "--diff", "--", *files]
            )
        results = [
            subprocess.run(command, cwd=snapshot, timeout=60).returncode
            for command in checks
        ]
        if any(results):
            print(
                "For imports and formatting, run 'mise run format' or use the Ruff "
                "commands in README.md. Review the diff before staging changes.",
                file=sys.stderr,
            )
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
