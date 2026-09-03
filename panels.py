"""Panel UI -- connect form + connection list, per ~/UI_INTERFACE_STANDARD.md:
every Input has its own visible label + contextual placeholder, the form
stretches full sidebar width with its content stretched inside, and the
"How do I set this up?" text lives ONLY in the help modal (never duplicated
as static sidebar text). The "App settings" button is always LAST.
DUI-correct kwargs: ui.Form submit_label/defaults only (Pipedream lesson)."""
from __future__ import annotations

from imperal_sdk import ui

from app import ext
import handlers_connection as h


def _settings_button() -> ui.UINode:
    return ui.Button(
        "App settings", variant="secondary", size="sm", full_width=True,
        icon="settings", on_click=ui.Call("__panel__cloverleaf_settings"),
    )


def _help_modal() -> ui.UINode:
    return ui.Modal(
        trigger=ui.Button("How do I set this up?", variant="ghost", size="sm", full_width=True),
        title="Connecting Cloverleaf",
        children=[
            ui.Text(
                "1. Cloverleaf issues API credentials MANUALLY: email their engineer team that you're "
                "building an integration, including its name, a square logo, and your callback URL.",
                variant="body",
            ),
            ui.Text(
                "2. They reply with an OIDC client_id and client_secret. Paste both here and connect -- "
                "we verify them live (token exchange + read of your organization) before saving anything.",
                variant="body",
            ),
            ui.Text(
                "3. Credentials stay only in this app's secret store -- panels show a masked form, "
                "never the values.",
                variant="body",
            ),
        ],
    )


def _connect_form() -> ui.UINode:
    ui.Button("Sign in with Cloverleaf (OIDC / SSO)", variant="primary", size="sm", full_width=True, icon="login"),
    ui.Divider(),
    ui.Text("Or connect via Client Credentials", variant="caption"),
    return ui.Form(
        action="__tool__connect_cloverleaf",
        submit_label="Connect Cloverleaf",
        children=[
            ui.Text("Label", variant="label"),
            ui.Input(param_name="label", placeholder="e.g. Acme HR org"),
            ui.Text("Client ID", variant="label"),
            ui.Input(param_name="client_id", placeholder="Issued by Cloverleaf's engineer team"),
            ui.Text("Client Secret", variant="label"),
            ui.Input(param_name="client_secret", placeholder="From the same email as the client ID"),
        ],
    )


def _connected_block(conns: list[dict]) -> list[ui.UINode]:
    children: list[ui.UINode] = [ui.Text("Connected organizations", variant="label")]
    for i, c in enumerate(conns):
        if i:
            children.append(ui.Divider())
        children.append(ui.Stack(direction="v", gap=1, children=[
            ui.Text(c.get("label") or "Cloverleaf organization", variant="body"),
            ui.Text(f"client {h._mask(c.get('client_id', ''))}", variant="caption"),
        ]))
    return children


@ext.panel("cloverleaf_connect", title="Cloverleaf", slot="left")
async def cloverleaf_connect(ctx) -> ui.UINode:
    conns = await h._load_connections(ctx)
    if conns:
        children = _connected_block(conns)
        children.append(ui.Divider())
        children.append(_help_modal())
        children.append(_settings_button())
        return ui.Stack(direction="v", gap=3, children=children)
    return ui.Stack(direction="v", gap=3, children=[
        _connect_form(),
        _help_modal(),
        _settings_button(),
    ])