# Seykoko Cloud Control (starter)

A private mobile-friendly web dashboard that wraps the existing `colab` CLI. The CLI runs on Linux in this container; the actual accelerator is provisioned by Google Colab, not by this web service.

## Required deployment settings

- Deploy this directory as a Docker web service on a trusted host.
- Attach persistent storage at `/root/.config/colab-cli` so CLI OAuth/session state survives restarts.
- Set `DASHBOARD_TOKEN` to a long random secret (at least 24 characters).
- Use HTTPS, restrict access to yourself, and do not expose this service publicly without an access layer.
- The service must remain running while you use the dashboard.

## First login

Open the deployed URL on iPhone, enter the dashboard token, choose **Start Google login**, open the Google URL shown in Auth status, approve access, and paste the one-time code into the dashboard. The CLI uses Google's remote copy/paste OAuth flow. Never send the code or token to anyone.

## GPU

Choose a GPU model and start a session. Availability depends on the Google Colab account's subscription, compute balance, and current capacity. Stop the session when finished to release the VM. The dashboard currently exposes session list/create/status/stop and compute usage.

## Important limitations

- This starter is not deployed by committing it to GitHub. A cloud host and persistent disk still need to be created and authorized by the repository owner.
- Do not use a shared/public deployment: this API can allocate and terminate Colab sessions.
- The initial dashboard token is not user authentication; it is a single shared secret. Add an identity-aware access proxy before production use.
- This is a first integration scaffold and must be tested in the chosen hosting environment before relying on it.
