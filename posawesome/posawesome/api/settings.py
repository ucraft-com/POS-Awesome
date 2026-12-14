"""Settings Center API. No configuration writes or opening shift side effects."""

import frappe

from posawesome.posawesome.api.pos_access import get_authorized_pos_profile
from posawesome.posawesome.settings.service import read_configuration, require_settings_reader


@frappe.whitelist()
def get_settings_context():
    require_settings_reader()
    profiles = []
    # get_list applies Frappe's permission query conditions and user permissions.
    for row in frappe.get_list(
        "POS Profile",
        fields=["name", "company"],
        filters={"disabled": 0},
        order_by="company asc, name asc",
        limit_page_length=0,
    ):
        try:
            get_authorized_pos_profile(row.name, company=row.company)
        except frappe.PermissionError:
            continue
        profiles.append({"name": row.name, "company": row.company})
    return {"profiles": profiles, "read_only": True}


@frappe.whitelist()
def get_settings(pos_profile, company=None):
    require_settings_reader()
    profile = get_authorized_pos_profile(pos_profile, company=company)
    return read_configuration(profile)
