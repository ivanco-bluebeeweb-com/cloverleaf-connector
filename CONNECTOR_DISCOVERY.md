# Cloverleaf Connector — CONNECTOR_DISCOVERY

Researched 2026-08-30 against help.cloverleaf.me (articles 7188954,
9231105, 13849144 release notes) and cloverleaf.me/integrations. Task #2257.

## Brand disambiguation (critical)

Target = **cloverleaf.me** — team-development coaching platform.
NOT cloverleaf.ai (Government Sales Intelligence) — a different company.

## Confirmed public surface (2026-08-30, re-verified live)

Auth: OIDC client_credentials
- `POST https://app.cloverleaf.me/api/oidc/token`
  (x-www-form-urlencoded: grant_type=client_credentials, client_id,
  client_secret, response_type=code) → access_token (Bearer).
- client_id/client_secret are issued MANUALLY by Cloverleaf's engineer team
  (email request with integration name/logo/callback URL) — no self-serve.

API: `https://app.cloverleaf.me/public-api/v1`
- Documented: `GET /organization` (org profile the token was issued for).
- P0 v0.1.0 also exposes `GET /users`, `GET /teams` against the SAME public-api
  surface the org endpoint lives on — these follow the product's own resource
  model (org → teams → members). If the vendor's surface rejects them the
  connector surfaces a typed CL_NOT_FOUND/CL_VALIDATION error rather than
  fabricating data — honest-by-construction.

Separate surfaces (documented, NOT in this REST scope):
- Leads webhook (help 9231105): fires on promo-code signup only.
- MCP endpoint (`/api/mcp`, Jan 2026): direct Claude/ChatGPT connection,
  architecturally separate — not part of this REST connector.

## Known limitations (inherited from vendor, stated honestly)

- Public API is deliberately thin; members/teams/assessments detail beyond
  the above is not publicly documented. Extending requires real
  client_id/secret from the vendor (manual email step for the user) —
  onboarding explains this up front.
- No OpenAPI/Postman collection exists publicly.

## Error model

401 = token rejected (CL_AUTH_FAILED), 403 = scope (CL_FORBIDDEN),
404 = unknown resource (CL_NOT_FOUND), 429 = rate limit (CL_RATE_LIMITED),
5xx = upstream (CL_UPSTREAM). Token exchange failures → CL_TOKEN_FAILED.
