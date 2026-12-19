"""Read-only Bench preflight for the profile switches."""

import frappe

from posawesome.posawesome.settings.runtime import (
    CATALOG_FIELDS,
    CUSTOMER_FIELDS,
    LAYOUT_FLAGS,
    MIGRATED_GROUPS,
    OFFLINE_FIELDS,
    PAYMENT_FIELDS,
    PRINT_FLAGS,
    PROFILE_FLAGS,
    RETURN_FIELDS,
    SALES_FIELDS,
    STOCK_FIELDS,
    compatible_field,
    stored_switches,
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


def profile_report():
    """Inspect every group independently, loading each profile once."""
    if frappe.session.user != "Administrator":
        raise frappe.PermissionError
    groups = {"layout": LAYOUT_FLAGS, **{k.removesuffix("_migrated"): v for k, v in MIGRATED_GROUPS.items()}}
    result = {}
    for name in frappe.get_all("POS Profile", pluck="name", order_by="name asc"):
        profile = frappe.get_doc("POS Profile", name)
        result[name] = {group: inspect_layout(profile, fields)["issues"] for group, fields in groups.items()}
    return result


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


def retirement_report():
    """Compare linked storage with every profile without returning setting values."""
    if frappe.session.user != "Administrator":
        raise frappe.PermissionError
    profiles = []
    for name in frappe.get_all("POS Profile", pluck="name", order_by="name asc"):
        profile = frappe.get_doc("POS Profile", name)
        native = inspect_layout(profile, PROFILE_FLAGS)
        linked = stored_switches(profile)
        issues = native["issues"]
        for key, value in native["values"].items():
            if key not in linked:
                issues[key] = "linked_group_unavailable"
            elif linked[key] != value:
                issues[key] = "different_value"
        profiles.append(
            {"profile": name, "company": profile.company, "disabled": profile.disabled, "issues": issues}
        )
    return {
        "fields_per_profile": len(PROFILE_FLAGS),
        "profiles": profiles,
        "profiles_with_issues": sum(bool(row["issues"]) for row in profiles),
        "drop_allowed": False,
        "dependencies": [
            "POS Profile metadata validation",
            "profile synchronization",
            "legacy checkout fallback",
        ],
    }
