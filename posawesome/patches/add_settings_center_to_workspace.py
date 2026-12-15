"""Add only the missing shortcut and layout block to pre-existing POS workspaces."""

import json

import frappe

WORKSPACE = "POS Awesome"
LABEL = "POS Awesome Settings"
URL = "/app/posapp/settings"


def execute():
    if not frappe.db.exists("Workspace", WORKSPACE):
        return
    workspace = frappe.get_doc("Workspace", WORKSPACE)
    blocks = json.loads(workspace.content or "[]")
    if not isinstance(blocks, list):
        frappe.throw("POS Awesome workspace content must be a list.")

    existing = next(
        (
            row
            for row in workspace.shortcuts
            if row.type == "URL" and row.url in (URL, "/desk/posapp/settings")
        ),
        None,
    )
    label = existing.label if existing else LABEL
    if not existing:
        if any(row.label == label for row in workspace.shortcuts):
            label = "Settings Center"
        # Frappe v16 locks standard Workspace saves. Keep site-specific rows and
        # the source modification timestamp intact during this one-time upgrade.
        workspace.append(
            "shortcuts", {"type": "URL", "url": URL, "color": "Orange", "label": label}
        ).db_insert()

    positions = {
        (block.get("data") or {}).get("shortcut_name"): index
        for index, block in enumerate(blocks)
        if block.get("type") == "shortcut"
    }
    if label not in positions:
        blocks.insert(
            positions.get("POS Awesome App", -1) + 1,
            {"id": "posaSettingsCenter", "type": "shortcut", "data": {"shortcut_name": label, "col": 3}},
        )
        frappe.db.set_value("Workspace", WORKSPACE, "content", json.dumps(blocks), update_modified=False)
    if not existing or label not in positions:
        frappe.clear_cache(doctype="Workspace")
