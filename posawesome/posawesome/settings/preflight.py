"""Read-only Bench preflight for the profile switches."""

import frappe

from posawesome.posawesome.settings.runtime import LAYOUT_FLAGS, PRINT_FLAGS


def inspect_layout(profile, fields=LAYOUT_FLAGS):
    values, issues = {}, {}
    for name in sorted(fields):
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


def printing_report():
    return _report(PRINT_FLAGS)


def layout_report():
    return _report(LAYOUT_FLAGS)


def _report(fields):
    """Bench only. Include disabled setups and keep each company's values separate."""
    if frappe.session.user != "Administrator":
        raise frappe.PermissionError
    names = frappe.get_all("POS Profile", pluck="name", order_by="name asc")
    profiles = [inspect_layout(frappe.get_doc("POS Profile", name), fields) for name in names]
    return {"profiles": profiles, "profiles_with_issues": sum(bool(row["issues"]) for row in profiles)}
