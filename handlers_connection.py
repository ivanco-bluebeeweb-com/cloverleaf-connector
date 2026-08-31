"""Connection lifecycle: connect (token exchange + GET /organization verify),
list, disconnect, and shared connection resolution helpers."""
from __future__ import annotations

import json
import uuid

from imperal_sdk import ActionResult

import cloverleaf_client as cc
from app import chat
from schemas import (
    ConnectCloverleafParams, ConnectCloverleafResult, ConnectionIdParams,
    ConnectionList, ConnectionRecord, DeleteResult,
)

_SECRET = "cloverleaf_connections"


def _mask(value: str) -> str:
    return value[:4] + "…" + value[-4:] if len(value) > 10 else "***"


async def _load_connections(ctx) -> list[dict]:
    raw = await ctx.secrets.get(_SECRET)
    if not raw:
        return []
    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        return []
    return data if isinstance(data, list) else []


async def _save_connections(ctx, conns: list[dict]) -> None:
    await ctx.secrets.set(_SECRET, json.dumps(conns))


async def resolve_connection(ctx, connection_id: str = "") -> dict | None:
    conns = await _load_connections(ctx)
    if not conns:
        return None
    if connection_id:
        return next((c for c in conns if c.get("id") == connection_id), None)
    return conns[0]


async def resolve_or_error(ctx, connection_id: str = ""):
    conn = await resolve_connection(ctx, connection_id)
    if not conn:
        return None, ActionResult.error(
            cc.CL_NO_CONNECTION,
            "No Cloverleaf connection saved (or unknown connection_id) — run connect_cloverleaf first.",
        )
    return conn, None


@chat.function(
    "connect_cloverleaf",
    "Connect a Cloverleaf (cloverleaf.me) organization by saving the OIDC client_id/client_secret issued by "
    "Cloverleaf's engineer team, after exchanging them for a token and reading the organization to verify.",
    action_type="write",
    chain_callable=True,
    data_model=ConnectCloverleafResult,
    event="cloverleaf.connection.created",
)
async def connect_cloverleaf(ctx, params: ConnectCloverleafParams) -> ActionResult:
    """Verify the OIDC pair live (token exchange + GET /organization), then save it."""
    client_id = params.client_id.strip()
    if not client_id or not params.client_secret.strip():
        return ActionResult.error(cc.CL_VALIDATION, "Both client_id and client_secret are required.")
    try:
        await cc.exchange_token(client_id, params.client_secret.strip())
        org = await cc.request({"client_id": client_id, "client_secret": params.client_secret.strip()},
                               "GET", "/organization")
    except cc.CloverleafError as exc:
        return ActionResult.error(exc.code, exc.message)
    org_name = ""
    if isinstance(org, dict):
        org_name = org.get("name") or (org.get("data") or {}).get("name") or ""
    conns = await _load_connections(ctx)
    existing = next((c for c in conns if c.get("client_id") == client_id), None)
    if existing:
        existing["client_secret"] = params.client_secret.strip()
        if params.label.strip():
            existing["label"] = params.label.strip()
        await _save_connections(ctx, conns)
        return ActionResult.success(ConnectCloverleafResult(
            connected=True, connection_id=existing["id"],
            label=existing.get("label", ""), organization_name=org_name,
        ), summary="Cloverleaf connected.")
    rec = {
        "id": uuid.uuid4().hex[:12],
        "label": params.label.strip() or org_name or "Cloverleaf organization",
        "client_id": client_id,
        "client_secret": params.client_secret.strip(),
    }
    conns.append(rec)
    await _save_connections(ctx, conns)
    return ActionResult.success(ConnectCloverleafResult(
        connected=True, connection_id=rec["id"], label=rec["label"], organization_name=org_name,
    ), summary="Cloverleaf connected.")


@chat.function(
    "list_connections",
    "List the connected Cloverleaf organizations — label and masked client_id; the client_secret is never shown.",
    action_type="read",
    chain_callable=True,
    data_model=ConnectionList,
)
async def list_connections(ctx, params: ConnectionIdParams) -> ActionResult:
    """List saved connections without exposing secrets."""
    del params  # no filtering needed; full saved list
    conns = await _load_connections(ctx)
    records = [
        ConnectionRecord(id=c.get("id", ""), label=c.get("label", ""),
                         client_id_masked=_mask(c.get("client_id", "")))
        for c in conns
    ]
    return ActionResult.success(ConnectionList(connections=records, count=len(records)), summary="Connections listed.")


@chat.function(
    "disconnect_cloverleaf",
    "Disconnect a Cloverleaf organization: deletes the saved client_id/client_secret from Imperal. Nothing in "
    "Cloverleaf itself is changed; the credentials stay valid until Cloverleaf's team revokes them.",
    action_type="destructive",
    chain_callable=True,
    data_model=DeleteResult,
    event="cloverleaf.connection.deleted",
)
async def disconnect_cloverleaf(ctx, params: ConnectionIdParams) -> ActionResult:
    """Delete one saved connection record (Imperal side only)."""
    conns = await _load_connections(ctx)
    if not conns:
        return ActionResult.error(cc.CL_NO_CONNECTION, "No Cloverleaf connections saved.")
    target = params.connection_id or conns[0]["id"]
    remaining = [c for c in conns if c.get("id") != target]
    if len(remaining) == len(conns):
        return ActionResult.error(cc.CL_NOT_FOUND, f"No saved connection with id '{target}'.")
    await _save_connections(ctx, remaining)
    return ActionResult.success(DeleteResult(deleted=True, connection_id=target), summary="Cloverleaf disconnected.")
