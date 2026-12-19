"""Settings administration is independent of general POS manager privileges."""

import frappe
from frappe import _

from posawesome.posawesome.api.pos_access import get_authenticated_pos_user, get_pos_roles

SETTINGS_ROLES = frozenset({"System Manager", "POS Awesome Settings Manager"})


def can_manage_settings(user):
    return user == "Administrator" or bool(user and user != "Guest" and SETTINGS_ROLES & get_pos_roles(user))


def extend_bootinfo(bootinfo):
    # Menu hint only. Every configuration request checks the current session again.
    bootinfo["posa_manage_settings"] = can_manage_settings(frappe.session.user)


def require_settings_reader():
    user = get_authenticated_pos_user()
    if not can_manage_settings(user):
        frappe.throw(_("POS Awesome Settings Manager access is required."), frappe.PermissionError)
    return user
