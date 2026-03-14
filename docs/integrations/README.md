# Integration registry

Key-gated integrations are declared in `backend/app/integrations/registry.py`.
`GET /api/v1/config/features` is public and returns an object keyed by feature
name, with `enabled` and `reason` fields. A feature is enabled only when every
required environment variable is present and nonblank; this checks presence,
not whether credentials are valid. Disabled reasons list missing variable
names, never their values. Configuration is read on each check from the process
environment and the repository-root `.env` fallback; process values take precedence.

Before calling a provider, use `require_integration("feature_name")`. If it is
disabled, the application returns HTTP 503 with
`{"error":{"code":"FEATURE_NOT_CONFIGURED","message":"Feature not configured"}}`.
Unknown feature names are programming errors. A disabled frontend control
should remain visible and show a “Not configured yet” tooltip. Individual
features can implement their documented fallback when appropriate.

Google and GitHub sign-in are planned, not implemented. See the
[Google](google-login.md) and [GitHub](github-login.md) preparation guides;
the registry's presence check alone does not make sign-in available.

## Template for a new integration

1. Add an `Integration` entry with a stable public name and all required
   environment variable names to the registry; never add credential values.
2. Gate provider calls with `require_integration` and document any fallback.
3. Add provider-specific setup documentation and list new variable names in
   the configuration documentation and example file.
4. Test disabled behavior and enabled behavior with a mocked provider, as well
   as discovery and non-disclosure of values. Never commit secrets.