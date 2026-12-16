# V10.36 — Central Server Integration (candidate)

A separate loopback-only encrypted task bundle mailbox. The relay has one slot per deployment, protected by a randomly generated 256-bit bearer token. It stores opaque V10.35 bundle bytes, not task tables. It cannot verify the encryption or operator identity in the envelope; destination device_sync still authenticates/decrypts/validates it. A token holder can read or replace the encrypted slot. Use a separate deployment/token per trust group. No remote command execution, live sync, automatic import, or exposed dashboard.

## Server setup (on your own trusted server)

Install the repository and updated requirements in a Python virtual environment. Run under a dedicated unprivileged account with a private data directory (Linux chmod 700; Windows restrict ACLs). Do not use shared accounts or put the relay behind a public proxy.

```sh
python sync_relay.py init-token
python sync_relay.py serve
```

The token is stored in data/relay.token, created exclusively with mode 0600 on POSIX. Restrict its ACL on Windows. Copy its value privately into your password manager; do not put it in shell arguments, public logs or Git. To revoke, stop the relay, remove the token file, regenerate, restart and distribute the new token privately. Restarting preserves the mailbox. Back up or delete the mailbox database only with the server stopped. SQLite retains old pages and is not secure deletion.

## Laptop setup

Use the server's actual SSH hostname and username (placeholders below). Verify the SSH host key through a trusted channel, prefer SSH keys, and leave the tunnel terminal open.

```cmd
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:8765:127.0.0.1:8765 YOUR_USER@YOUR_SERVER
```

In a second terminal, install updated requirements and use:

```cmd
python device_sync.py export tasks.jarvis-sync
python relay_client.py upload tasks.jarvis-sync
python relay_client.py status
```

On the destination laptop open its own tunnel, then:

```cmd
python relay_client.py download received.jarvis-sync
python device_sync.py preview received.jarvis-sync
python device_sync.py import received.jarvis-sync
```

The relay client prompts for the token and uploads only after PUBLISH confirmation. A compare-and-swap check rejects uploads if the displayed mailbox version changed; no automatic retry. Download checks the digest and refuses to overwrite a file. The import needs local operator authentication and a separate transfer passphrase. Edits and deletions still do not synchronize automatically. Only the latest bundle is retained logically. A network failure can leave upload outcome uncertain; check status before retrying. The SSH tunnel is the transport encryption boundary; local HTTP is not TLS and must never be exposed on the LAN or internet. A hostile local process or compromised server can defeat these controls. No rate limiting or public service hardening is claimed.

## Acceptance

Run python -m pytest -q tests/test_sync_relay.py tests/test_device_sync.py. Verify two actual SSH tunnels, unauthorized access rejection, a stale upload, restart persistence and an end-to-end import. Server deployment, Python execution and Windows acceptance have not been verified in this release.
