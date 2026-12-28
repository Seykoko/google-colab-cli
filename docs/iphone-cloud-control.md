# iPhone Cloud Control (Codespaces)

This is a private, minimal web control panel for the existing Colab CLI. It does
not host a GPU: GitHub Codespaces runs the control server, while Google Colab
allocates the requested runtime.

## Start from an iPhone

1. Open this repository in GitHub and create a Codespace from the
   `feature/iphone-cloud-control` branch.
2. Wait for the Codespace to finish creating, then open its Terminal.
3. Generate a strong dashboard token and export it in that terminal:

   ```bash
   export SEYKOKO_DASHBOARD_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
   echo "$SEYKOKO_DASHBOARD_TOKEN"
   ```

   Copy the displayed token privately. Do not commit it, paste it into GitHub
   files, or share it in chat.

4. Start the dashboard:

   ```bash
   python -m uvicorn cloud_control.app:app --host 0.0.0.0 --port 8000
   ```

5. In the Codespaces **Ports** tab, open port 8000. Confirm its visibility is
   **Private**. Open the forwarded URL in Safari.
6. Paste the token into the dashboard and connect.

## Google Colab sign-in

In the Codespace Terminal, run:

```bash
colab sessions
```

On first use, run the CLI command and follow the authentication instructions
that the installed CLI actually prints. Complete sign-in only on Google's
official page. The exact OAuth hand-off depends on the CLI version and runtime;
do not assume a one-time code flow. Never share authorization codes, tokens,
or cached credentials.

## Controls

- Create a named GPU session (T4 is the default request).
- List sessions and inspect a named session's status.
- Run Python code on the selected Colab session.
- Stop the session to release its resources.

GPU availability depends on the Google account's Colab plan, quota, and current
capacity. A request is not proof that a GPU was allocated; verify the result
and run the CUDA test in the dashboard.

## Security and lifecycle

- Keep Codespaces port 8000 **Private**. Do not change it to Public.
- The dashboard requires a random bearer token. The token is held in the page
  memory and is not written to browser storage.
- The server exposes only the listed Colab operations; it does not accept
  arbitrary shell commands.
- Treat Python sent to Colab as code execution with the permissions of that
  Colab account.
- Codespaces may stop or expire. Restart the Codespace and dashboard when
  needed; this is not an always-on hosting service.
- Stop unused Colab sessions. Colab usage, quotas, and billing/compute-unit
  rules still apply.
