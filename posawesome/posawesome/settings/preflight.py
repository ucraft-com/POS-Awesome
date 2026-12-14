"""Read-only Bench preflight for the first group of profile settings."""

import frappe

from posawesome.posawesome.settings.service import LAYOUT_FLAGS


def inspect_layout(profile):
    values, issues = {}, {}
    for name in sorted(LAYOUT_FLAGS):
        field = profile.meta.get_field(name)
        if not field:
            issues[name] = "missing_field"
        elif field.fieldtype != "Check" or field.is_virtual:
            issues[name] = "incompatible_field"
        else:
            value = profile.get(name)
            if type(value) in (int, bool) and value in (0, 1):
                values[name] = value
            else:
                issues[name] = "unset" if value is None else "invalid_value"
    return {
        "profile": profile.name,
        "company": profile.company,
        "disabled": profile.disabled,
        "values": values,
        "issues": issues,
    }


def layout_report():
    """Bench only. Include disabled setups and keep each company's values separate."""
    if frappe.session.user != "Administrator":
        raise frappe.PermissionError
    names = frappe.get_all("POS Profile", pluck="name", order_by="name asc")
    profiles = [inspect_layout(frappe.get_doc("POS Profile", name)) for name in names]
    return {"profiles": profiles, "profiles_with_issues": sum(bool(row["issues"]) for row in profiles)}
