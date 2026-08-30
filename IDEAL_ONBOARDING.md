# Cloverleaf Connector — IDEAL_ONBOARDING

The user's first 5 minutes, judged step by step.

## What the user has

A Cloverleaf (cloverleaf.me) organization AND — critically — a client_id +
client_secret pair issued by Cloverleaf's engineer team. Those are issued
MANUALLY (email to their team with integration name/logo/callback URL).
The connector can do nothing without them, and the app says so up front
instead of letting the user discover it at the first API error.

## Happy path

1. User opens the app → left sidebar shows a connect form: Label, Client ID,
   Client Secret.
2. "How do I set this up?" → modal explains the manual email step to
   Cloverleaf (what to include) and that this is the vendor's own process,
   not an Imperal gate.
3. Pastes both, submits → we exchange them for an access token AND read
   `GET /organization` live before saving anything. Bad pair = clear error,
   nothing stored.
4. Saved connection appears with a masked client_id.
5. From chat: "show my Cloverleaf organization" / "list my Cloverleaf teams"
   → works immediately; tokens refresh transparently on expiry.

## Failure handling

- Wrong client_id/secret → `CL_AUTH_FAILED` at exchange time, nothing saved,
  message says to re-check the pair issued by Cloverleaf's team.
- Token OK but org endpoint rejects → `CL_VALIDATION`/`CL_NOT_FOUND` with the
  vendor's own message surfaced — never fabricated data.
- No connection saved → every tool answers `CL_NO_CONNECTION` and names
  connect_cloverleaf as the next step.

## Trust rules

- client_secret stored only in the app's secret slot (`cloverleaf_connections`);
  panels show masked forms, never values.
- Access tokens are cached in-process only, refreshed on 401, never persisted.
- Disconnect deletes only the saved record in Imperal; the credentials can be
  revoked by Cloverleaf's team at the user's request anytime.
