"""Extension declaration, secrets, lifecycle hooks.

WHY BYOK: the user's own Cloverleaf organization (org profile, users, teams)
is read via their own OIDC client_id/client_secret issued by Cloverleaf's
engineer team -- nothing is hosted or proxied by Imperal beyond the request
itself.

WHY OIDC CLIENT_CREDENTIALS, CONFIRMED against help.cloverleaf.me article
7188954 ("Build a Cloverleaf Integration", re-read 2026-08-30): Cloverleaf
issues client_id/client_secret MANUALLY by email; the integration exchanges
them at POST https://app.cloverleaf.me/api/oidc/token
(grant_type=client_credentials) and calls
https://app.cloverleaf.me/public-api/v1 with the Bearer token. Documented
endpoint: GET /organization; /users and /teams follow the same public-api
resource model (org -> teams -> members) -- if the vendor surface rejects
them we surface a typed error, never fabricated data. Brand note: this is
cloverleaf.me (team coaching), NOT cloverleaf.ai (gov sales intelligence).
"""
from __future__ import annotations

from imperal_sdk import ChatExtension, Extension

ext = Extension(
    "cloverleaf-connector",
    version="0.1.0",
    display_name="Cloverleaf",
    icon="icon.svg",
    capabilities=["cloverleaf:read"],
    description=(
        "Connect your own Cloverleaf (cloverleaf.me) organization via the OIDC client_id/client_secret "
        "issued by Cloverleaf's engineer team -- read the organization profile, its users and teams, "
        "plus a one-glance org health report."
    ),
)

chat = ChatExtension(ext, tool_name="cloverleaf")

ext.secret(
    "cloverleaf_connections", "JSON array of saved Cloverleaf connections (label + OIDC client_id/client_secret).",
    required=False, write_mode="extension", max_bytes=65536, rotation_hint_days=365,
)


@ext.health_check
async def health_check(ctx) -> dict:
    """Report connector health: how many saved connections exist (token liveness is verified on use)."""
    from handlers_connection import _load_connections  # local import keeps boot cheap

    conns = await _load_connections(ctx)
    return {"ok": True, "connections": len(conns)}
