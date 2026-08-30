# Cloverleaf Connector — PREPARATION

Follows `/Users/vladivanco/Documents/Imperal OS/Docs/session-notes/NEW_APP_TASK_STANDARD.md`.
Task #2257. Vendor surface is deliberately thin (see CONNECTOR_DISCOVERY.md) —
the tool inventory is honest: full coverage of what the public API actually offers,
no fabricated endpoints.

## Layout

- `app.py` — Extension decl (`cloverleaf-connector`), `chat` ChatExtension, secret
  `cloverleaf_connections`, health check.
- `main.py` — sys.path setup, module-cache purge, imports ext/chat + handlers + panels.
- `cloverleaf_client.py` — OIDC client_credentials client: token exchange with
  cache + refresh-on-401, `https://app.cloverleaf.me/public-api/v1`, typed
  `CloverleafError`, 429/5xx bounded retry with jitter.
- `schemas.py` — Pydantic params + result models for every tool.
- `handlers_connection.py` — connect (exchange credentials for a token, then
  GET /organization to verify), list_connections, disconnect_cloverleaf,
  resolve helpers.
- `handlers_org.py` — get_organization, list_users, get_user, list_teams,
  get_team (the full documented+same-surface resource set).
- `handlers_reports.py` — get_org_health_report (value-add: org + user/team
  counts + token liveness in one glance).
- `panels.py` (left sidebar connect form + connections), `panels_settings.py`
  (center slot, disconnect only here), unique `icon.svg` (clover motif).
- `imperal.json` via `imperal build`; `tool-prices.json` BEFORE deploy;
  `requirements.txt`, `.gitignore` (no __pycache__/.pyc committed).

## Tool inventory (9 functions — the vendor surface is small on purpose)

Connection: connect_cloverleaf, list_connections, disconnect_cloverleaf
Org graph: get_organization, list_users, get_user, list_teams, get_team
Reports: get_org_health_report

## Pricing plan (before deploy — standing rule)

0: connect/list_connections/disconnect · 8: get/list reads · 40: aggregated report

## Sequencing

1. Discovery ✅ → 2. This doc + IDEAL_ONBOARDING + UI_COMPONENT_PLAN ✅
3. Code (client → schemas → handlers → panels → icon) 4. validate + build
5. git init + public repo push 6. create_app + deploy 7. save_pricing (retry
   on silent mismatch — #2848) 8. submit_for_review 9. close #2257.
