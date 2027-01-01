# ING PSD2 Client

This Python demo explores how applications authenticate with ING using
OAuth 2.0 and mutual TLS (mTLS). It follows the [ING Developer Portal's
PSD2 sandbox guide](https://developer.ing.com/openbanking/resources/get-started/psd2#getstarted-sandbox)
and focuses on two services.

- **Account Information Service (AIS)** lets applications read balances and
  transactions with the customer's consent.
- **Payment Initiation Service (PIS)** lets applications initiate payments
  for the customer to authorize.

## Design for testability

**When a simple behavior is hard to test, look for hidden dependencies
before adding more mocks.** Tests should catch regressions and keep passing
when a refactor preserves behavior.

For example, the [entry point](src/main.py) passes `os.environ` to
[`parse_settings()`](src/config.py), which reads `PSD2_ENV` and
`PREFLIGHT_ENABLED` and returns an immutable `Settings` object.
The [configuration tests](tests/test_config.py) pass plain dictionaries
to the same function without changing the process environment. Passing
`{}` selects the sandbox with preflight disabled. Passing
`{"PREFLIGHT_ENABLED": "true"}` enables preflight in the sandbox.

## Installation

Run the commands below from the repository root (`ing-psd2-client/`).

### Development tooling (optional)

If you already have [uv](https://docs.astral.sh/uv/getting-started/installation/),
skip to [Python dependencies](#python-dependencies).

To match the development setup, [install mise and activate it in your shell](https://mise.jdx.dev/getting-started.html).
Review [`.mise.toml`](.mise.toml) and install the tool versions it specifies
(Python 3.15.x and uv 0.14.0).

```bash
mise install python uv
```

To use the exact Python interpreter selected by mise, append
`--python "$(mise which python)"` to the sync command below.

### Python dependencies

Use uv to install the project dependencies.

```bash
uv sync --locked
```

The project requires Python 3.15 or later. By default, uv downloads a compatible
interpreter if needed, creates or reuses `.venv/`, and installs the versions
in `uv.lock`. The `--locked` flag stops the installation if the lockfile is
missing or out of sync with `pyproject.toml`.

Use `uv run` to run commands in this environment without activating it manually.

### Development checks

Run these checks after `uv sync --locked`. They work without sandbox credentials.

| Check | Command | Optional mise task |
| --- | --- | --- |
| Formatting | `uv run --locked ruff format --check --diff .` | `mise run lint` |
| Lint and import order | `uv run --locked ruff check --no-fix .` | `mise run lint` |
| Duplicate Python code | `uv run --locked jscpd --threshold 0 .` | `mise run lint` |
| Types and imports | `uv run --locked ty check` | `mise run typecheck` |
| Unit tests | `uv run --locked python -m pytest -q` | `mise run test` |
| Unused modules | `uv run --locked jscpd --dead-code --dead-code-categories unused-file --entry main.py src` | `mise run unused` |

`mise run lint` runs the first three checks without changing source files.
The duplication check flags repeated blocks of at least 50 tokens and five
lines. To sort imports, remove unused imports and format Python files, run
`mise run format` or these commands in order.

```bash
uv run --locked ruff check --select I,F401 --fix .
uv run --locked ruff format .
```

Replace `.` with a file path to limit the edits. Review the diff before
staging changes. Ruff's `I` rules sort imports and `F401` flags unused imports.

In Antigravity or VS Code, open the repository root and install the Ruff
and ty extensions. Select an auto-import suggestion to add the import.
Run **Tasks: Run Task → Python: Find unused modules** to show warnings in
**Problems**. Review them before removing files. A module can still be
under development or loaded dynamically.

### Optional pre-commit hook

After setup, run `uv run --locked python tools/hooks.py install` to enable
the hook for this clone. Use this installer to disable Lefthook's automatic
stashing. It preserves any existing hook and custom Git hooks directory.
Setup alone leaves Git hooks unchanged. Linked worktrees share the hook,
so run `uv sync --locked` in each worktree.

Lefthook checks the staged versions of changed Python files with Ruff
and compares Python files across the full Git index with jscpd. The hook
does not fix files, stash edits or stage changes. Type checking remains
a separate command. Run `uv run --locked python tools/hooks.py uninstall`
to remove the project's hook.

### Sandbox certificates

ING provides two certificate and private key pairs for testing its PSD2 APIs in
the sandbox. The client uses one pair to sign HTTP requests and the other to
authenticate itself to ING using mutual TLS (mTLS).

| File | Purpose |
| --- | --- |
| `signing_sandbox.cer` | Contains the public key ING uses to verify request signatures. |
| `signing_sandbox.key` | The client uses this private key to sign HTTP requests. |
| `tls_sandbox.cer` | The client presents this certificate to ING during the TLS handshake. |
| `tls_sandbox.key` | The client signs handshake data to prove it holds the private key that matches `tls_sandbox.cer`. |

Use curl 7.83.0 or later for the following downloads.
The first request opens the [ING Developer Portal guide](https://developer.ing.com/openbanking/resources/get-started/psd2)
to start a session. Keep all five requests in one curl command so the four
downloads can reuse the session cookies. Direct downloads can return HTTP 404.

```bash
# Parentheses run this block in a subshell so your shell keeps its original umask.
(
  # Restrict access to the new directory and files to their owner.
  umask 077
  mkdir -p .certs

  portal="https://developer.ing.com/openbanking"
  base="$portal/assets/data/psd2"

  curl -fsS --fail-early --remove-on-error --cookie '' \
    -o /dev/null "$portal/resources/get-started/psd2" \
    -o .certs/signing_sandbox.cer "$base/example_client_signing.cer" \
    -o .certs/signing_sandbox.key "$base/example_client_signing.key" \
    -o .certs/tls_sandbox.cer "$base/example_client_tls.cer" \
    -o .certs/tls_sandbox.key "$base/example_client_tls.key"
)
```

> **Warning:** Use these sample certificates and private keys only in the ING
> sandbox. Never commit private keys to version control.

#### Download options

`-fsS` combines the first three [curl options](https://curl.se/docs/manpage.html) below.

| Option | What it does |
| --- | --- |
| `-f` (`--fail`) | Treats HTTP errors such as 404 as failures and skips the error page so it cannot be saved as a certificate or key. |
| `-s` (`--silent`) | Hides the progress meter and error messages. |
| `-S` (`--show-error`) | Restores error messages when used with `-s`, keeping successful downloads quiet. |
| `--fail-early` | Stops at the first failed request and returns a nonzero exit code. |
| `--remove-on-error` | Removes the partial file if a download fails. Earlier successful downloads remain in place. |
| `--cookie ''` | Starts with no cookies and keeps cookies received from ING in memory for this invocation. |
| `-o /dev/null` | Discards the guide's HTML while curl processes the response headers, including cookies. |
| `-o .certs/<filename>` | Saves each certificate or key under its local sandbox filename. |
