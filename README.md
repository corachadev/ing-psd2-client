# ING PSD2 Client

## Installation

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

Run these commands from the repository root with curl 7.83.0 or later.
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
