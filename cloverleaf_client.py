"""Cloverleaf API client: OIDC client_credentials token exchange (cached,
refresh-on-401) against https://app.cloverleaf.me/public-api/v1 with bounded
429/5xx retry + jitter (tasks #2356/#2359 pattern, same as Pipedream/Tray)."""
from __future__ import annotations

import asyncio
import random
import time
from typing import Any

import httpx

BASE = "https://app.cloverleaf.me/public-api/v1"
TOKEN_URL = "https://app.cloverleaf.me/api/oidc/token"

# App-declared structured error codes (V32)
CL_AUTH_FAILED = "CL_AUTH_FAILED"
CL_NOT_FOUND = "CL_NOT_FOUND"
CL_RATE_LIMITED = "CL_RATE_LIMITED"
CL_UPSTREAM = "CL_UPSTREAM"
CL_VALIDATION = "CL_VALIDATION"
CL_NO_CONNECTION = "CL_NO_CONNECTION"
CL_UNEXPECTED = "CL_UNEXPECTED"

_MAX_ATTEMPTS = 4
_TIMEOUT = httpx.Timeout(30.0, connect=10.0)
_CACHE: dict[str, dict] = {}  # client_id -> {"access_token": str, "expires_at": float}
_REFRESH_MARGIN = 60.0


class CloverleafError(Exception):
    """Typed upstream failure; handlers convert it to ActionResult.error."""

    def __init__(self, code: str, message: str, status: int = 0) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


ClientFail = CloverleafError


def _err(code: str, message: str, status: int = 0) -> CloverleafError:
    return CloverleafError(code, message, status)


def _code_for(status: int) -> str:
    if status == 401:
        return CL_AUTH_FAILED
    if status == 404:
        return CL_NOT_FOUND
    if status == 429:
        return CL_RATE_LIMITED
    if status >= 500:
        return CL_UPSTREAM
    return CL_VALIDATION


def _message_from(body: Any, status: int) -> str:
    if isinstance(body, dict):
        for key in ("message", "error_description", "error", "detail"):
            val = body.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
    return f"Cloverleaf API returned HTTP {status}"


async def exchange_token(client_id: str, client_secret: str) -> str:
    """POST client_credentials to the OIDC token endpoint; returns access_token."""
    data = {
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret,
        "response_type": "code",
    }
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as http:
            resp = await http.post(
                TOKEN_URL, data=data,
                headers={"Accept": "application/json",
                         "Content-Type": "application/x-www-form-urlencoded"},
            )
    except httpx.HTTPError as exc:
        raise _err(CL_UPSTREAM, f"network error reaching Cloverleaf token endpoint: {exc}") from exc
    if resp.status_code != 200:
        raise _err(CL_AUTH_FAILED,
                   "Cloverleaf rejected the client_id/client_secret pair at token exchange "
                   f"(HTTP {resp.status_code}) — re-check the pair issued by Cloverleaf's engineer team.",
                   resp.status_code)
    try:
        body = resp.json()
    except ValueError as exc:
        raise _err(CL_UNEXPECTED, "non-JSON response from Cloverleaf token endpoint", resp.status_code) from exc
    token = body.get("access_token")
    if not isinstance(token, str) or not token:
        raise _err(CL_UNEXPECTED, "token endpoint returned no access_token", resp.status_code)
    try:
        expires_in = float(body.get("expires_in") or 3600)
    except (TypeError, ValueError):
        expires_in = 3600.0
    _CACHE[client_id] = {"access_token": token, "expires_at": time.time() + max(expires_in - _REFRESH_MARGIN, 60)}
    return token


async def _ensure_token(conn: dict) -> str:
    cid, secret = conn.get("client_id", ""), conn.get("client_secret", "")
    if not cid or not secret:
        raise _err(CL_NO_CONNECTION, "saved connection has no client_id/client_secret")
    cached = _CACHE.get(cid)
    if cached and cached.get("expires_at", 0) > time.time():
        return cached["access_token"]
    return await exchange_token(cid, secret)


async def request(conn: dict, method: str, path: str, *, params: dict | None = None) -> Any:
    """Authenticated JSON request against /public-api/v1; one token refresh on 401,
    bounded 429/5xx retry with jitter."""
    token = await _ensure_token(conn)
    url = f"{BASE}{path}"
    attempt = 0
    last_status = 0
    async with httpx.AsyncClient(timeout=_TIMEOUT) as http:
        while True:
            attempt += 1
            headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
            try:
                resp = await http.request(
                    method, url, headers=headers,
                    params={k: v for k, v in (params or {}).items() if v not in (None, "")},
                )
            except httpx.HTTPError as exc:
                if attempt >= _MAX_ATTEMPTS:
                    raise _err(CL_UPSTREAM, f"network error reaching Cloverleaf: {exc}") from exc
                await asyncio.sleep(min(2 ** attempt, 8) + random.random())
                continue
            last_status = resp.status_code
            if resp.status_code == 401 and attempt == 1:
                token = await exchange_token(conn.get("client_id", ""), conn.get("client_secret", ""))
                continue
            if resp.status_code == 429 or resp.status_code >= 500:
                if attempt < _MAX_ATTEMPTS:
                    retry_after = resp.headers.get("retry-after")
                    try:
                        delay = float(retry_after) if retry_after else min(2 ** attempt, 8)
                    except ValueError:
                        delay = min(2 ** attempt, 8)
                    await asyncio.sleep(delay + random.random())
                    continue
                raise _err(_code_for(resp.status_code), _message_from(_safe_json(resp), resp.status_code), resp.status_code)
            if resp.status_code >= 400:
                raise _err(_code_for(resp.status_code), _message_from(_safe_json(resp), resp.status_code), resp.status_code)
            break
    if resp.status_code == 204 or not resp.content:
        return {}
    try:
        return resp.json()
    except ValueError as exc:
        raise _err(CL_UNEXPECTED, "non-JSON response from Cloverleaf API", last_status) from exc


def _safe_json(resp: httpx.Response) -> Any:
    try:
        return resp.json()
    except ValueError:
        return {}
