"""Manage this clone's optional Lefthook pre-commit check."""

import argparse
import subprocess
from pathlib import Path

# The index reader already handles partial staging. Disable Lefthook's stash
# and hook regeneration so neither the working tree nor this launcher changes.
LAUNCHER = b"""#!/bin/sh
# ing-psd2-client
test -f tools/check_staged.py || exit 0
bin="$PWD/.venv/bin"
if [ -d "$PWD/.venv/Scripts" ]; then
    bin="$PWD/.venv/Scripts"
fi
if [ ! -x "$bin/lefthook" ] && [ ! -x "$bin/lefthook.exe" ]; then
    echo "Run uv sync --locked in this checkout before committing." >&2
    exit 1
fi
export PATH="$bin:$PATH"
exec lefthook run pre-commit --no-auto-install --no-stage-fixed
"""


def main() -> None:
    """Keep existing Git hooks and custom hook paths intact."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("install", "uninstall"))
    action = parser.parse_args().action
    config = subprocess.run(
        ["git", "config", "--get", "core.hooksPath"], capture_output=True
    )
    if config.returncode != 1:
        parser.error("Check core.hooksPath before managing hooks in this clone.")
    location = subprocess.check_output(
        ["git", "rev-parse", "--git-path", "hooks/pre-commit"], text=True
    )
    hook = Path(location.rstrip("\n"))
    if hook.is_symlink() or hook.parent.is_symlink():
        parser.error("Refusing to follow a symbolic link in the hook path.")
    if hook.exists() and (not hook.is_file() or hook.read_bytes() != LAUNCHER):
        parser.error(f"Existing hook left unchanged at {hook}.")

    if action == "uninstall":
        hook.unlink(missing_ok=True)
        return
    if not hook.exists():
        hook.parent.mkdir(parents=True, exist_ok=True)
        with hook.open("xb") as file:
            file.write(LAUNCHER)
    hook.chmod(0o755)
    print(f"Enabled {hook}")


if __name__ == "__main__":
    main()
