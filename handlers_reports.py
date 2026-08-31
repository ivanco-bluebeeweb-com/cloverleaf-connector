"""Value-add report: one-glance org health — profile + user/team counts + token
liveness, in a single call instead of three round-trips."""
from __future__ import annotations

from imperal_sdk import ActionResult

import cloverleaf_client as cc
from app import chat
from handlers_connection import resolve_or_error
from handlers_org import _items
from schemas import OrgHealthReport, ReportParams


@chat.function(
    "get_org_health_report",
    "Value-add report: one-glance Cloverleaf org health snapshot -- organization name, user count, team "
    "count, and whether the saved credentials still work, in a single call.",
    action_type="read", chain_callable=True, data_model=OrgHealthReport,
)
async def get_org_health_report(ctx, params: ReportParams) -> ActionResult:
    """Aggregated org snapshot: profile + counts + token liveness."""
    conn, err = await resolve_or_error(ctx, params.connection_id)
    if err:
        return err
    notes: list[str] = []

    try:
        org = await cc.request(conn, "GET", "/organization")
    except cc.CloverleafError as exc:
        return ActionResult.error(exc.code, exc.message)
    org_body = org.get("data") if isinstance(org, dict) and isinstance(org.get("data"), dict) else org
    org_name = (org_body or {}).get("name", "") if isinstance(org_body, dict) else ""

    try:
        users = await cc.request(conn, "GET", "/users", params={"limit": params.scan_limit})
        user_count = len(_items(users))
    except cc.CloverleafError:
        user_count = 0
        notes.append("Users endpoint not reachable with these credentials; count omitted.")

    try:
        teams = await cc.request(conn, "GET", "/teams", params={"limit": params.scan_limit})
        team_count = len(_items(teams))
    except cc.CloverleafError:
        team_count = 0
        notes.append("Teams endpoint not reachable with these credentials; count omitted.")

    return ActionResult.success(OrgHealthReport(
        organization_name=org_name,
        user_count=user_count,
        team_count=team_count,
        token_live=True,
        notes=notes,
    ), summary="Org health report retrieved.")
