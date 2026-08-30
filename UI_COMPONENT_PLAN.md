# Cloverleaf Connector — UI_COMPONENT_PLAN

Per `~/UI_INTERFACE_STANDARD.md` + `concepts/panels.md`. Written BEFORE
panels.py (per NEW_APP_TASK_STANDARD).

## Left sidebar (`panels.py`, slot left, entry `cloverleaf_connect`)

- Connect form (only when nothing is connected yet):
  - Label input — visible label "Label", placeholder "e.g. Acme HR org"
    (contextual, never generic).
  - Client ID input — visible label "Client ID", placeholder "Issued by
    Cloverleaf's engineer team".
  - Client Secret input — visible label "Client Secret", placeholder
    "From the same email as the client ID".
  - Form stretched to full sidebar width; inner content stretched inside it.
  - Submit via `submit_label` (DUI-correct — no `align=`, no `submit=` on
    Button, no `hidden=` on Input; the Pipedream DUI lesson).
- "How do I set this up?" ghost button → Modal with the manual-credentials
  guide (email Cloverleaf's engineer team; what to include). Instructions
  live ONLY in the modal — never duplicated as static sidebar text.
- Connected state: list of saved connections (label + masked client_id,
  separated by dividers).
- "App settings" secondary button, ALWAYS the last element at the bottom.

## Center slot (`panels_settings.py`, entry `cloverleaf_settings`)

- Saved connections with masked metadata.
- Disconnect per connection — HERE ONLY, never in the sidebar.
  Uses ui.Form `defaults={"connection_id": ...}` (DUI-correct), not a
  hidden Input.

## Secrets panel

- Standard `cloverleaf_secrets` panel (right slot) — slot exists, values
  never echoed.

## Icon

- Unique `icon.svg`: rounded-square green gradient, a 4-leaf clover built
  from heart shapes with a subtle coaching spark. NOT the shared 677-byte
  icon (Bitwarden lesson).
