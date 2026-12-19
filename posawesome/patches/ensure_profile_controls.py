"""Restore fields skipped by fresh installs without rewriting customized fields."""

from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from posawesome.patches import (
    add_customer_display_settings,
    add_dashboard_settings,
    add_pos_cash_movement_settings,
)


def execute():
    fields = (
        add_pos_cash_movement_settings.profile_fields()
        + add_customer_display_settings.profile_fields()
        + add_dashboard_settings.profile_fields()
    )
    create_custom_fields({"POS Profile": fields}, update=False)
