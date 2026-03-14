# Google OAuth preparation

Status: preparation only. Creation of a Google OAuth client and secure storage
of its credentials have not been verified. Google sign-in routes, callbacks,
and buttons are planned for Sprint 8, not implemented by this guide. A registry
entry reporting `enabled` only means both values are present; it does not
validate credentials or mean sign-in works.

## Register a local client

An authorized project owner should perform these steps in their own browser:

1. Select or create a development project in the Google Cloud console. Set up
   the OAuth consent screen/branding and audience as prompted. For an external
   app in testing, add the intended test users. Use appropriate support and
   contact information; request only scopes the future implementation needs.
2. Open the [Google Auth Platform clients page](https://console.developers.google.com/auth/clients),
   choose **Create client**, and select **Web application**.
3. Add the authorized redirect URI
   `http://localhost:8000/api/v1/auth/google/callback` and create the client.
   This is a future backend callback, not the Vite frontend URL.
4. Save the client ID and client secret in the team's approved password
   manager. Google may show the secret only at creation. Never paste either
   credential into chat, screenshots, source control, or logs. If a credentials
   file is downloaded, keep it outside the repository in a protected location.
5. When needed, supply `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` privately
   to the backend process or root `.env`; do not use `VITE_` variables. Restart
   the API after changing configuration. Leave both unset until needed.

Use a separate project and HTTPS callback for production; review Google's
[production readiness guidance](https://developers.google.com/identity/protocols/oauth2/production-readiness/policy-compliance).
Do not assume the local callback is suitable for production.

## Verify and troubleshoot

- `GET /api/v1/config/features` reports `google_login` disabled when either
  variable is missing or blank, and lists missing names only. Environment
  variables override root `.env` values even when blank. Never share values.
- `redirect_uri_mismatch`: once the future flow exists, compare the exact
  scheme, hostname, port, path and trailing slash with the registered URI.
- Access denied during testing: check the app audience, test-user list and any
  organization policy. Follow Google's verification requirements before release.
- Credentials present but sign-in unavailable: the callback and sign-in flow
  have not yet been implemented; presence is not a provider connectivity test.

## Screenshots

No provider-console screenshot is available or asserted. An authorized owner
may add an authentic screenshot of the configured callback later, after removing
client identifiers, secrets, account information and other sensitive details.

Reference: [Google web-server OAuth setup](https://developers.google.com/identity/protocols/oauth2/web-server).