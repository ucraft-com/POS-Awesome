"""Fill missing POS Settings fields without rewriting existing site customizations."""

from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from posawesome.patches.add_dashboard_global_settings import dashboard_fields


def execute():
    create_custom_fields({"POS Settings": dashboard_fields()}, update=False)
    # Frappe reads an absent Check on an existing Single as 0. Seed only
    # missing values so upgrading does not turn a working dashboard off.
    import frappe

    existing = frappe.db.get_singles_dict("POS Settings")
    for df in dashboard_fields():
        if "default" in df and df["fieldname"] not in existing:
            frappe.db.set_single_value("POS Settings", df["fieldname"], df["default"], update_modified=False)
