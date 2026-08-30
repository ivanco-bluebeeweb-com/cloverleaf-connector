"""App settings panel (center slot): connection management -- disconnect lives
here ONLY (never in the sidebar), plus a read-only view of saved connection
metadata (never client_secret values). DUI-correct: ui.Form submit_label/defaults."""
from __future__ import annotations

from imperal_sdk import ui

from app import ext
import handlers_connection as h


@ext.panel("cloverleaf_settings", title="Cloverleaf settings", slot="center")
async def cloverleaf_settings(ctx) -> ui.UINode:
    conns = await h._load_connections(ctx)
    if not conns:
        return ui.Stack(direction="v", gap=3, children=[
            ui.Text("No Cloverleaf connections saved yet.", variant="body"),
            ui.Text("Use the left panel to connect an organization first.", variant="caption"),
        ])

    children: list[ui.UINode] = [
        ui.Text("Saved connections", variant="heading"),
        ui.Text("Client secret values are never shown here.", variant="caption"),
    ]
    for c in conns:
        label = c.get("label") or "Cloverleaf organization"
        children.append(ui.Divider())
        children.append(ui.Stack(direction="v", gap=1, children=[
            ui.Text(label, variant="body"),
            ui.Text(f"client {h._mask(c.get('client_id', ''))}", variant="caption"),
        ]))
        children.append(ui.Form(
            action="__tool__disconnect_cloverleaf",
            submit_label="Disconnect this organization",
            defaults={"connection_id": c.get("id", "")},
            children=[
                ui.Text("This removes the saved credentials from Imperal only.", variant="caption"),
            ],
        ))
    return ui.Stack(direction="v", gap=3, children=children)


@ext.panel("cloverleaf_secrets", title="Cloverleaf secrets", slot="right")
async def cloverleaf_secrets(ctx) -> ui.UINode:
    conns = await h._load_connections(ctx)
    return ui.Stack(direction="v", gap=2, children=[
        ui.Text("Secret slot: cloverleaf_connections", variant="body"),
        ui.Text(f"{len(conns)} saved connection(s). Values are never displayed.", variant="caption"),
    ])
