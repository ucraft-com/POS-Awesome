"""Site-wide POS Awesome policies stored on the ERPNext POS Settings singleton."""

from datetime import date

import frappe

PREFIX = "site__"
DASHBOARD = "posa_enable_awesome_dashboard_global"
SCOPE = "posa_dashboard_default_scope"
THRESHOLD = "posa_dashboard_low_stock_alert_threshold"
DAYS = "posa_return_validity_days"
FIELDS = {
    DASHBOARD: "Check",
    SCOPE: "Select",
    THRESHOLD: "Int",
    DAYS: "Int",
    "posa_enable_return_validity": "Check",
}
SCOPES = ("All Profiles", "Current Profile")


def can_manage(doc):
    return (
        frappe.session.user == "Administrator" or "System Manager" in frappe.get_roles()
    ) and doc.has_permission("write")


def expose_site_controls(doc, entries):
    if not doc or not doc.has_permission("read"):
        return
    writable = (
        set(doc.meta.get_permitted_fieldnames(permission_type="write", with_virtual_fields=False))
        if can_manage(doc)
        else set()
    )
    for row in entries:
        name = row["field"]
        if row["source_doctype"] != "POS Settings" or name not in FIELDS or not row["available"]:
            continue
        # The same fieldnames occur on profiles. Never share draft keys.
        row["field"] = PREFIX + name
        row["ui_section"] = frappe._("Site defaults · all companies")
        df = doc.meta.get_field(name)
        dependency = (
            "eval:doc.posa_enable_awesome_dashboard_global==1" if name in (SCOPE, THRESHOLD) else None
        )
        if (
            name not in writable
            or df.fieldtype != FIELDS[name]
            or df.hidden
            or df.is_virtual
            or df.read_only
            or df.set_only_once
            or df.read_only_depends_on
            or (df.depends_on or None) != dependency
        ):
            continue
        if name == SCOPE and tuple((df.options or "").splitlines()) != SCOPES:
            continue
        row["read_only"] = False
        if name == DAYS:
            row["description"] = frappe._(
                "Applies when profile return validity is off. Zero means same-day returns."
            )
        if name == THRESHOLD:
            row["description"] = frappe._("Enter 1 to 9999. A positive profile threshold takes precedence.")


def valid_site_value(name, value):
    if name == SCOPE:
        return value in SCOPES
    if type(value) is not int:
        return False
    if name == DAYS:
        return 0 <= value <= (date.max - date.today()).days
    if name == THRESHOLD:
        return 1 <= value <= 9999
    return FIELDS.get(name) == "Check" and value in (0, 1)
