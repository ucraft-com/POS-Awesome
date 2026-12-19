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

from posawesome.posawesome.api.offline_cashier import ACCESS_HOURS_FIELD, MAX_ACCESS_HOURS
from posawesome.posawesome.settings import native
from posawesome.posawesome.settings.runtime import (
    DEPENDENCIES,
    DOCTYPE,
    DYNAMIC_FIELDS,
    EXPRESSION_DEPENDENCIES,
    INVOICE_MODE,
    LINK_FIELDS,
    PROFILE_FLAGS,
    SPECIAL_DEPENDENCIES,
    compatible_field,
    stored_switches,
)
from posawesome.posawesome.settings.site import expose_site_controls
from posawesome.posawesome.settings.tables import (
    PAYMENT_CURRENCY,
    TABLES,
    payment_editor,
    table_columns,
    valid_rows,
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


def permitted_fields(doc):
    # Frappe includes field-level (permlevel) restrictions and parent permissions.
    fields = set(doc.meta.get_permitted_fieldnames(with_virtual_fields=False))
    # Frappe excludes Table from value fields. Check parent permlevel explicitly
    # before project_value applies the child field permissions.
    if getattr(doc, "doctype", None) == "POS Profile":
        levels = doc.meta.get_permlevel_access(permission_type="read")
        for key in ("payments", *TABLES):
            df = doc.meta.get_field(key)
            if df and df.fieldtype == "Table" and not (df.hidden or df.is_virtual) and df.permlevel in levels:
                fields.add(key)
    return fields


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


def payment_choices(key, entries):
    """Offer only readable, enabled links within the profile's configured scope."""
    target = LINK_FIELDS[key]
    if not frappe.has_permission(target, "read"):
        return []
    visible = {row["id"]: row["value"] for row in entries if row["available"]}
    filters = {"enabled": 1}
    if target == "Mode of Payment":
        names = {row.get("mode_of_payment") for row in visible.get("POS Profile.payments") or []}
        filters["type"] = "Cash"
    else:
        rows = visible.get("POS Profile.posa_allowed_currencies")
        if rows is None or any("currency" not in row or "allow_for_payments" not in row for row in rows):
            return []
        names = {row["currency"] for row in rows if row["allow_for_payments"]}
        if not names:
            names = {visible.get("POS Profile.currency"), visible.get("Company.default_currency")}
    names = sorted(filter(None, names))
    if not names:
        return []
    filters["name"] = ["in", names]
    return frappe.get_list(target, filters=filters, pluck="name", order_by="name asc", limit_page_length=0)


ACCOUNT_FILTERS = {
    "posa_default_source_account": {"account_type": "Cash"},
    "posa_back_office_cash_account": {"account_type": "Cash"},
    "posa_default_expense_account": {"root_type": "Expense"},
    "posa_gift_card_liability_account": {"root_type": "Liability"},
}
ACCOUNT_LISTS = {
    "posa_default_source_account": "posa_allowed_source_accounts",
    "posa_default_expense_account": "posa_allowed_expense_accounts",
}


def permitted_names(doctype, filters):
    if not frappe.has_permission(doctype, "read"):
        return []
    return frappe.get_list(doctype, filters=filters, pluck="name", order_by="name asc", limit_page_length=0)


def profile_choices(key, entries, profile):
    if key in ACCOUNT_FILTERS:
        filters = dict(ACCOUNT_FILTERS[key], company=profile.company, is_group=0, disabled=0)
        if key in ACCOUNT_LISTS:
            table = next((row for row in entries if row["id"] == "POS Profile." + ACCOUNT_LISTS[key]), None)
            if not table or not table["available"]:
                return []
            if table["value"]:
                accounts = [row.get("account") for row in table["value"]]
                if not all(accounts):
                    return []
                filters["name"] = ["in", accounts]
        return permitted_names("Account", filters)
    if key == "posa_default_country":
        return permitted_names("Country", {})
    if key == "posa_language":
        from posawesome.posawesome.api.utilities import get_language_options

        return get_language_options().splitlines()
    if key == "posa_brand_logo":
        if not frappe.has_permission("File", "read"):
            return []
        urls = frappe.get_list(
            "File",
            filters={
                "is_private": 0,
                "is_folder": 0,
                "file_url": ["like", "/files/%"],
                "file_type": ["in", ["PNG", "JPG", "JPEG", "WEBP", "GIF"]],
            },
            pluck="file_url",
            limit_page_length=0,
        )
        return sorted({url for url in urls if url and url.startswith("/files/") and len(url) <= 140})
    return payment_choices(key, entries)


def expected_dependency(name):
    if name in SPECIAL_DEPENDENCIES:
        return SPECIAL_DEPENDENCIES[name]
    if name == "posa_allow_item_exchange":
        return "eval:doc.posa_allow_return==1 && !doc.create_pos_invoice_instead_of_sales_invoice"
    if name in EXPRESSION_DEPENDENCIES:
        return f"eval:doc.{EXPRESSION_DEPENDENCIES[name]}==1"
    return DEPENDENCIES.get(name)


def has_open_shift(profile):
    return bool(
        frappe.db.exists("POS Opening Shift", {"pos_profile": profile.name, "docstatus": 1, "status": "Open"})
    )


def editable_profile_fields(profile):
    if not profile.has_permission("write"):
        return set()
    writable = profile.meta.get_permitted_fieldnames(permission_type="write", with_virtual_fields=False)
    return {
        name
        for name in PROFILE_FLAGS.intersection(writable)
        if (df := profile.meta.get_field(name))
        and compatible_field(name, df)
        and (df.depends_on or None) == expected_dependency(name)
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
    currency_choices = None
    allow_lists = not conflict and profile.has_permission("write")
    writable = (
        set(profile.meta.get_permitted_fieldnames(permission_type="write", with_virtual_fields=False))
        if allow_lists
        else set()
    )
    open_shift = has_open_shift(profile)
    for row in entries:
        if not row["available"]:
            continue
        if row.get("owner", {}).get("doctype") == "POS Profile":
            # A shift lock or an empty choice list does not change ownership.
            # Only collapse verified mirrors and the app's own child tables.
            key = row["field"]
            if not conflict and (
                key in linked_values
                or (
                    key in TABLES
                    and row["type"] == "Table"
                    and profile.meta.get_field(key).options == TABLES[key][0]
                )
            ):
                row["compact_on_profile"] = True
            if conflict:
                row["reason"] = _("Reconcile the linked settings with POS Profile before editing.")
                continue
            if row["field"] in native.TYPES:
                native.expose_native(profile, row, writable, open_shift, permitted_names)
                continue
            if not allow_lists:
                row["reason"] = _("You need write permission for this POS Profile.")
            elif row["field"] in PROFILE_FLAGS and row["read_only"]:
                row["reason"] = _("Check field permissions or site-specific rules in POS Profile.")
        if (
            allow_lists
            and row["available"]
            and row["field"] in TABLES
            and row["source_doctype"] == "POS Profile"
        ):
            columns = table_columns(profile, row["field"], permitted_names)
            if valid_rows(columns, row["value"]):
                row.update(columns=columns, read_only=False)
            else:
                row["reason"] = _(
                    "Check list permissions, existing rows and available choices in POS Profile."
                )
                if row["field"] == "posa_sales_persons" and not columns:
                    row["reason"] = _(
                        "Check list permissions and add an enabled, non-group Sales Person in ERPNext."
                    )
            continue
        if row["read_only"]:
            continue
        key = row["field"]
        parent = DEPENDENCIES.get(key)
        if parent and parent not in labels:
            row["read_only"] = True
            row["reason"] = _("A required setting is unavailable or restricted.")
        elif key == ACCESS_HOURS_FIELD:
            row["minimum"] = 1
            row["maximum"] = MAX_ACCESS_HOURS
        elif key == "posa_offline_cache_max_age_hours":
            row["description"] = _(
                "Hours before the stale cache policy applies. Zero uses the 24-hour default."
            )
        elif key == "posa_allow_delete_offline_invoice":
            row["description"] = _(
                "Allows manual deletion of eligible offline invoices. Saving this setting does not delete invoices."
            )
        elif key == INVOICE_MODE:
            row["description"] = _(
                "Sync pending sales and close all shifts for this profile before changing invoice type. Review print formats and reload every register afterwards."
            )
            if open_shift:
                row["read_only"] = True
                row["reason"] = _("Close all open shifts for this setup first.")
        elif key == "posa_allow_item_exchange":
            mode = "create_pos_invoice_instead_of_sales_invoice"
            if mode not in labels or "posa_allow_return" not in labels or profile.get(mode):
                row["read_only"] = True
            row["description"] = _(
                "Item exchange requires returns and Sales Invoice mode. It runs online only."
            )
        elif key == "posa_return_validity_days":
            row["description"] = _(
                "Zero means the posting date. When profile validity is off, global POS Settings apply."
            )
        elif key == "posa_hide_variants_items":
            row["description"] = _("Hides variants even when template items are hidden.")
        elif key == "posa_max_discount_allowed":
            row["description"] = _(
                "Enter 0 to 100%. Zero leaves the additional discount uncapped by this setting."
            )
        elif key == "posa_apply_customer_discount":
            row["description"] = _(
                "Saved for compatibility. This version has no automatic action for this switch."
            )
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
        if key == "posa_cash_movement_max_amount":
            row["description"] = _(
                "Maximum per movement in company currency. Zero removes this profile limit."
            )
        if key == "posa_raw_print_width":
            row["description"] = _("Raw receipts use 32 to 64 characters per line.")
        if key == "posa_brand_logo":
            row["description"] = _(
                "Choose a public image from File. Upload new images through the original form."
            )
        if (key in LINK_FIELDS or key in DYNAMIC_FIELDS) and not row["read_only"]:
            choices = profile_choices(key, entries, profile)
            if key == PAYMENT_CURRENCY:
                currency_choices = choices
            if not choices or (row["value"] and row["value"] not in choices):
                row["read_only"] = True
                row["reason"] = (
                    _("The current value is outside your allowed choices.")
                    if choices
                    else _("No eligible choices are available. Check linked records and permissions.")
                )
                if key == "posa_brand_logo" and not choices:
                    row["reason"] = _(
                        "Upload a public image in File and refresh settings. You need permission to read it."
                    )
            else:
                row["choices"] = choices
    if allow_lists:
        overrides = payment_editor(
            profile,
            entries,
            currency_choices if currency_choices is not None else payment_choices(PAYMENT_CURRENCY, entries),
        )
        if overrides:
            entries.append(overrides)
    expose_site_controls(documents.get("POS Settings"), entries)
    # Each library has several mapped fields but needs one named-record picker.
    libraries = [row for row in entries if row["status"] == "rule_library"]
    entries = [row for row in entries if row["status"] != "rule_library"] + libraries[:1]
    from posawesome.posawesome.settings.preferences import account_preferences
    from posawesome.posawesome.settings.terminal import terminal_context

    device = terminal_context(profile)
    preferences = account_preferences()
    revision = hashlib.sha256(
        frappe.as_json(
            [
                profile.name,
                profile.company,
                profile.modified,
                preferences,
                device,
                entries,
                getattr(documents.get("POS Settings"), "modified", None)
                if any(row["source_doctype"] == "POS Settings" and not row["read_only"] for row in entries)
                else None,
            ]
        ).encode()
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
        "account": preferences,
        "device": device,
        "read_only": all(row["read_only"] for row in entries),
        "settings": entries,
    }
