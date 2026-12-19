"""Reviewed edits to app-owned lists on the native POS Profile."""

import frappe
from frappe import _

from posawesome.posawesome.api.selling_price_lists import get_manual_selling_price_list_filters

# First column is the unique key. None denotes a Check, other values are Link targets.
TABLES = {
    "posa_allowed_source_accounts": (
        "POS Allowed Source Account",
        {"account": "Account"},
        "eval:doc.posa_enable_cash_movement==1 && doc.posa_allow_source_account_override==1",
    ),
    "posa_allowed_expense_accounts": (
        "POS Allowed Expense Account",
        {"account": "Account"},
        "eval:doc.posa_enable_cash_movement==1 && doc.posa_allow_pos_expense==1",
    ),
    "posa_allowed_selling_price_lists": (
        "POS Allowed Selling Price List",
        {"price_list": "Price List"},
        None,
    ),
    "posa_sales_persons": ("POSA Sales Person Filter", {"sales_person": "Sales Person"}, None),
    "posa_print_format_rules": (
        "POS Awesome Print Format Rule",
        {"customer_group": "Customer Group", "print_format": "Print Format"},
        None,
    ),
    "posa_allowed_currencies": (
        "POS Allowed Currency",
        {
            "currency": "Currency",
            "allow_for_invoices": None,
            "allow_for_payments": None,
            "allow_for_change": None,
        },
        "eval:doc.posa_allow_multi_currency==1",
    ),
}


def filters_for(profile, key, target):
    if target == "Account":
        kind = {"account_type": "Cash"} if key == "posa_allowed_source_accounts" else {"root_type": "Expense"}
        return dict(kind, company=profile.company, is_group=0, disabled=0)
    if target == "Price List":
        return get_manual_selling_price_list_filters(profile)
    if target == "Sales Person":
        return {"enabled": 1, "is_group": 0}
    if target == "Currency":
        return {"enabled": 1}
    if target == "Print Format":
        return {
            "disabled": 0,
            "doc_type": "POS Invoice"
            if profile.get("create_pos_invoice_instead_of_sales_invoice")
            else "Sales Invoice",
        }
    return {}


def writable(df):
    return not (df.hidden or df.read_only or df.is_virtual or df.read_only_depends_on or df.set_only_once)


def table_columns(profile, key, permitted_names):
    child, schema, dependency = TABLES[key]
    field = profile.meta.get_field(key)
    if (
        field.fieldtype != "Table"
        or field.options != child
        or (field.depends_on or None) != dependency
        or not writable(field)
        or field.permlevel not in profile.meta.get_permlevel_access(permission_type="write")
    ):
        return []
    meta = frappe.get_meta(child)
    # Full list replacement is unsafe if a site adds columns or hides any values.
    if {df.fieldname for df in meta.fields} != set(schema):
        return []
    for action in ("read", "write"):
        if not schema.keys() <= set(
            meta.get_permitted_fieldnames(
                parenttype="POS Profile", permission_type=action, with_virtual_fields=False
            )
        ):
            return []
    columns = []
    for name, target in schema.items():
        df = meta.get_field(name)
        if (
            not writable(df)
            or df.depends_on
            or df.fieldtype != ("Link" if target else "Check")
            or (target and df.options != target)
        ):
            return []
        column = {"field": name, "label": _(df.label), "type": df.fieldtype}
        if target:
            column["choices"] = permitted_names(target, filters_for(profile, key, target))
            if not column["choices"]:
                return []
        columns.append(column)
    return columns


def valid_rows(columns, rows):
    if not columns or not isinstance(rows, list):
        return False
    keys = {col["field"] for col in columns}
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or row.keys() != keys:
            return False
        for col in columns:
            value = row[col["field"]]
            if col["type"] == "Check":
                if type(value) is not int or value not in (0, 1):
                    return False
            elif not isinstance(value, str) or value not in col["choices"]:
                return False
        identity = row[columns[0]["field"]]
        if identity in seen:
            return False
        seen.add(identity)
    return True


def apply_rows(profile, changes):
    for key in TABLES.keys() & changes.keys():
        primary = next(iter(TABLES[key][1]))
        existing = {row.get(primary): row for row in profile.get(key)}
        profile.set(key, [])
        for values in changes[key]:
            child = existing.get(values[primary])
            if child is not None:
                child.update(values)
                child.idx = 0
            profile.append(key, child if child is not None else values)


# Use a separate draft key because the profile has a field of the same name.
PAYMENT_OVERRIDES = "payment_currency_overrides"
PAYMENT_CURRENCY = "posa_default_payment_currency"


def payment_editor(profile, entries, choices):
    payment = next((row for row in entries if row["id"] == "POS Profile.payments"), None)
    if not payment or not payment["available"] or not payment["value"] or not choices:
        return None
    table = profile.meta.get_field("payments")
    if (
        table.fieldtype != "Table"
        or table.options != "POS Payment Method"
        or not writable(table)
        or table.permlevel not in profile.meta.get_permlevel_access(permission_type="write")
    ):
        return None
    meta = frappe.get_meta(table.options)
    df = meta.get_field(PAYMENT_CURRENCY)
    if (
        not df
        or df.fieldtype != "Link"
        or df.options != "Currency"
        or df.depends_on
        or not writable(df)
        or PAYMENT_CURRENCY
        not in meta.get_permitted_fieldnames(
            parenttype="POS Profile", permission_type="write", with_virtual_fields=False
        )
    ):
        return None
    values = []
    for row in payment["value"]:
        if (
            not row.get("mode_of_payment")
            or PAYMENT_CURRENCY not in row
            or (row[PAYMENT_CURRENCY] and row[PAYMENT_CURRENCY] not in choices)
        ):
            return None
        values.append(
            {"mode_of_payment": row["mode_of_payment"], PAYMENT_CURRENCY: row[PAYMENT_CURRENCY] or ""}
        )
    if len({row["mode_of_payment"] for row in values}) != len(values):
        return None
    return dict(
        payment,
        id="POS Payment Method." + PAYMENT_CURRENCY,
        field=PAYMENT_OVERRIDES,
        label=_("Default currency by payment method"),
        description=_(
            "Clear an override to use the profile default. Payment methods and return permissions stay on POS Profile."
        ),
        read_only=False,
        fixed_rows=True,
        value=values,
        columns=[
            {"field": "mode_of_payment", "label": _("Payment method"), "type": "Read Only"},
            {
                "field": PAYMENT_CURRENCY,
                "label": _("Currency"),
                "type": "Link",
                "choices": choices,
                "optional": True,
            },
        ],
    )


def valid_overrides(entry, rows):
    original = entry["value"]
    return (
        isinstance(rows, list)
        and len(rows) == len(original)
        and all(
            isinstance(row, dict)
            and row.keys() == old.keys()
            and row["mode_of_payment"] == old["mode_of_payment"]
            and (row[PAYMENT_CURRENCY] == "" or row[PAYMENT_CURRENCY] in entry["columns"][1]["choices"])
            for row, old in zip(rows, original, strict=True)
        )
    )
