"""Permission-filtered configuration inventory over existing owners.

This deliberately does not replace checkout's configuration source or migrate values.
Only registered fields are projected; installed metadata and permissions win.
"""

from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path

import frappe
from frappe import _

from posawesome.posawesome.api.pos_access import (
    get_authenticated_pos_user,
    user_is_pos_profile_manager,
)
from posawesome.posawesome.settings.runtime import (
    DEPENDENCIES,
    DOCTYPE,
    PROFILE_FLAGS,
    compatible_field,
    stored_switches,
)

SAFE_TYPES = frozenset(
    {
        "Check",
        "Int",
        "Float",
        "Currency",
        "Percent",
        "Data",
        "Select",
        "Link",
        "Dynamic Link",
        "Date",
        "Datetime",
        "Time",
        "Small Text",
        "Text",
        "Long Text",
        "Text Editor",
        "Code",
        "Attach",
        "Attach Image",
        "Color",
        "Duration",
    }
)
TABLE_TYPES = frozenset({"Table", "Table MultiSelect"})


@lru_cache(maxsize=1)
def get_registry():
    return json.loads(Path(__file__).with_name("registry.json").read_text())


def require_settings_reader():
    user = get_authenticated_pos_user()
    if not user_is_pos_profile_manager(user):
        frappe.throw(_("A POS settings manager is required to view configuration."), frappe.PermissionError)
    return user


def permitted_fields(doc):
    # Frappe includes field-level (permlevel) restrictions and parent permissions.
    return set(doc.meta.get_permitted_fieldnames(with_virtual_fields=False))


def project_value(doc, df):
    value = doc.get(df.fieldname)
    if df.fieldtype not in TABLE_TYPES:
        return value
    result = []
    for child in value or []:
        allowed = set(child.meta.get_permitted_fieldnames(parenttype=doc.doctype, with_virtual_fields=False))
        result.append(
            {
                field.fieldname: child.get(field.fieldname)
                for field in child.meta.fields
                if field.fieldname in allowed and field.fieldtype in SAFE_TYPES and not field.hidden
            }
        )
    return result


def editable_profile_fields(profile):
    if not profile.has_permission("write"):
        return set()
    writable = profile.meta.get_permitted_fieldnames(permission_type="write", with_virtual_fields=False)
    return {
        name
        for name in PROFILE_FLAGS.intersection(writable)
        if (df := profile.meta.get_field(name))
        and compatible_field(name, df)
        and (df.depends_on or None) == DEPENDENCIES.get(name)
        and not (df.hidden or df.read_only or df.read_only_depends_on or df.set_only_once)
    }


def read_configuration(profile):
    editable = editable_profile_fields(profile)
    linked_values = stored_switches(profile)
    conflict = any(profile.get(key) != value for key, value in linked_values.items())
    if conflict:
        # The write hook rejects divergent mirrors. Do not offer unsavable edits.
        editable = set()
    registry = get_registry()
    documents = {"POS Profile": profile}
    entries = []
    readable_fields = {}
    for definition in registry["fields"]:
        dt = definition["source_doctype"]
        base = dict(definition, available=False, value=None, read_only=True)
        if dt == "Scale Barcode Settings":
            if frappe.has_permission(dt, "read"):
                entries.append(
                    dict(base, status="rule_library", label=_("Scale barcode rules"), type="Rule library")
                )
            continue
        if dt == "POS Payment Method":
            # A child field is projected inside canonical native payment rows.
            continue
        if dt not in documents:
            if not frappe.db.exists("DocType", dt):
                documents[dt] = None
            elif dt == "Company":
                documents[dt] = frappe.get_doc(dt, profile.company)
            elif frappe.get_meta(dt).issingle:
                documents[dt] = frappe.get_doc(dt)
            else:
                documents[dt] = None
        doc = documents[dt]
        if doc is None:
            entries.append(dict(base, status="not_installed", label=definition["field"], type="Unavailable"))
            continue
        if not doc.has_permission("read"):
            # Do not disclose its field labels, values or modification timestamps.
            continue
        df = doc.meta.get_field(definition["field"])
        if not df or df.fieldtype not in SAFE_TYPES | TABLE_TYPES:
            entries.append(dict(base, status="not_installed", label=definition["field"], type="Unavailable"))
            continue
        if dt not in readable_fields:
            readable_fields[dt] = permitted_fields(doc)
        if df.fieldname not in readable_fields[dt]:
            continue
        linked = dt == "POS Profile" and df.fieldname in linked_values
        entries.append(
            dict(
                base,
                source_doctype=DOCTYPE if linked else dt,
                available=True,
                read_only=dt != "POS Profile" or df.fieldname not in editable,
                status="current",
                label=_(df.label or df.fieldname),
                type=df.fieldtype,
                description=(
                    _("Editing is paused. Ask a manager to reconcile the linked settings and POS Profile.")
                    if linked and conflict
                    else _(df.description or "")
                ),
                options=df.options if df.fieldtype == "Select" else None,
                value=linked_values[df.fieldname] if linked else project_value(doc, df),
                owner={"doctype": dt, "name": doc.name},
            )
        )
    labels = {
        row["field"]: row["label"]
        for row in entries
        if row["available"] and row.get("owner", {}).get("doctype") == "POS Profile"
    }
    for row in entries:
        if row["read_only"]:
            continue
        key = row["field"]
        parent = DEPENDENCIES.get(key)
        if parent and parent not in labels:
            row["read_only"] = True
        elif key == "posa_hide_variants_items":
            row["description"] = _("Hides variants even when template items are hidden.")
        elif key == "posa_fetch_coupon":
            row["description"] = _(
                "Saved for compatibility. This version does not automatically fetch coupon gifts."
            )
        elif key == "posa_allow_credit_sale":
            row["description"] = _(
                "To enable credit sales, also enable Allow Partial Payment in Payments & Currency."
            )
        elif parent:
            row["active_when"] = labels[parent]
    # Each library has several mapped fields but needs one named-record picker.
    libraries = [row for row in entries if row["status"] == "rule_library"]
    entries = [row for row in entries if row["status"] != "rule_library"] + libraries[:1]
    revision = hashlib.sha256(
        frappe.as_json([profile.name, profile.company, profile.modified, entries]).encode()
    ).hexdigest()
    return {
        "schema_version": registry["schema_version"],
        "categories": {
            key: label
            for key, label in registry["categories"].items()
            if any(row["category"] == key for row in entries)
        },
        "profile": {"name": profile.name, "company": profile.company},
        "revision": revision,
        "read_only": all(row["read_only"] for row in entries),
        "settings": entries,
    }
