"""Pydantic schemas for every Cloverleaf Connector tool (V17/V18/V23)."""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------- params ----

class ConnectCloverleafParams(BaseModel):
    label: str = Field(default="", description="A friendly name for this organization, e.g. 'Acme HR org'.")
    client_id: str = Field(description="OIDC client_id issued by Cloverleaf's engineer team.")
    client_secret: str = Field(description="OIDC client_secret from the same email as the client_id.")


class ConnectionIdParams(BaseModel):
    connection_id: str = Field(default="", description="Saved connection id; empty uses the most recent connection.")


class ListUsersParams(BaseModel):
    connection_id: str = Field(default="", description="Saved connection id; empty uses the most recent connection.")
    limit: int = Field(default=50, ge=1, le=200, description="Max users to return (1-200).")
    query: str = Field(default="", description="Optional free-text filter applied to the returned users (name/email).")


class UserIdParams(BaseModel):
    connection_id: str = Field(default="", description="Saved connection id; empty uses the most recent connection.")
    user_id: str = Field(description="Cloverleaf user id from list_users.")


class ListTeamsParams(BaseModel):
    connection_id: str = Field(default="", description="Saved connection id; empty uses the most recent connection.")
    limit: int = Field(default=50, ge=1, le=200, description="Max teams to return (1-200).")


class TeamIdParams(BaseModel):
    connection_id: str = Field(default="", description="Saved connection id; empty uses the most recent connection.")
    team_id: str = Field(description="Cloverleaf team id from list_teams.")


class ReportParams(BaseModel):
    connection_id: str = Field(default="", description="Saved connection id; empty uses the most recent connection.")
    scan_limit: int = Field(default=200, ge=10, le=500, description="How many users/teams to scan for the report (10-500).")


# --------------------------------------------------------------- results ----

class ConnectCloverleafResult(BaseModel):
    connected: bool
    connection_id: str
    label: str
    organization_name: str = ""


class ConnectionRecord(BaseModel):
    id: str
    label: str
    client_id_masked: str


class ConnectionList(BaseModel):
    connections: list[ConnectionRecord]
    count: int


class DeleteResult(BaseModel):
    deleted: bool
    connection_id: str


class OrganizationRecord(BaseModel):
    id: str = ""
    name: str = ""
    raw: dict[str, Any] = Field(default_factory=dict)


class UserRecord(BaseModel):
    id: str
    name: str = ""
    email: Optional[str] = None
    raw: dict[str, Any] = Field(default_factory=dict)


class UserList(BaseModel):
    users: list[UserRecord]
    count: int


class TeamRecord(BaseModel):
    id: str
    name: str = ""
    member_count: Optional[int] = None
    raw: dict[str, Any] = Field(default_factory=dict)


class TeamList(BaseModel):
    teams: list[TeamRecord]
    count: int


class OrgHealthReport(BaseModel):
    organization_name: str = ""
    user_count: int = 0
    team_count: int = 0
    token_live: bool = False
    notes: list[str] = Field(default_factory=list)


class GenericResult(BaseModel):
    ok: bool
    detail: str = ""
