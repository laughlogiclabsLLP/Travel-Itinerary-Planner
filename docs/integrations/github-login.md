# GitHub OAuth preparation

Status: preparation only. Creation of a GitHub OAuth app and secure storage
of its credentials have not been verified. GitHub sign-in routes, callbacks,
and buttons are planned for Sprint 8, not implemented by this guide. A registry
entry reporting `enabled` only means both values are present; it does not
validate credentials or mean sign-in works.

## Register a local app

An authorized account or organization administrator should perform these steps
in their own browser:

1. Open GitHub **Settings → Developer settings → OAuth Apps**, or the
   appropriate organization's developer settings, and choose **New OAuth App**.
2. Enter a recognizable application name and a suitable homepage URL, such as
   `http://localhost:5173` for local development. Only enter information
   appropriate for the app's public-facing registration.
3. Set the authorization callback URL to
   `http://localhost:8000/api/v1/auth/github/callback`, then register the app.
   This is a future backend callback, not the Vite frontend URL.
4. Generate a client secret as needed and store the client ID and secret in
   the team's approved password manager. Never paste credentials into chat,
   screenshots, source control, or logs.
5. When needed, supply `GITHUB_CLIENT_ID` and `GITHUB_CLIENT_SECRET` privately
   to the backend process or root `.env`; do not use `VITE_` variables. Restart
   the API after changing configuration. Leave both unset until needed.

Use separate credentials and an HTTPS callback for production. Review the
provider's current token-expiration behavior before implementing the flow.

## Verify and troubleshoot

- `GET /api/v1/config/features` reports `github_login` disabled when either
  variable is missing or blank, and lists missing names only. Environment
  variables override root `.env` values even when blank. Never share values.
- Callback errors: once the future flow exists, check the registered callback
  against the backend URI, including scheme, hostname, port and path.
- Organization-owned app unavailable: ask an organization administrator to
  check ownership, permissions and OAuth app access policies.
- Credentials present but sign-in unavailable: the callback and sign-in flow
  have not yet been implemented; presence is not a provider connectivity test.

## Screenshots

No provider-console screenshot is available or asserted. An authorized owner
may add an authentic screenshot of the configured callback later, after removing
client identifiers, secrets, account information and other sensitive details.

Reference: [Creating a GitHub OAuth app](https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/creating-an-oauth-app).