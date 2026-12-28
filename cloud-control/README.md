# Seykoko Cloud Control (starter)

A private mobile-friendly web dashboard wrapping the existing `colab` CLI. The CLI runs on Linux in this container; the actual accelerator is provisioned by Google Colab, not by this web service.

## Required secrets and storage

- Set `DASHBOARD_TOKEN` to a random secret of at least 24 characters. This protects dashboard API actions.
- Set `KEYRING_CRYPTFILE_PASSWORD` to a different random secret of at least 24 characters. This encrypts the Google OAuth token saved by the Colab CLI.
- Set `KEYRING_CRYPTFILE_PATH` to a path on persistent storage. Do not put the encrypted keyring file in the Git repository.
- Keep the service private and use HTTPS. Never share either secret or Google's one-time authorization code.

## GitHub Codespaces quick test

1. Add both secrets under GitHub Settings → Secrets and variables → Codespaces, and grant access to this repository.
2. Create a Codespace from the `feature/cloud-control-panel` branch.
3. Use the repository's devcontainer configuration. It forwards port 8000 privately; only the Codespace owner can access private forwarded ports.
4. Open the forwarded port URL in Safari. Enter the dashboard token and complete Google OAuth.

Codespaces is suitable for development/testing; the app only works while the Codespace is running. The workspace state is retained by Codespaces, but do not rely on it as a permanent production host.

## Other Docker hosting

Deploy this directory as a Docker web service on a trusted host. Attach persistent storage at `/data`, set the two secrets above, and use HTTPS. A persistent disk is required to retain encrypted Google OAuth tokens and Colab CLI session state. Some hosts only provide persistent disks on paid plans.

## GPU

Choose a GPU model and start a session. Availability depends on the Google Colab account's subscription, compute balance, and current capacity. Stop the session when finished to release the VM.

## Security and limitations

This is an initial integration scaffold, not a deployed service. The dashboard token is a single shared secret, not full user authentication. Add an identity-aware access proxy before production use. Test OAuth, session lifecycle, persistence, and access controls in the selected host before relying on it.
