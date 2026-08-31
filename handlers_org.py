"""Org-graph tools: organization profile, users, teams (full public-api surface)."""
from __future__ import annotations

from imperal_sdk import ActionResult

import cloverleaf_client as cc
from app import chat
from handlers_connection import resolve_or_error
from schemas import (
    ConnectionIdParams, ListTeamsParams, ListUsersParams, OrganizationRecord,
    TeamIdParams, TeamList, TeamRecord, UserIdParams, UserList, UserRecord,
)


def _items(data) -> list:
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("data", "users", "teams", "items", "results"):
            val = data.get(key)
            if isinstance(val, list):
                return val
    return []


def _user(raw: dict) -> UserRecord:
    return UserRecord(
        id=str(raw.get("id") or raw.get("user_id") or ""),
        name=raw.get("name") or raw.get("full_name") or "",
        email=raw.get("email"),
        raw=raw,
    )


def _team(raw: dict) -> TeamRecord:
    members = raw.get("members") or raw.get("member_count")
    count = len(members) if isinstance(members, list) else (members if isinstance(members, int) else None)
    return TeamRecord(
        id=str(raw.get("id") or raw.get("team_id") or ""),
        name=raw.get("name") or "",
        member_count=count,
        raw=raw,
    )


@chat.function(
    "get_organization",
    "Read the connected Cloverleaf organization's own profile (name and whatever the public API returns) -- "
    "the documented GET /public-api/v1/organization endpoint.",
    action_type="read", chain_callable=True, data_model=OrganizationRecord,
)
async def get_organization(ctx, params: ConnectionIdParams) -> ActionResult:
    """Read the org profile the saved OIDC credentials were issued for."""
    conn, err = await resolve_or_error(ctx, params.connection_id)
    if err:
        return err
    try:
        data = await cc.request(conn, "GET", "/organization")
    except cc.CloverleafError as exc:
        return ActionResult.error(exc.code, exc.message)
    body = data.get("data") if isinstance(data, dict) and isinstance(data.get("data"), dict) else data
    if not isinstance(body, dict):
        return ActionResult.error(cc.CL_UNEXPECTED, "organization endpoint returned an unexpected shape.")
    return ActionResult.success(OrganizationRecord(
        id=str(body.get("id") or body.get("organization_id") or ""),
        name=body.get("name") or "",
        raw=body,
    ), summary="Organization retrieved.")


@chat.function(
    "list_users",
    "List users in the connected Cloverleaf organization (same public-api surface as the documented "
    "organization endpoint), with optional free-text filtering.",
    action_type="read", chain_callable=True, data_model=UserList,
)
async def list_users(ctx, params: ListUsersParams) -> ActionResult:
    """List org users; typed error (never fabricated data) if the vendor rejects the endpoint."""
    conn, err = await resolve_or_error(ctx, params.connection_id)
    if err:
        return err
    try:
        data = await cc.request(conn, "GET", "/users", params={"limit": params.limit})
    except cc.CloverleafError as exc:
        return ActionResult.error(exc.code, exc.message)
    users = [_user(u) for u in _items(data) if isinstance(u, dict)]
    if params.query.strip():
        q = params.query.strip().lower()
        users = [u for u in users if q in u.name.lower() or q in (u.email or "").lower()]
    return ActionResult.success(UserList(users=users[: params.limit], count=len(users)), summary="Users listed.")


@chat.function(
    "get_user",
    "Read one Cloverleaf user in full by id.",
    action_type="read", chain_callable=True, data_model=UserRecord,
)
async def get_user(ctx, params: UserIdParams) -> ActionResult:
    """Read one user by id."""
    conn, err = await resolve_or_error(ctx, params.connection_id)
    if err:
        return err
    try:
        data = await cc.request(conn, "GET", f"/users/{params.user_id}")
    except cc.CloverleafError as exc:
        return ActionResult.error(exc.code, exc.message)
    body = data.get("data") if isinstance(data, dict) and isinstance(data.get("data"), dict) else data
    if not isinstance(body, dict):
        return ActionResult.error(cc.CL_UNEXPECTED, "user endpoint returned an unexpected shape.")
    return ActionResult.success(_user(body), summary="User retrieved.")


@chat.function(
    "list_teams",
    "List teams in the connected Cloverleaf organization.",
    action_type="read", chain_callable=True, data_model=TeamList,
)
async def list_teams(ctx, params: ListTeamsParams) -> ActionResult:
    """List org teams."""
    conn, err = await resolve_or_error(ctx, params.connection_id)
    if err:
        return err
    try:
        data = await cc.request(conn, "GET", "/teams", params={"limit": params.limit})
    except cc.CloverleafError as exc:
        return ActionResult.error(exc.code, exc.message)
    teams = [_team(t) for t in _items(data) if isinstance(t, dict)]
    return ActionResult.success(TeamList(teams=teams[: params.limit], count=len(teams)), summary="Teams listed.")


@chat.function(
    "get_team",
    "Read one Cloverleaf team in full by id.",
    action_type="read", chain_callable=True, data_model=TeamRecord,
)
async def get_team(ctx, params: TeamIdParams) -> ActionResult:
    """Read one team by id."""
    conn, err = await resolve_or_error(ctx, params.connection_id)
    if err:
        return err
    try:
        data = await cc.request(conn, "GET", f"/teams/{params.team_id}")
    except cc.CloverleafError as exc:
        return ActionResult.error(exc.code, exc.message)
    body = data.get("data") if isinstance(data, dict) and isinstance(data.get("data"), dict) else data
    if not isinstance(body, dict):
        return ActionResult.error(cc.CL_UNEXPECTED, "team endpoint returned an unexpected shape.")
    return ActionResult.success(_team(body), summary="Team retrieved.")
