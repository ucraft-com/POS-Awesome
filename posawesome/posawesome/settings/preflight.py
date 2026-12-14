"""Read-only Bench preflight for the profile switches."""

import frappe

from posawesome.posawesome.settings.runtime import (
    CATALOG_FIELDS,
    CUSTOMER_FIELDS,
    LAYOUT_FLAGS,
    OFFLINE_FIELDS,
    PAYMENT_FIELDS,
    PRINT_FLAGS,
    RETURN_FIELDS,
    SALES_FIELDS,
    STOCK_FIELDS,
    compatible_field,
    valid_value,
)


def inspect_layout(profile, fields=LAYOUT_FLAGS):
    values, issues = {}, {}
    for name in sorted(fields):
        field = profile.meta.get_field(name)
        if not field:
            issues[name] = "missing_field"
        elif not compatible_field(name, field):
            issues[name] = "incompatible_field"
        else:
            value = profile.get(name)
            if valid_value(name, value):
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


def offline_report():
    return _report(OFFLINE_FIELDS)


def returns_report():
    return _report(RETURN_FIELDS)


def sales_report():
    return _report(SALES_FIELDS)


def payments_report():
    return _report(PAYMENT_FIELDS)


def customers_report():
    return _report(CUSTOMER_FIELDS)


def stock_report():
    return _report(STOCK_FIELDS)


def catalog_report():
    return _report(CATALOG_FIELDS)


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
